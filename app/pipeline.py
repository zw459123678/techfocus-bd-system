import os
import requests
import json
import traceback
import fitz
import psycopg2
from dotenv import load_dotenv
import concurrent.futures
import html
import re

import subprocess
import sys
import hashlib
from datetime import datetime
from app.ai_scoring import score_opportunity
from app.emailing import send_go_package, send_summary_email
from app.rule_engine import evaluate_record, classify_opportunity, load_rules
from app.opportunity_scoring import score_opportunity_dimensions
from app.hard_rule_engine import evaluate_hard_rules
from app.win_probability import compute_win_probability
from app.classification_policy import classify_with_policy
from app.pipeline_config import HEADERS, TARGET_NAICS, QUERY_BUNDLES, SET_ASIDE_VARIANTS, RESULTS_PER_QUERY, build_run_stats, build_runtime_paths
from app.sam_fetcher import fetch_query_matrix_results
from app.digest_builder import append_ranked_items, build_summary_lines
from app.digest_queries import fetch_notable_no_go_rows, fetch_top_go_rows, fetch_top_rule_watch_rows, fetch_top_watch_rows
from app.email_policy import decide_go_email_action
from app.workflow_persistence import derive_workflow_state, persist_rule_filtered_result, persist_workflow_state
from app.pipeline_helpers import (
    build_target_dir,
    fetch_attachment_text,
    generate_docs_and_package,
    generate_requirements,
    move_downloaded_files,
    write_opportunity_description,
)
from app.persistence import persist_artifact_files, persist_generated_docs
from app.score_persistence import persist_score
from app.opportunity_snapshot import build_opportunity_snapshot
from app.opportunity_persistence import persist_opportunity
from app.run_history import persist_run_history
from app.opportunity_context import build_processing_context
from app.opportunity_model import update_model_attachments, update_model_classification, update_model_requirements, update_model_scoring, update_model_workflow, write_canonical_opportunity_json
from app.rule_filter_handler import handle_rule_filtered
from app.go_email_handler import handle_go_email
from app.opportunity_result import update_run_stats_for_recommendation

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Config & Auth
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
RUNTIME_PATHS = build_runtime_paths(REPO_ROOT)
RUN_ID = RUNTIME_PATHS['run_id']
DOWNLOADS_DIR = RUNTIME_PATHS['downloads_dir']
RUN_DOWNLOADS_DIR = RUNTIME_PATHS['run_downloads_dir']
RUN_REPORTS_DIR = RUNTIME_PATHS['run_reports_dir']
RUN_STATS = build_run_stats()

def get_db_conn():
    return psycopg2.connect(
        dbname="sam_opportunities", user="techfocus", password="techfocus_pass",
        host="localhost", port="5432"
    )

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


