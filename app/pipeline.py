import os
import requests
import json
import traceback
import fitz
from dotenv import load_dotenv
import concurrent.futures

import subprocess
import sys
import hashlib
from app.ai_scoring import score_opportunity
from app.emailing import send_go_package, send_summary_email
from app.rule_engine import evaluate_record, classify_opportunity, load_rules
from app.opportunity_scoring import score_opportunity_dimensions
from app.hard_rule_engine import evaluate_hard_rules
from app.win_probability import compute_win_probability
from app.classification_policy import classify_with_policy
from app.pipeline_config import HEADERS, TARGET_NAICS, QUERY_BUNDLES, SET_ASIDE_VARIANTS, RESULTS_PER_QUERY, build_run_stats, build_runtime_paths
from app.sam_fetcher import fetch_query_matrix_results
from app.email_policy import decide_go_email_action
from app.workflow_persistence import persist_rule_filtered_result
from app.pipeline_helpers import (
    build_target_dir,
    fetch_attachment_text,
    generate_docs_and_package,
    generate_requirements,
    move_downloaded_files,
    write_opportunity_description,
)
from app.opportunity_snapshot import build_opportunity_snapshot
from app.opportunity_persistence import persist_opportunity
from app.run_history import persist_run_history
from app.opportunity_context import build_processing_context
from app.opportunity_model import update_model_attachments, update_model_classification, update_model_requirements
from app.rule_filter_handler import handle_rule_filtered
from app.pipeline_postprocess import (
    create_artifacts_and_email,
    persist_final_opportunity_state,
    persist_scored_opportunity,
    score_and_classify_opportunity,
    write_final_opportunity_json,
)
from app.pipeline_runtime import ensure_run_record, ensure_runtime_dirs, finalize_run_record, get_db_conn
from app.run_digest import build_run_digest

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
    text = str(raw_text)
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('<br>', '\n').replace('<br/>', '\n').replace('<br />', '\n')
    text = text.replace('</p>', '\n\n')
    while '<' in text and '>' in text:
        start = text.find('<')
        end = text.find('>', start)
        if end == -1:
            break
        text = text[:start] + text[end + 1:]
    text = '\n'.join(line.strip() for line in text.splitlines())
    while '\n\n\n' in text:
        text = text.replace('\n\n\n', '\n\n')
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
        if score:
            context['requirements'] = requirements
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
            opportunity = scored['opportunity']
            recommendation = scored['recommendation']
            classification = scored['classification']

            persist_scored_opportunity(cur, notice_id, rule_eval, scored)
            conn.commit()
            print(f"Finished: {title} -> {recommendation}")

            artifact_result = create_artifacts_and_email(
                cur,
                context,
                r,
                scored,
                RUN_ID,
                RUN_STATS,
                REPO_ROOT,
                RUN_DOWNLOADS_DIR,
                generate_docs_and_package,
                write_opportunity_description,
                build_target_dir,
                move_downloaded_files,
                compute_content_hash,
                persist_run_history,
                decide_go_email_action,
                send_go_package,
                downloaded_files,
                existing_recommendation,
                existing_email_hash,
            )
            conn.commit()

            opportunity = persist_final_opportunity_state(
                cur,
                notice_id,
                opportunity,
                classification,
                artifact_result['submission_package'],
                recommendation,
                artifact_result['content_hash'],
                RUN_ID,
                existing_workflow_status,
            )
            write_final_opportunity_json(artifact_result['target_dir'], opportunity)
            conn.commit()
            result = artifact_result['result']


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
    ensure_run_record(get_db_conn, RUN_ID, len(raw_results), len(results))
    print(f"Run ID: {RUN_ID}")
    print(f"Fetched {len(raw_results)} raw opportunities across query matrix.")
    print(f"Unique opportunities after dedupe: {len(results)}")
    
    ensure_runtime_dirs(DOWNLOADS_DIR, RUN_DOWNLOADS_DIR, RUN_REPORTS_DIR)
    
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

    summary_lines, classification_counts = build_run_digest(get_db_conn, RUN_ID, RUN_STATS, rule_watches, query_stats)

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
    finalize_run_record(get_db_conn, RUN_ID, RUN_STATS, len(raw_results), len(results))

if __name__ == "__main__":
    process_daily()
