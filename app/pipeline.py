import os
import requests
import json
import fitz
import psycopg2
import google.generativeai as genai
from dotenv import load_dotenv
import concurrent.futures
import html
import re

import subprocess
import sys
import hashlib
from datetime import datetime
from urllib.parse import quote_plus

from app.doc_generator import generate_go_docs, write_generated_docs
from app.emailing import send_go_package, send_summary_email
from app.proposal_docx import build_proposal_docx
from app.rule_engine import evaluate_record, classify_opportunity, get_core_naics
from app.workflow import assemble_submission_package
from app.state_machine import can_transition
from app.requirement_extractor import extract_requirements

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Config & Auth
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/hal+json'
}
TARGET_NAICS = get_core_naics()
REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
DOWNLOADS_DIR = os.path.join(REPO_ROOT, "downloads")

QUERY_BUNDLES = [
    ["artificial intelligence", "data analytics", "data engineering"],
    ["cloud", "software development", "systems integration"],
    ["cybersecurity", "zero trust", "vulnerability assessment"],
    ["digital modernization", "platform engineering", "devsecops"],
    ["systems engineering", "mission support", "mission software"],
]
RUN_ID = datetime.now().strftime("%Y-%m-%d_%H%M%S")
RUN_DOWNLOADS_DIR = os.path.join(DOWNLOADS_DIR, "runs", RUN_ID)
RUN_REPORTS_DIR = os.path.join(REPO_ROOT, "outputs", "reports", "runs", RUN_ID)
RUN_STATS = {
    "go_emails_sent": 0,
    "go_emails_skipped": 0,
    "go_candidates": 0,
    "new_goes": 0,
    "updated_goes": 0,
    "unchanged_goes": 0,
    "watches": 0,
    "no_gos": 0,
}
SET_ASIDE_VARIANTS = [
    ("all", None),
    ("wosb", "WOSB"),
    ("8a", "8(a)"),
    ("small-business", "small business"),
]
RESULTS_PER_QUERY = 50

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


def score_opportunity(title, description, pdf_text, rule_context=None):
    rule_context = rule_context or {}
    prompt = f"""You are a senior Business Development Manager for an IT Gov Con firm.
Specialties: Custom Software Development, AI, Data Analytics, Cyber, Cloud, Systems Engineering.

Analyze this Gov Opportunity (Title, Summary, SOW). Give a GO, WATCH, or NO-GO recommendation based on whether it matches our combined TechFocus + Paragon capability base.

Available combined strengths include custom software development, AI/ML, data analytics, cloud, cybersecurity, systems engineering, mission support, information technology, workforce development, compliance/GRC, vCISO-style security support, vulnerability assessments, remediation planning, and security program implementation.

Important strategic judgment rule: full-and-open Space Force / space R&D / space test-and-range opportunities under NAICS 541715, especially around Colorado Springs / Schriever / Peterson and dominated by major incumbents like Leidos, Northrop, Raytheon, or Boeing, should generally be treated as NO-GO unless there is a very specific and credible narrow subcontract wedge. If the opportunity appears to require deep space systems engineering, real space test & range experience, or likely TS/SCI + SAP access beyond current TechFocus positioning, do not mark it GO.

Time filter policy:
- Past-due solicitations must not be rated GO.
- Past-due sources sought / RFIs may still be relevant for capture awareness, but should usually be WATCH rather than GO unless there is a compelling reason.
- If rule context marks the record as past due, respect that heavily.

Use WATCH when the opportunity is relevant enough to monitor or review manually, but not yet strong enough for a confident GO.

TITLE: {title}
SUMMARY: {description}
RULE CONTEXT: {json.dumps(rule_context, ensure_ascii=False)}
SOW / REQUIREMENTS (from attached PDF): {pdf_text[:15000]}

Provide EXACTLY this JSON format (no extra text):
{{
  "recommendation": "GO" or "WATCH" or "NO-GO",
  "win_probability": "High" or "Medium" or "Low",
  "reason": "Short 2 sentence explanation",
  "risks": ["Risk 1"],
  "missing_capabilities": ["Missing 1"],
  "suggested_next_step": "One concrete next action"
}}
"""
    try:
        model = genai.GenerativeModel('gemini-2.5-pro')
        response = model.generate_content(prompt)
        raw_text = response.text.strip()
        if raw_text.startswith("```json"): raw_text = raw_text[7:-3].strip()
        elif raw_text.startswith("```"): raw_text = raw_text[3:-3].strip()
        return json.loads(raw_text)
    except Exception as e:
        print(f"Error calling Gemini: {e}")
        return None