def clean_html_text(raw_text):
    if not raw_text:
        return ""
    text = html.unescape(str(raw_text))
    text = re.sub(r'(?i)<\s*br\s*/?\s*>', '\n', text)
    text = re.sub(r'(?i)<\s*/\s*p\s*>', '\n\n', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'<[^\n>]*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def first_nonempty(*values):
    for value in values:
        if value:
            return value
    return ""


def normalize_date(value):
    if not value:
        return None
    text = str(value).strip()
    return text[:10] if len(text) >= 10 else text


def extract_contact(record):
    contacts = record.get('pointOfContact') or record.get('pointOfContacts') or []
    if isinstance(contacts, dict):
        contacts = [contacts]
    if contacts:
        contact = contacts[0] or {}
        name = first_nonempty(contact.get('fullName'), contact.get('name'))
        email = first_nonempty(contact.get('email'), contact.get('emailAddress'))
        return name, email
    return "", ""


def compute_content_hash(payload):
    normalized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def normalize_win_probability_value(win_probability):
    mapping = {
        'high': 0.75,
        'medium': 0.5,
        'low': 0.25,
    }
    if win_probability is None:
        return None
    text = str(win_probability).strip().lower()
    if text in mapping:
        return mapping[text]
    try:
        value = float(text)
        if value > 1:
            value = value / 100.0
        return max(0.0, min(1.0, value))
    except Exception:
        return None


def ensure_run_record(raw_hits=0, unique_hits=0):
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO pipeline_runs (run_id, raw_hits, unique_hits)
        VALUES (%s, %s, %s)
        ON CONFLICT (run_id) DO UPDATE SET raw_hits = EXCLUDED.raw_hits, unique_hits = EXCLUDED.unique_hits
        ''',
        (RUN_ID, raw_hits, unique_hits)
    )
    conn.commit()
    cur.close()
    conn.close()


def finalize_run_record(raw_hits, unique_hits):
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute(
        '''
        UPDATE pipeline_runs
        SET finished_at = CURRENT_TIMESTAMP,
            raw_hits = %s,
            unique_hits = %s,
            go_count = %s,
            watch_count = %s,
            no_go_count = %s,
            go_emails_sent = %s,
            go_emails_skipped = %s,
            summary_email_sent = TRUE
        WHERE run_id = %s
        ''',
        (
            raw_hits,
            unique_hits,
            RUN_STATS['new_goes'],
            RUN_STATS['watches'],
            RUN_STATS['no_gos'],
            RUN_STATS['go_emails_sent'],
            RUN_STATS['go_emails_skipped'],
            RUN_ID,
        )
    )
    conn.commit()
    cur.close()
    conn.close()


def process_single_opportunity(r):
    try:
        context = build_processing_context(
            r,
            clean_html_text,
            extract_contact,
            first_nonempty,
            normalize_date,
            evaluate_record,
        )
        title = context['title']
        opp_id = context['opp_id']
        notice_id = context['notice_id']
        agency = context['agency']
        office = context['office']
        rule_eval = context['rule_eval']
        desc = context['desc']
        opportunity = context['opportunity']
        snapshot = context['snapshot']
        poc_name = context['poc_name']
        poc_email = context['poc_email']
        deadline = context['deadline']
        posted_date = context['posted_date']
        updated_date = context['updated_date']
        contract_type = context['contract_type']
        place_of_performance = context['place_of_performance']

        # Open individual connection per thread
        conn = get_db_conn()
        cur = conn.cursor()

        cur.execute(
            "SELECT last_content_hash, last_email_hash, last_recommendation, workflow_status FROM opportunities WHERE notice_id = %s",
            (notice_id,)
        )
        existing_row = cur.fetchone()
        existing_content_hash = existing_row[0] if existing_row else None
        existing_email_hash = existing_row[1] if existing_row else None
        existing_recommendation = existing_row[2] if existing_row else None
        existing_workflow_status = existing_row[3] if existing_row else 'DISCOVERED'

        print(f"Processing: {title}")

        initial_classification = classify_opportunity(rule_eval)
        opportunity = update_model_classification(opportunity, initial_classification)
        persist_opportunity(cur, snapshot, initial_classification, RUN_ID)
        conn.commit()
        
        if not rule_eval.get('passes'):
            result = handle_rule_filtered(
                cur,
                context,
                r,
                RUN_ID,
                RUN_STATS,
                compute_content_hash,
                persist_rule_filtered_result,
            )
            conn.commit()
            cur.close()
            conn.close()
            return result

        # Step 2: Fetch Attachments
        pdf_text, downloaded_files, attachments = fetch_attachment_text(opp_id, HEADERS, DOWNLOADS_DIR, extract_pdf_text)
        opportunity = update_model_attachments(opportunity, attachments)

        # Step 3: Extract requirements
        requirements = generate_requirements(title, desc, pdf_text)
        opportunity = update_model_requirements(opportunity, requirements)

        hard_eval = evaluate_hard_rules(r, rule_eval)

        # Step 4: Score with AI
        score = score_opportunity(title, desc, pdf_text, {
            'rule_score': rule_eval.get('rule_score', 0),
            'score_breakdown': rule_eval.get('score_breakdown', {}),
            'notice_type': rule_eval.get('notice_type'),
            'deadline_date': rule_eval.get('deadline_date'),
            'is_past_due': rule_eval.get('is_past_due', False),
            'rule_reasons': rule_eval.get('reasons', []),
            'hard_disposition': hard_eval.get('hard_disposition'),
            'hard_reasons': hard_eval.get('hard_reasons', []),
            'requirements': requirements,
        })
        
        result = None
        submission_package = None
        if score:
            score = {**score, **score_opportunity_dimensions(r, rule_eval, score, requirements)}
            score = {**score, **compute_win_probability(score, load_rules().get('dimension_weights', {}))}
            opportunity = update_model_scoring(opportunity, score)
            recommendation = score.get('recommendation', 'NO-GO')
            classification = classify_with_policy(rule_eval, hard_eval, score, recommendation)
            opportunity = update_model_classification(opportunity, classification)
            win_probability_value = score.get('win_probability_value') or normalize_win_probability_value(score.get('win_probability', ''))
            rule_reason = '; '.join(rule_eval.get('reasons', []))
            ai_reason = score.get('reason', '')
            combined_reason = f"Rules: {rule_reason}\nAI: {ai_reason}" if rule_reason else ai_reason
            suggested_next_step = score.get('suggested_next_step', '')
            persist_score(
                cur,
                notice_id,
                rule_eval,
                classification,
                recommendation,
                score,
                combined_reason,
                suggested_next_step,
                win_probability_value,
            )
            conn.commit()
            print(f"Finished: {title} -> {recommendation}")
            
            safe_title = "".join([c for c in title if c.isalpha() or c.isdigit() or c==" "]).rstrip()[:50]
            folder_name = f"{opp_id}_{safe_title}"
            target_dir = build_target_dir(RUN_DOWNLOADS_DIR, recommendation, folder_name)
            content_hash = compute_content_hash({
                'title': title,
                'notice_id': notice_id,
                'description': desc,
                'updated_date': updated_date,
                'deadline': deadline,
                'set_aside': rule_eval.get('set_aside', ''),
                'recommendation': recommendation,
                'query_bundle': r.get('_query_bundle', []),
                'query_set_aside_variant': r.get('_query_set_aside_variant', []),
            })

            write_opportunity_description(
                target_dir,
                RUN_ID,
                title,
                opp_id,
                rule_eval.get('naics_code', ''),
                rule_eval.get('set_aside', ''),
                rule_eval.get('reasons', []),
                desc,
            )

            move_downloaded_files(downloaded_files, target_dir)

            if recommendation in {"GO", "WATCH"}:
                docs, written_docs, submission_package, proposal_docx_path = generate_docs_and_package(
                    REPO_ROOT,
                    target_dir,
                    notice_id,
                    title,
                    agency,
                    r.get('subTier'),
                    office,
                    rule_eval.get('naics_code', ''),
                    rule_eval.get('set_aside', ''),
                    deadline,
                    f"https://sam.gov/opp/{opp_id}/view",
                    desc,
                    classification,
                    recommendation,
                    score,
                    ai_reason,
                    suggested_next_step,
                    requirements,
                    folder_name,
                )
                persist_generated_docs(cur, notice_id, written_docs)
                persist_artifact_files(cur, notice_id, [
                    submission_package.get('metadata_path'),
                    submission_package.get('checklist_path'),
                    submission_package.get('manifest_path'),
                ])
                conn.commit()

                if recommendation == "GO":
                    is_new_or_upgraded_go, is_material_go_update = handle_go_email(
                        cur,
                        title,
                        opp_id,
                        target_dir,
                        proposal_docx_path,
                        docs,
                        ai_reason,
                        notice_id,
                        content_hash,
                        existing_recommendation,
                        existing_email_hash,
                        RUN_ID,
                        RUN_STATS,
                        decide_go_email_action,
                        send_go_package,
                        persist_run_history,
                    )
            
            if recommendation != "GO":
                persist_run_history(cur, RUN_ID, notice_id, recommendation, content_hash, False, 'no-go-or-watch')

            derived_state = derive_workflow_state(classification, submission_package, recommendation)
            workflow_status = persist_workflow_state(
                cur,
                notice_id,
                content_hash,
                recommendation,
                RUN_ID,
                classification,
                derived_state,
                existing_workflow_status,
            )
            opportunity = update_model_workflow(opportunity, {**derived_state, 'workflow_status': workflow_status})
            cur.execute(
                '''
                UPDATE opportunities
                SET attachments_json = %s,
                    links_json = %s,
                    parsed_requirements_json = %s,
                    workflow_json = %s,
                    canonical_json = %s,
                    source_status = %s,
                    pipeline_status = %s,
                    assigned_to = %s,
                    raw_description = %s,
                    normalized_description = %s,
                    solicitation_number = %s,
                    source_record_id = %s,
                    opportunity_id = %s,
                    psc_code = %s
                WHERE notice_id = %s
                ''',
                (
                    json.dumps(opportunity.get('attachments', [])),
                    json.dumps(opportunity.get('links', {})),
                    json.dumps(opportunity.get('parsed_requirements', {})),
                    json.dumps(opportunity.get('workflow', {})),
                    json.dumps(opportunity),
                    opportunity.get('source_status'),
                    opportunity.get('pipeline_status'),
                    opportunity.get('workflow', {}).get('assigned_to'),
                    opportunity.get('raw_description'),
                    opportunity.get('normalized_description'),
                    opportunity.get('solicitation_number'),
                    opportunity.get('source_record_id'),
                    opportunity.get('opportunity_id'),
                    ', '.join(opportunity.get('psc', [])),
                    notice_id,
                )
            )
            write_canonical_opportunity_json(os.path.join(target_dir, 'opportunity.json'), opportunity)
            conn.commit()

            result = update_run_stats_for_recommendation(
                RUN_STATS,
                recommendation,
                (title, score.get("reason"), f"https://sam.gov/opp/{opp_id}/view"),
                is_new_or_upgraded_go if recommendation == 'GO' else False,
                is_material_go_update if recommendation == 'GO' else False,
            )


        cur.close()
        conn.close()
        return result
    except Exception as e:
        print(f"Error processing {title}: {e}")
        traceback.print_exc()
        return None

def process_daily():
    print("--- Starting Daily SAM.gov Capture & AI Scoring (Optimized & Saving PDFs) ---")
    print(f"Rule engine active. NAICS prefilter: {', '.join(TARGET_NAICS)}")

    raw_results, results, query_stats = fetch_query_matrix_results(
        HEADERS,
        TARGET_NAICS,
        QUERY_BUNDLES,
        SET_ASIDE_VARIANTS,
        RESULTS_PER_QUERY,
    )
    ensure_run_record(len(raw_results), len(results))
    print(f"Run ID: {RUN_ID}")
    print(f"Fetched {len(raw_results)} raw opportunities across query matrix.")
    print(f"Unique opportunities after dedupe: {len(results)}")
    
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    os.makedirs(RUN_DOWNLOADS_DIR, exist_ok=True)
    os.makedirs(os.path.join(RUN_DOWNLOADS_DIR, "GO_Opportunities"), exist_ok=True)
    os.makedirs(os.path.join(RUN_DOWNLOADS_DIR, "WATCH_Opportunities"), exist_ok=True)
    os.makedirs(os.path.join(RUN_DOWNLOADS_DIR, "NOGO_Opportunities"), exist_ok=True)
    os.makedirs(RUN_REPORTS_DIR, exist_ok=True)
    
    new_goes = []
    rule_watches = []
    
    # Run in parallel using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(process_single_opportunity, r) for r in results]
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if not res:
                continue
            if isinstance(res, tuple) and len(res) == 4 and res[0] == 'RULE_WATCH':
                rule_watches.append(res[1:])
            else:
                new_goes.append(res)
    
    print("\n--- Summary Report ---")
    print(f"GO candidates this run: {RUN_STATS['go_candidates']}")
    print(f"New or upgraded GO this run: {RUN_STATS['new_goes']}")
    print(f"Materially updated GO this run: {RUN_STATS['updated_goes']}")
    print(f"Unchanged GO skipped this run: {RUN_STATS['unchanged_goes']}")
    if new_goes:
        for title, reason, url in new_goes:
            print(f"\n- {title}\n  URL: {url}\n  Reason: {reason}")
    else:
        print("No GO candidates found this run.")
    if rule_watches:
        print(f"\nRule-WATCH opportunities: {len(rule_watches)}")
        for title, reason, url in rule_watches[:10]:
            print(f"- {title}\n  URL: {url}\n  Rule Watch Reason: {reason}")

    print("\nGenerating final report files...")
    report_env = os.environ.copy()
    report_env['REPORTS_DIR'] = RUN_REPORTS_DIR
    subprocess.run([sys.executable, "-m", "app.reporting"], cwd=REPO_ROOT, env=report_env, check=False)

    classification_counts = {}
    try:
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute("SELECT go_type, COUNT(*) FROM opportunities WHERE last_run_id = %s GROUP BY go_type", (RUN_ID,))
        classification_counts = {k: v for k, v in cur.fetchall() if k}
        top_go_rows = fetch_top_go_rows(cur)
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Failed to load GO opportunities for summary email: {e}")
        top_go_rows = []

    summary_lines = build_summary_lines(RUN_ID, RUN_STATS, rule_watches, query_stats, classification_counts=classification_counts, model_version='bd_100_v1', policy_version='classification_policy_v1')

    append_ranked_items(summary_lines, "Top GO candidates this run (sorted by score):", top_go_rows)

    try:
        conn = get_db_conn()
        cur = conn.cursor()
        top_watch_rows = fetch_top_watch_rows(cur)
        top_rule_watch_rows = fetch_top_rule_watch_rows(cur)
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Failed to load WATCH opportunities for summary email: {e}")
        top_watch_rows = []
        top_rule_watch_rows = []

    append_ranked_items(summary_lines, "Top AI WATCH items to monitor (sorted by score):", top_watch_rows)
    append_ranked_items(summary_lines, "Top Rule-WATCH items to monitor:", top_rule_watch_rows, row_type='rule_watch')

    try:
        conn = get_db_conn()
        cur = conn.cursor()
        no_go_rows = fetch_notable_no_go_rows(cur)
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Failed to load NO-GO opportunities for summary email: {e}")
        no_go_rows = []

    append_ranked_items(summary_lines, "Notable NO-GO items:", no_go_rows[:10], row_type='no_go')

    summary_lines.append("Artifact locations:")
    summary_lines.append(f"- Reports: {RUN_REPORTS_DIR}")
    summary_lines.append(f"- Downloads: {RUN_DOWNLOADS_DIR}")
    summary_lines.append("")
    summary_lines.append("Attached files:")
    summary_lines.append("- Master_Opportunities_Summary.xlsx (full structured data)")
    summary_lines.append("- Daily_SAM_Opportunities_Report.md (full narrative report)")
    summary_lines.append("")

    summary_attachments = [
        os.path.join(RUN_REPORTS_DIR, 'Master_Opportunities_Summary.xlsx'),
        os.path.join(RUN_REPORTS_DIR, 'Daily_SAM_Opportunities_Report.md'),
    ]

    send_summary_email(
        f"SAM.gov Daily BD Digest — New GO: {RUN_STATS['new_goes']} | Updated GO: {RUN_STATS['updated_goes']} | GO-BID: {classification_counts.get('GO_BID', 0)} | GO-CAPTURE: {classification_counts.get('GO_CAPTURE', 0)} | GO-INTEL: {classification_counts.get('GO_INTEL', 0)}",
        "\n".join(summary_lines),
        summary_attachments,
    )
    finalize_run_record(len(raw_results), len(results))

if __name__ == "__main__":
    process_daily()
