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

from rule_engine import CORE_NAICS, evaluate_record

# Config & Auth
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/hal+json'
}
TARGET_NAICS = CORE_NAICS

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


def score_opportunity(title, description, pdf_text):
    prompt = f"""You are a senior Business Development Manager for an IT Gov Con firm.
Specialties: Custom Software Development, AI, Data Analytics, Cyber, Cloud, Systems Engineering.

Analyze this Gov Opportunity (Title, Summary, SOW). Give a GO or NO-GO recommendation based on whether it matches our IT/Dev/Data capabilities.

TITLE: {title}
SUMMARY: {description}
SOW / REQUIREMENTS (from attached PDF): {pdf_text[:15000]}

Provide EXACTLY this JSON format (no extra text):
{{
  "recommendation": "GO" or "NO-GO",
  "win_probability": "High" or "Medium" or "Low",
  "reason": "Short 2 sentence explanation",
  "risks": ["Risk 1"],
  "missing_capabilities": ["Missing 1"]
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
        
        # Open individual connection per thread
        conn = get_db_conn()
        cur = conn.cursor()
        
        # Check if already processed
        cur.execute("SELECT id FROM opportunity_scores WHERE notice_id = %s", (notice_id,))
        if cur.fetchone():
            cur.close()
            conn.close()
            return None
            
        print(f"Processing new: {title}")
        
        # Insert into main table
        cur.execute('''
            INSERT INTO opportunities 
            (notice_id, title, agency, subagency, office, naics_code, set_aside, description, url, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (notice_id) DO NOTHING
        ''', (
            notice_id,
            title,
            agency,
            r.get('subTier'),
            office,
            rule_eval.get('naics_code', ''),
            rule_eval.get('set_aside', ''),
            desc,
            f"https://sam.gov/opp/{opp_id}/view",
            'Rule-Passed' if rule_eval.get('passes') else 'Rule-Rejected'
        ))
        conn.commit()
        
        if not rule_eval.get('passes'):
            print(f"Rule-rejected: {title} :: {'; '.join(rule_eval.get('reasons', []))}")
            cur.close()
            conn.close()
            return None

        # Step 2: Fetch Attachments
        res_url = f"https://sam.gov/api/prod/opps/v3/opportunities/{opp_id}/resources"
        attach_res = requests.get(res_url, headers=HEADERS)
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
                        
                        pdf_req = requests.get(down_url, headers={'User-Agent': HEADERS['User-Agent'], 'Accept': '*/*'})
                        if pdf_req.status_code == 200:
                            # Create a specific directory for this opportunity if we decide to keep the files later
                            path = os.path.join("downloads", f"{opp_id}_{name}")
                            with open(path, 'wb') as f: f.write(pdf_req.content)
                            pdf_text += extract_pdf_text(path) + "\n\n"
                            downloaded_files.append(path)
        
        # Step 3: Score with AI
        score = score_opportunity(title, desc, pdf_text)
        
        result = None
        if score:
            recommendation = score.get('recommendation', 'NO-GO')
            rule_reason = '; '.join(rule_eval.get('reasons', []))
            ai_reason = score.get('reason', '')
            combined_reason = f"Rules: {rule_reason}\nAI: {ai_reason}" if rule_reason else ai_reason
            cur.execute('''
                INSERT INTO opportunity_scores 
                (notice_id, recommendation, win_probability, reason, risks, missing_capabilities)
                VALUES (%s, %s, %s, %s, %s, %s)
            ''', (
                notice_id, recommendation, score.get('win_probability', ''),
                combined_reason, json.dumps(score.get('risks', [])), 
                json.dumps(score.get('missing_capabilities', []))
            ))
            conn.commit()
            print(f"Finished: {title} -> {recommendation}")
            
            safe_title = "".join([c for c in title if c.isalpha() or c.isdigit() or c==" "]).rstrip()[:50]
            folder_name = f"{opp_id}_{safe_title}"
            if recommendation == "GO":
                target_dir = os.path.join("downloads", "GO_Opportunities", folder_name)
            else:
                target_dir = os.path.join("downloads", "NOGO_Opportunities", folder_name)
            os.makedirs(target_dir, exist_ok=True)
            with open(os.path.join(target_dir, "opportunity_description.txt"), "w", encoding="utf-8") as f:
                f.write(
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
            
            if recommendation == "GO":
                result = (title, score.get("reason"), f"https://sam.gov/opp/{opp_id}/view")


        cur.close()
        conn.close()
        return result
    except Exception as e:
        print(f"Error processing {title}: {e}")
        return None

def process_daily():
    print("--- Starting Daily SAM.gov Capture & AI Scoring (Optimized & Saving PDFs) ---")
    print(f"Rule engine active. NAICS prefilter: {', '.join(TARGET_NAICS)}")
    
    naics_query = ','.join(TARGET_NAICS)
    url = f"https://sam.gov/api/prod/sgs/v1/search/?index=opp&page=0&sort=-modifiedDate&size=10&mode=search&is_active=true&naics={naics_query}"
    res = requests.get(url, headers=HEADERS)
    if res.status_code != 200:
        print("Failed to fetch SAM API")
        return
        
    results = res.json().get('_embedded', {}).get('results', [])
    print(f"Fetched {len(results)} IT/Engineering opportunities.")
    
    os.makedirs("downloads", exist_ok=True)
    os.makedirs(os.path.join("downloads", "GO_Opportunities"), exist_ok=True)
    os.makedirs(os.path.join("downloads", "NOGO_Opportunities"), exist_ok=True)
    
    new_goes = []
    
    # Run in parallel using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(process_single_opportunity, r) for r in results]
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if res:
                new_goes.append(res)
    
    print("\n--- Summary Report ---")
    if new_goes:
        print(f"Found {len(new_goes)} new GO opportunities!")
        for title, reason, url in new_goes:
            print(f"\n- {title}\n  URL: {url}\n  Reason: {reason}")
    else:
        print("No new GO opportunities found today.")

    # Generate reports
    import subprocess
    print("\nGenerating final report files...")
    subprocess.run(["python3", "techfocus-bd-system/generate_report.py"])

if __name__ == "__main__":
    process_daily()
