from dataclasses import replace
from dataclasses import dataclass
from typing import Dict

import fitz
import traceback

from app.db.connection import get_db_conn
from app.common.run_stats import increment_run_stat
from app.integrations.sam_fetcher import fetch_opportunity_details
from app.opportunity.opportunity_context import build_processing_context
from app.opportunity.opportunity_model import (
    update_model_attachments,
    update_model_requirements,
)
from app.opportunity.opportunity_persistence import persist_opportunity
from app.pipeline.attachment_fetching import fetch_attachment_text, move_downloaded_files
from app.pipeline.package_generation import (
    build_target_dir,
    generate_docs_and_package,
    generate_requirements,
    write_opportunity_description,
)
from app.pipeline.opportunity_processing_steps import (
    build_score_context,
    finalize_scored_opportunity,
    load_existing_state,
    persist_unchanged_evaluation_result,
    should_skip_reevaluation,
    update_run_stats_for_unchanged_evaluation,
)
from app.pipeline.pipeline_postprocess import persist_scored_opportunity, score_and_classify_opportunity
from app.pipeline.pipeline_text import (
    clean_html_text,
    compute_content_hash,
    extract_contact,
    extract_contact_address,
    extract_contact_details,
    first_nonempty,
    normalize_date,
    normalize_win_probability_value,
    build_processing_fingerprint_payload,
)
from app.rules.classification_policy import classify_with_policy
from app.rules.hard_rule_engine import evaluate_hard_rules
from app.rules.rule_engine import evaluate_record, get_core_naics, get_rules_fingerprint, load_rules
from app.rules.rule_filter_handler import handle_rule_filtered
from app.scoring.ai_scoring import score_opportunity
from app.scoring.win_probability import compute_win_probability
from app.opportunity.opportunity_scoring import score_opportunity_dimensions
from app.workflow.workflow_persistence import persist_rule_filtered_result


@dataclass(frozen=True)
class ProcessingRuntime:
    run_id: str
    repo_root: str
    downloads_dir: str
    run_downloads_dir: str
    run_stats: Dict[str, int]
    headers: Dict[str, str]


def extract_pdf_text(filepath):
    try:
        doc = fitz.open(filepath)
        text = ""
        for i in range(min(25, doc.page_count)):
            text += doc.load_page(i).get_text() + "\n"
        doc.close()
        return text
    except Exception:
        return ""


def process_single_opportunity(r, runtime: ProcessingRuntime):
    title = r.get("title") or r.get("solicitationNumber") or r.get("_id") or "unknown opportunity"
    conn = None
    cur = None
    try:
        if not r.get("_detail_record"):
            detail_record = fetch_opportunity_details(runtime.headers, r.get("_id"))
            if detail_record:
                r["_detail_record"] = detail_record

        context = build_processing_context(
            r,
            clean_html_text,
            extract_contact,
            extract_contact_details,
            extract_contact_address,
            first_nonempty,
            normalize_date,
            evaluate_record,
        )
        title = context.title
        opp_id = context.opp_id
        notice_id = context.notice_id
        rule_eval = context.rule_eval
        desc = context.desc
        opportunity = context.opportunity
        snapshot = context.snapshot
        deadline = context.deadline
        updated_date = context.updated_date

        conn = get_db_conn(retries=6, retry_delay_seconds=5)
        cur = conn.cursor()

        existing_state = load_existing_state(cur, notice_id)
        rules_hash = get_rules_fingerprint()

        print(f"Processing: {title}")

        explicit_naics = [str(code).strip() for code in getattr(opportunity, 'naics', []) or [] if str(code).strip()]
        core_naics = set(get_core_naics())
        if explicit_naics and not any(code in core_naics for code in explicit_naics):
            print(
                f"Skipping non-core NAICS opportunity before persistence: {title} "
                f"(notice_id={notice_id}, naics={', '.join(explicit_naics)})"
            )
            return None

        content_hash = compute_content_hash(
            build_processing_fingerprint_payload(
                title=title,
                notice_id=notice_id,
                description=desc,
                updated_date=updated_date,
                deadline=deadline,
                set_aside=rule_eval.set_aside,
                notice_type=rule_eval.notice_type,
                naics_code=rule_eval.naics_code,
                agency=context.agency,
                office=context.office,
                query_bundle=r.get('_query_bundle', []),
                query_set_aside_variant=r.get('_query_set_aside_variant', []),
            )
        )

        if should_skip_reevaluation(existing_state, content_hash, rules_hash):
            print(f"Skipping unchanged evaluation for {title} (notice_id={notice_id}); content and rules unchanged.")
            persist_unchanged_evaluation_result(cur, notice_id, content_hash, rules_hash, existing_state.recommendation, runtime.run_id)
            conn.commit()
            update_run_stats_for_unchanged_evaluation(runtime.run_stats, existing_state.recommendation)
            return None

        persist_opportunity(cur, snapshot, runtime.run_id)
        conn.commit()

        if not rule_eval.passes:
            result = handle_rule_filtered(
                cur,
                context,
                r,
                runtime.run_id,
                runtime.run_stats,
                compute_content_hash,
                rules_hash,
                persist_rule_filtered_result,
            )
            conn.commit()
            return result

        pdf_text, downloaded_files, attachments = fetch_attachment_text(
            opp_id,
            runtime.headers,
            runtime.downloads_dir,
            extract_pdf_text,
        )
        opportunity = update_model_attachments(opportunity, attachments)

        requirements = generate_requirements(title, desc, pdf_text)
        opportunity = update_model_requirements(opportunity, requirements)

        hard_eval = evaluate_hard_rules(r, rule_eval, requirements)
        score_context = build_score_context(rule_eval, hard_eval, requirements)
        score = score_opportunity(title, desc, pdf_text, score_context)

        result = None
        if score:
            context = replace(context, requirements=requirements)
            scored = score_and_classify_opportunity(
                r,
                rule_eval,
                hard_eval,
                score,
                requirements,
                opportunity,
                notice_id,
                classify_with_policy,
                score_opportunity_dimensions,
                compute_win_probability,
                load_rules,
                normalize_win_probability_value,
            )
            opportunity = scored.opportunity
            recommendation = scored.recommendation
            classification = scored.classification

            persist_scored_opportunity(cur, notice_id, rule_eval, scored)
            conn.commit()
            print(f"Finished: {title} -> {recommendation}")

            result = finalize_scored_opportunity(
                cur=cur,
                context=context,
                record=r,
                scored=scored,
                runtime=runtime,
                downloaded_files=downloaded_files,
                existing_state=existing_state,
                generate_docs_and_package=generate_docs_and_package,
                write_opportunity_description=write_opportunity_description,
                build_target_dir=build_target_dir,
                move_downloaded_files=move_downloaded_files,
                compute_content_hash=compute_content_hash,
                rules_hash=rules_hash,
            )

        return result
    except Exception as e:
        increment_run_stat(runtime.run_stats, 'processing_errors')
        print(f"Error processing {title}: {e}")
        traceback.print_exc()
        return None
    finally:
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        if cur is not None:
            try:
                cur.close()
            except Exception:
                pass
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