def process_single_opportunity(r):
    title = r.get('title')
    try:
        opp_id = r.get('_id')
        notice_id = r.get('solicitationNumber') or opp_id
        agency = r.get('department')
        office = r.get('office')
        rule_eval = evaluate_record(r)
        raw_desc = r.get('descriptions', [{}])[0].get('content', '') if r.get('descriptions') else ''
        desc = clean_html_text(raw_desc)
        poc_name, poc_email = extract_contact(r)
        deadline = normalize_date(first_nonempty(r.get('responseDeadLine'), r.get('responseDeadline'), r.get('archiveDate')))
        posted_date = normalize_date(first_nonempty(r.get('postedDate'), r.get('publishDate')))
        updated_date = normalize_date(first_nonempty(r.get('modifiedDate'), r.get('lastModifiedDate')))
        contract_type = first_nonempty(r.get('type'), r.get('noticeType'))
        place_of_performance = first_nonempty(r.get('placeOfPerformanceText'), r.get('placeOfPerformance'))
        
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
        
        # Insert into main table
        def _val(x):
            return str(x) if isinstance(x, dict) else x

        initial_classification = classify_opportunity(rule_eval)

        cur.execute('''
            INSERT INTO opportunities 
            (notice_id, source, title, agency, subagency, office, notice_type, naics_code, set_aside, posted_date, updated_date, deadline, description, contract_type, place_of_performance, poc_name, poc_email, url, status, go_type, tier, effort_level, workflow_status, proposal_status, submission_status, first_seen_at, last_seen_at, last_run_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, %s)
            ON CONFLICT (notice_id) DO UPDATE SET
                source = EXCLUDED.source,
                agency = EXCLUDED.agency,
                subagency = EXCLUDED.subagency,
                office = EXCLUDED.office,
                notice_type = EXCLUDED.notice_type,
                naics_code = EXCLUDED.naics_code,
                set_aside = EXCLUDED.set_aside,
                posted_date = EXCLUDED.posted_date,
                updated_date = EXCLUDED.updated_date,
                deadline = EXCLUDED.deadline,
                description = EXCLUDED.description,
                contract_type = EXCLUDED.contract_type,
                place_of_performance = EXCLUDED.place_of_performance,
                poc_name = EXCLUDED.poc_name,
                poc_email = EXCLUDED.poc_email,
                url = EXCLUDED.url,
                status = EXCLUDED.status,
                go_type = EXCLUDED.go_type,
                tier = EXCLUDED.tier,
                effort_level = EXCLUDED.effort_level,
                workflow_status = EXCLUDED.workflow_status,
                last_seen_at = CURRENT_TIMESTAMP,
                last_run_id = EXCLUDED.last_run_id
        ''', (
            _val(notice_id),
            'sam.gov',
            _val(title),
            _val(agency),
            _val(r.get('subTier')),
            _val(office),
            _val(rule_eval.get('notice_type', 'other')),
            _val(rule_eval.get('naics_code', '')),
            _val(rule_eval.get('set_aside', '')),
            _val(posted_date),
            _val(updated_date),
            _val(deadline),
            _val(desc),
            _val(contract_type),
            str(place_of_performance),
            _val(poc_name),
            _val(poc_email),
            f"https://sam.gov/opp/{opp_id}/view",
            'Rule-Passed' if rule_eval.get('passes') else ('Rule-Watch' if rule_eval.get('rule_disposition') == 'watch' else 'Rule-Rejected'),
            initial_classification.get('go_type', 'WATCH'),
            initial_classification.get('tier', 'OPPORTUNITY'),
            initial_classification.get('effort_level', 'low'),
            initial_classification.get('workflow_status', 'DISCOVERED'),
            'not_started',
            'not_submitted',
            RUN_ID,
        ))
        conn.commit()
        
        if not rule_eval.get('passes'):
            disposition = rule_eval.get('rule_disposition')
            content_hash = compute_content_hash({
                'title': title,
                'notice_id': notice_id,
                'description': desc,
                'updated_date': posted_date,
                'deadline': deadline,
                'set_aside': rule_eval.get('set_aside', ''),
                'rule_reasons': rule_eval.get('reasons', []),
                'query_bundle': r.get('_query_bundle', []),
                'query_set_aside_variant': r.get('_query_set_aside_variant', []),
            })
            cur.execute(
                '''
                UPDATE opportunities
                SET last_processed_at = CURRENT_TIMESTAMP,
                    last_content_hash = %s,
                    last_recommendation = %s
                WHERE notice_id = %s
                ''',
                (content_hash, 'WATCH' if disposition == 'watch' else 'NO-GO', notice_id)
            )
            cur.execute(
                '''
                INSERT INTO opportunity_run_history (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
                VALUES (%s, %s, %s, %s, FALSE, %s)
                ''',
                (RUN_ID, notice_id, 'WATCH' if disposition == 'watch' else 'NO-GO', content_hash, 'rule-filtered')
            )
            conn.commit()
            if disposition == 'watch':
                RUN_STATS['watches'] += 1
                print(f"Rule-watch: {title} :: {'; '.join(rule_eval.get('reasons', []))}")
                cur.close()
                conn.close()
                return ('RULE_WATCH', title, '; '.join(rule_eval.get('reasons', [])), f"https://sam.gov/opp/{opp_id}/view")
            RUN_STATS['no_gos'] += 1
            print(f"Rule-rejected: {title} :: {'; '.join(rule_eval.get('reasons', []))}")
            cur.close()
            conn.close()
            return None

        # Step 2: Fetch Attachments
        res_url = f"https://sam.gov/api/prod/opps/v3/opportunities/{opp_id}/resources"
        attach_res = requests.get(res_url, headers=HEADERS, verify=False)
        pdf_text = ""
        
        downloaded_files = []
        if attach_res.status_code == 200:
            data = attach_res.json()
            lists = data.get('_embedded', {}).get('opportunityAttachmentList', [])
            for lst in lists:
                for att in lst.get('attachments', []):
                    if att.get('mimeType') == '.pdf':
                        res_id = att.get('resourceId')
                        name = att.get('name')
                        down_url = f"https://sam.gov/api/prod/opps/v3/opportunities/resources/files/{res_id}/download"
                        
                        pdf_req = requests.get(down_url, headers={'User-Agent': HEADERS['User-Agent'], 'Accept': '*/*'}, verify=False)
                        if pdf_req.status_code == 200:
                            # Create a specific directory for this opportunity if we decide to keep the files later
                            path = os.path.join(DOWNLOADS_DIR, f"{opp_id}_{name}")
                            with open(path, 'wb') as f: f.write(pdf_req.content)
                            pdf_text += extract_pdf_text(path) + "\n\n"
                            downloaded_files.append(path)
        
        # Step 3: Extract requirements
        requirements = extract_requirements(title, desc, pdf_text)

        # Step 4: Score with AI
        score = score_opportunity(title, desc, pdf_text, {
            'rule_score': rule_eval.get('rule_score', 0),
            'score_breakdown': rule_eval.get('score_breakdown', {}),
            'notice_type': rule_eval.get('notice_type'),
            'deadline_date': rule_eval.get('deadline_date'),
            'is_past_due': rule_eval.get('is_past_due', False),
            'rule_reasons': rule_eval.get('reasons', []),
            'requirements': requirements,
        })
        
        result = None
        submission_package = None
        if score:
            recommendation = score.get('recommendation', 'NO-GO')
            classification = classify_opportunity(rule_eval, recommendation, score.get('win_probability', ''))
            win_probability_value = normalize_win_probability_value(score.get('win_probability', ''))
            rule_reason = '; '.join(rule_eval.get('reasons', []))
            ai_reason = score.get('reason', '')
            combined_reason = f"Rules: {rule_reason}\nAI: {ai_reason}" if rule_reason else ai_reason
            suggested_next_step = score.get('suggested_next_step', '')
            cur.execute('''
                INSERT INTO opportunity_scores 
                (notice_id, fit_score, access_score, timing_score, competition_score, strategic_score, total_score, rule_score, ai_score, recommendation, win_probability, win_probability_value, reason, risks, missing_capabilities, suggested_next_step)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (notice_id) DO UPDATE SET
                    fit_score = EXCLUDED.fit_score,
                    access_score = EXCLUDED.access_score,
                    timing_score = EXCLUDED.timing_score,
                    competition_score = EXCLUDED.competition_score,
                    strategic_score = EXCLUDED.strategic_score,
                    total_score = EXCLUDED.total_score,
                    rule_score = EXCLUDED.rule_score,
                    ai_score = EXCLUDED.ai_score,
                    recommendation = EXCLUDED.recommendation,
                    win_probability = EXCLUDED.win_probability,
                    win_probability_value = EXCLUDED.win_probability_value,
                    reason = EXCLUDED.reason,
                    risks = EXCLUDED.risks,
                    missing_capabilities = EXCLUDED.missing_capabilities,
                    suggested_next_step = EXCLUDED.suggested_next_step
            ''', (
                notice_id,
                rule_eval.get('score_breakdown', {}).get('include_keywords', 0),
                (rule_eval.get('score_breakdown', {}).get('preferred_set_aside', 0) + rule_eval.get('score_breakdown', {}).get('preferred_agency', 0)),
                max(0, 10 + int(rule_eval.get('score_breakdown', {}).get('time_filter', 0))),
                max(0, 10 - abs(int(rule_eval.get('score_breakdown', {}).get('exclude_penalty', 0)))),
                max(0, int(rule_eval.get('score_breakdown', {}).get('notice_type_adjustment', 0)) + int(rule_eval.get('score_breakdown', {}).get('preferred_agency', 0))),
                rule_eval.get('rule_score', 0),
                rule_eval.get('rule_score', 0),
                json.dumps({
                    'recommendation': recommendation,
                    'classification': classification,
                    'score_breakdown': rule_eval.get('score_breakdown', {}),
                }),
                recommendation,
                score.get('win_probability', ''),
                win_probability_value,
                combined_reason,
                json.dumps(score.get('risks', [])), 
                json.dumps(score.get('missing_capabilities', [])),
                suggested_next_step,
            ))
            conn.commit()
            print(f"Finished: {title} -> {recommendation}")
            
            safe_title = "".join([c for c in title if c.isalpha() or c.isdigit() or c==" "]).rstrip()[:50]
            folder_name = f"{opp_id}_{safe_title}"
            if recommendation == "GO":
                target_dir = os.path.join(RUN_DOWNLOADS_DIR, "GO_Opportunities", folder_name)
            elif recommendation == "WATCH":
                target_dir = os.path.join(RUN_DOWNLOADS_DIR, "WATCH_Opportunities", folder_name)
            else:
                target_dir = os.path.join(RUN_DOWNLOADS_DIR, "NOGO_Opportunities", folder_name)
            os.makedirs(target_dir, exist_ok=True)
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

            with open(os.path.join(target_dir, "opportunity_description.txt"), "w", encoding="utf-8") as f:
                f.write(
                    f"Run ID: {RUN_ID}\n"
                    f"Title: {title}\n"
                    f"URL: https://sam.gov/opp/{opp_id}/view\n"
                    f"NAICS: {rule_eval.get('naics_code', '')}\n"
                    f"Set-Aside: {rule_eval.get('set_aside', '')}\n"
                    f"Rule Notes: {'; '.join(rule_eval.get('reasons', []))}\n\n"
                    f"Description:\n{desc}"
                )

            for f_path in downloaded_files:
                if os.path.exists(f_path):
                    new_path = os.path.join(target_dir, os.path.basename(f_path))
                    os.rename(f_path, new_path)

            if recommendation in {"GO", "WATCH"}:
                opportunity_payload = {
                    'title': title,
                    'agency': agency,
                    'subagency': r.get('subTier'),
                    'office': office,
                    'naics_code': rule_eval.get('naics_code', ''),
                    'set_aside': rule_eval.get('set_aside', ''),
                    'deadline': deadline,
                    'url': f"https://sam.gov/opp/{opp_id}/view",
                    'description': desc,
                }
                docs = generate_go_docs(opportunity_payload, {
                    'recommendation': recommendation,
                    'win_probability': score.get('win_probability', ''),
                    'reason': ai_reason,
                    'risks': score.get('risks', []),
                    'missing_capabilities': score.get('missing_capabilities', []),
                    'suggested_next_step': suggested_next_step,
                    'classification': classification,
                    'requirements': requirements,
                })
                written_docs = write_generated_docs(os.path.join(target_dir, 'generated_docs'), docs)
                for doc_type, path in written_docs:
                    with open(path, 'r', encoding='utf-8') as df:
                        cur.execute(
                            '''INSERT INTO generated_docs (notice_id, doc_type, content) VALUES (%s, %s, %s)''',
                            (notice_id, doc_type, df.read())
                        )
                conn.commit()

                submission_package = assemble_submission_package(
                    REPO_ROOT,
                    {
                        'notice_id': notice_id,
                        'title': title,
                        'agency': agency,
                        'subagency': r.get('subTier'),
                        'office': office,
                        'set_aside': rule_eval.get('set_aside', ''),
                        'naics_code': rule_eval.get('naics_code', ''),
                        'deadline': deadline,
                        'url': f"https://sam.gov/opp/{opp_id}/view",
                    },
                    classification,
                    docs,
                    requirements,
                )
                for artifact_path in [submission_package.get('metadata_path'), submission_package.get('checklist_path')]:
                    if artifact_path and os.path.exists(artifact_path):
                        with open(artifact_path, 'r', encoding='utf-8') as df:
                            cur.execute(
                                '''INSERT INTO generated_docs (notice_id, doc_type, content) VALUES (%s, %s, %s)''',
                                (notice_id, os.path.basename(artifact_path), df.read())
                            )
                conn.commit()

                if recommendation == "GO":
                    proposal_docx_path = build_proposal_docx(
                        REPO_ROOT,
                        {
                            'notice_id': notice_id,
                            'title': title,
                            'agency': agency,
                            'set_aside': rule_eval.get('set_aside', ''),
                            'naics_code': rule_eval.get('naics_code', ''),
                            'url': f"https://sam.gov/opp/{opp_id}/view",
                        },
                        docs,
                        folder_name,
                    )
                    should_email = False
                    email_reason = 'unchanged-go-skip'
                    is_new_or_upgraded_go = existing_recommendation != 'GO'
                    is_material_go_update = (existing_recommendation == 'GO' and existing_email_hash != content_hash)

                    if is_new_or_upgraded_go:
                        should_email = True
                        email_reason = 'new-or-upgraded-go'
                    elif is_material_go_update:
                        should_email = True
                        email_reason = 'material-go-update'

                    emailed = False
                    if should_email:
                        emailed = send_go_package(
                            {
                                'title': title,
                                'url': f"https://sam.gov/opp/{opp_id}/view",
                            },
                            target_dir,
                            proposal_docx_path,
                            docs.get('capability_summary', ai_reason),
                        )
                        if emailed:
                            RUN_STATS['go_emails_sent'] += 1
                            cur.execute(
                                '''
                                UPDATE opportunities
                                SET last_email_sent_at = CURRENT_TIMESTAMP,
                                    last_email_hash = %s,
                                    last_email_type = %s
                                WHERE notice_id = %s
                                ''',
                                (content_hash, email_reason, notice_id)
                            )
                        else:
                            RUN_STATS['go_emails_skipped'] += 1
                    else:
                        RUN_STATS['go_emails_skipped'] += 1

                    cur.execute(
                        '''
                        INSERT INTO opportunity_run_history (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ''',
                        (RUN_ID, notice_id, recommendation, content_hash, emailed, email_reason)
                    )
            
            if recommendation != "GO":
                cur.execute(
                    '''
                    INSERT INTO opportunity_run_history (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
                    VALUES (%s, %s, %s, %s, FALSE, %s)
                    ''',
                    (RUN_ID, notice_id, recommendation, content_hash, 'no-go-or-watch')
                )

            proposal_status = 'not_started'
            if recommendation in {'GO', 'WATCH'}:
                proposal_status = 'draft_generated'
                if submission_package and submission_package.get('validation', {}).get('ok'):
                    proposal_status = 'package_ready'

            submission_status = 'ready_for_review' if classification.get('go_type') in {'GO_BID', 'GO_CAPTURE'} else 'not_submitted'
            workflow_status = 'READY_TO_SUBMIT' if classification.get('go_type') == 'GO_BID' and recommendation == 'GO' else 'UNDER_REVIEW'
            if submission_package and submission_package.get('validation', {}).get('warnings'):
                workflow_status = 'UNDER_REVIEW'
            if classification.get('go_type') == 'GO_INTEL':
                workflow_status = 'ARCHIVED'
                submission_status = 'intel_only'
            elif classification.get('go_type') == 'NO_GO':
                workflow_status = 'ARCHIVED'
                submission_status = 'not_submitted'

            if not can_transition(existing_workflow_status, workflow_status):
                workflow_status = existing_workflow_status or workflow_status

            cur.execute(
                '''
                UPDATE opportunities
                SET last_processed_at = CURRENT_TIMESTAMP,
                    last_content_hash = %s,
                    last_recommendation = %s,
                    last_run_id = %s,
                    go_type = %s,
                    tier = %s,
                    effort_level = %s,
                    workflow_status = %s,
                    proposal_status = %s,
                    submission_status = %s
                WHERE notice_id = %s
                ''',
                (
                    content_hash,
                    recommendation,
                    RUN_ID,
                    classification.get('go_type', 'WATCH'),
                    classification.get('tier', 'OPPORTUNITY'),
                    classification.get('effort_level', 'low'),
                    workflow_status,
                    proposal_status,
                    submission_status,
                    notice_id,
                )
            )
            if (existing_workflow_status or 'DISCOVERED') != workflow_status:
                cur.execute(
                    '''
                    INSERT INTO workflow_transitions (notice_id, from_status, to_status, reason, actor)
                    VALUES (%s, %s, %s, %s, %s)
                    ''',
                    (notice_id, existing_workflow_status or 'DISCOVERED', workflow_status, 'pipeline-auto-update', 'system')
                )
            conn.commit()

            if recommendation == "GO":
                RUN_STATS['go_candidates'] += 1
                if is_new_or_upgraded_go:
                    RUN_STATS['new_goes'] += 1
                elif is_material_go_update:
                    RUN_STATS['updated_goes'] += 1
                else:
                    RUN_STATS['unchanged_goes'] += 1
                result = (title, score.get("reason"), f"https://sam.gov/opp/{opp_id}/view")
            elif recommendation == "WATCH":
                RUN_STATS['watches'] += 1
            else:
                RUN_STATS['no_gos'] += 1


        cur.close()
        conn.close()
        return result
    except Exception as e:
        print(f"Error processing {title}: {e}")
        return None

