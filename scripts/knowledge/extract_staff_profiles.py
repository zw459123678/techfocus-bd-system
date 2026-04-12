import json
import os
import re
from pathlib import Path

import fitz
import google.generativeai as genai
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(REPO_ROOT / '.env')
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))

RAW_DIR = REPO_ROOT / 'knowledge_base' / 'resume_raw'
OUT_DIR = REPO_ROOT / 'knowledge_base' / 'staff_profiles'
OUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL = genai.GenerativeModel('gemini-2.5-pro')


def extract_pdf_text(path: Path, max_pages: int = 4) -> str:
    doc = fitz.open(path)
    try:
        return '\n'.join(doc.load_page(i).get_text() for i in range(min(max_pages, doc.page_count)))
    finally:
        doc.close()


def safe_slug(name: str) -> str:
    name = re.sub(r'[^a-zA-Z0-9]+', '_', name).strip('_').lower()
    return name or 'profile'


def parse_response(text: str):
    text = text.strip()
    if text.startswith('```json'):
        text = text[7:-3].strip()
    elif text.startswith('```'):
        text = text[3:-3].strip()
    return json.loads(text)


def build_profile(text: str, filename: str):
    prompt = f"""Extract a structured employee capability profile from this resume text.
Keep only business-relevant capability information. Do not include home address, personal email, or phone in the output.

Return EXACTLY valid JSON with this schema:
{{
  "name": "",
  "current_title": "",
  "summary": "2-4 sentence capability summary",
  "skills": [""],
  "certifications": [""],
  "domains": [""],
  "tools": [""],
  "clearance": "",
  "years_experience": "",
  "education": [""],
  "past_agencies_or_clients": [""],
  "fit_tags": ["AI", "Cyber", "Cloud", "Data", "PM", "Systems Engineering"],
  "notable_points": [""],
  "source_file": "{filename}"
}}

Resume text:
{text[:18000]}
"""
    response = MODEL.generate_content(prompt)
    return parse_response(response.text)


def main():
    files = sorted([p for p in RAW_DIR.iterdir() if p.is_file() and p.suffix.lower() == '.pdf'])
    if not files:
        print(f'No PDF resumes found in {RAW_DIR}')
        return

    for path in files:
        print(f'Processing {path.name}...')
        text = extract_pdf_text(path)
        if not text.strip():
            print(f'  Skipped: no extractable text')
            continue
        profile = build_profile(text, path.name)
        out_name = safe_slug(profile.get('name') or path.stem) + '.json'
        out_path = OUT_DIR / out_name
        out_path.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(f'  Wrote {out_path.name}')


if __name__ == '__main__':
    main()