def fetch_query_matrix_results():
    naics_query = ','.join(TARGET_NAICS)
    raw_results = []
    unique_results = {}
    query_stats = []

    for bundle in QUERY_BUNDLES:
        bundle_name = ' | '.join(bundle)
        for variant_label, set_aside_value in SET_ASIDE_VARIANTS:
            keyword_query = ' OR '.join(f'"{kw}"' if ' ' in kw else kw for kw in bundle)
            url = (
                f"https://sam.gov/api/prod/sgs/v1/search/?index=opp&page=0&sort=-modifiedDate"
                f"&size={RESULTS_PER_QUERY}&mode=search&is_active=true&naics={quote_plus(naics_query)}"
                f"&q={quote_plus(keyword_query)}"
            )
            if set_aside_value:
                url += f"&set_aside={quote_plus(set_aside_value)}"

            print(f"Querying bundle [{bundle_name}] variant [{variant_label}] ...")
            try:
                res = requests.get(url, headers=HEADERS, verify=False, timeout=60)
            except Exception as e:
                print(f"Query failed for bundle [{bundle_name}] variant [{variant_label}]: {e}")
                query_stats.append((bundle_name, variant_label, 0, 0))
                continue

            if res.status_code != 200:
                print(f"SAM API returned {res.status_code} for bundle [{bundle_name}] variant [{variant_label}]")
                query_stats.append((bundle_name, variant_label, 0, 0))
                continue

            batch = res.json().get('_embedded', {}).get('results', [])
            raw_results.extend(batch)
            new_unique = 0
            for record in batch:
                opp_id = record.get('_id') or record.get('solicitationNumber')
                if not opp_id:
                    continue
                existing = unique_results.get(opp_id)
                if not existing:
                    record['_query_bundle'] = [bundle_name]
                    record['_query_set_aside_variant'] = [variant_label]
                    unique_results[opp_id] = record
                    new_unique += 1
                else:
                    existing.setdefault('_query_bundle', [])
                    existing.setdefault('_query_set_aside_variant', [])
                    if bundle_name not in existing['_query_bundle']:
                        existing['_query_bundle'].append(bundle_name)
                    if variant_label not in existing['_query_set_aside_variant']:
                        existing['_query_set_aside_variant'].append(variant_label)
            query_stats.append((bundle_name, variant_label, len(batch), new_unique))

    return raw_results, list(unique_results.values()), query_stats


def process_daily():
    print("--- Starting Daily SAM.gov Capture & AI Scoring (Optimized & Saving PDFs) ---")
    print(f"Rule engine active. NAICS prefilter: {', '.join(TARGET_NAICS)}")

    raw_results, results, query_stats = fetch_query_matrix_results()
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

    summary_lines = [
        f"SAM.gov Daily BD Digest",
        f"Run ID: {RUN_ID}",
        "",
        "Executive Summary:",
        f"- GO candidates this run: {RUN_STATS['go_candidates']}",
        f"- New or upgraded GO: {RUN_STATS['new_goes']}",
        f"- Materially updated GO: {RUN_STATS['updated_goes']}",
        f"- Unchanged GO skipped: {RUN_STATS['unchanged_goes']}",
        f"- Rule-WATCH: {len(rule_watches)}",
        f"- NO-GO: {RUN_STATS['no_gos']}",
        f"- GO emails sent: {RUN_STATS['go_emails_sent']}",
        "",
        "Recommended action:",
    ]
    if RUN_STATS['new_goes'] > 0 or RUN_STATS['updated_goes'] > 0:
        summary_lines.append("- Review newly actionable GO items first; at least one item warranted outbound notification.")
    elif RUN_STATS['go_candidates'] > 0:
        summary_lines.append("- No newly actionable GO items were found; current GO candidates appear unchanged and were intentionally not re-emailed.")
    else:
        summary_lines.append("- No GO candidates surfaced in this run; review WATCH only if bandwidth allows.")
    summary_lines.append("")

    try:
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute('''
            SELECT
                o.title,
                o.url,
                COALESCE(s.reason, ''),
                COALESCE(s.rule_score, 0),
                COALESCE(s.win_probability, ''),
                COALESCE(o.deadline::text, '')
            FROM opportunities o
            LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
            WHERE s.recommendation = 'GO'
            ORDER BY COALESCE(s.rule_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC
            LIMIT 10
        ''')
        top_go_rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Failed to load GO opportunities for summary email: {e}")
        top_go_rows = []

    if top_go_rows:
        summary_lines.append("Top GO candidates this run (sorted by score):")
        for title, url, reason, rule_score, win_probability, deadline in top_go_rows:
            summary_lines.append(f"- {title}")
            summary_lines.append(f"  Score: {rule_score}")
            summary_lines.append(f"  Win Probability: {win_probability or 'N/A'}")
            summary_lines.append(f"  Deadline: {deadline or 'N/A'}")
            summary_lines.append(f"  URL: {url}")
            summary_lines.append(f"  Why it matters: {reason or 'No explanation available.'}")
            summary_lines.append("")
    else:
        summary_lines.append("Top GO candidates this run (sorted by score):")
        summary_lines.append("- None")
        summary_lines.append("")

    summary_lines.append("GO pipeline actions:")
    summary_lines.append(f"- New/upgraded GO emailed: {RUN_STATS['new_goes']}")
    summary_lines.append(f"- Materially updated GO emailed: {RUN_STATS['updated_goes']}")
    summary_lines.append(f"- Unchanged GO skipped: {RUN_STATS['unchanged_goes']}")
    summary_lines.append(f"- Total GO emails sent: {RUN_STATS['go_emails_sent']}")
    summary_lines.append("")

    try:
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute('''
            SELECT
                o.title,
                o.url,
                COALESCE(s.reason, ''),
                COALESCE(s.rule_score, 0),
                COALESCE(s.win_probability, ''),
                COALESCE(o.deadline::text, '')
            FROM opportunities o
            LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
            WHERE s.recommendation = 'WATCH'
            ORDER BY COALESCE(s.rule_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC
            LIMIT 10
        ''')
        top_watch_rows = cur.fetchall()
        cur.execute('''
            SELECT
                o.title,
                o.url,
                COALESCE(o.deadline::text, ''),
                o.notice_id
            FROM opportunities o
            WHERE o.status = 'Rule-Watch'
            ORDER BY o.deadline ASC NULLS LAST, o.id DESC
            LIMIT 10
        ''')
        top_rule_watch_rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Failed to load WATCH opportunities for summary email: {e}")
        top_watch_rows = []
        top_rule_watch_rows = []

    if top_watch_rows:
        summary_lines.append("Top AI WATCH items to monitor (sorted by score):")
        for title, url, reason, rule_score, win_probability, deadline in top_watch_rows:
            summary_lines.append(f"- {title}")
            summary_lines.append(f"  Score: {rule_score}")
            summary_lines.append(f"  Win Probability: {win_probability or 'N/A'}")
            summary_lines.append(f"  Deadline: {deadline or 'N/A'}")
            summary_lines.append(f"  URL: {url}")
            summary_lines.append(f"  Watch reason: {reason or 'No explanation available.'}")
            summary_lines.append("")
    else:
        summary_lines.append("Top AI WATCH items to monitor (sorted by score):")
        summary_lines.append("- None")
        summary_lines.append("")

    if top_rule_watch_rows:
        summary_lines.append("Top Rule-WATCH items to monitor:")
        for title, url, deadline, notice_id in top_rule_watch_rows:
            summary_lines.append(f"- {title}")
            summary_lines.append("  Score: rule-only watch (no AI score)")
            summary_lines.append(f"  Deadline: {deadline or 'N/A'}")
            summary_lines.append(f"  URL: {url}")
            summary_lines.append(f"  Notice ID: {notice_id}")
            summary_lines.append("")
    else:
        summary_lines.append("Top Rule-WATCH items to monitor:")
        summary_lines.append("- None")
        summary_lines.append("")

    summary_lines.append("Fetch diagnostics:")
    for bundle_name, variant_label, raw_count, unique_count in query_stats:
        summary_lines.append(f"- {variant_label} | {bundle_name}")
        summary_lines.append(f"  Raw hits: {raw_count}; New unique: {unique_count}")
    summary_lines.append("")

    try:
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute('''
            SELECT o.title, o.url, COALESCE(s.reason, ''), COALESCE(s.rule_score, 0), COALESCE(o.deadline::text, '')
            FROM opportunities o
            LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
            WHERE s.recommendation = 'NO-GO'
            ORDER BY COALESCE(s.rule_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC
            LIMIT 25
        ''')
        no_go_rows = cur.fetchall()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Failed to load NO-GO opportunities for summary email: {e}")
        no_go_rows = []

    summary_lines.append("Notable NO-GO items:")
    if no_go_rows:
        for title, url, reason, rule_score, deadline in no_go_rows[:10]:
            summary_lines.append(f"- {title}")
            summary_lines.append(f"  Score: {rule_score}")
            summary_lines.append(f"  Deadline: {deadline or 'N/A'}")
            summary_lines.append(f"  URL: {url}")
            summary_lines.append(f"  Why rejected: {reason or 'No explanation available.'}")
            summary_lines.append("")
    else:
        summary_lines.append("- None")
        summary_lines.append("")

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
        f"SAM.gov Daily BD Digest — New GO: {RUN_STATS['new_goes']} | Updated GO: {RUN_STATS['updated_goes']} | Emails Sent: {RUN_STATS['go_emails_sent']}",
        "\n".join(summary_lines),
        summary_attachments,
    )
    finalize_run_record(len(raw_results), len(results))

if __name__ == "__main__":
    process_daily()
