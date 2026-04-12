import json
import os
from collections import Counter
from typing import Dict

from app.knowledge.resume_profile_parser import (
    build_profile,
    classify_primary_role,
    clean_person_name,
    detect_agencies,
    detect_certs,
    detect_clearance,
    detect_headline,
    detect_name,
    detect_skills,
    detect_years,
    extract_pdf_text,
    filename_to_name,
    first_match,
)
from app.knowledge.resume_workbook import build_financial_summary, parse_xlsx_summary, parse_xlsx_text_cells

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
RAW_RESUME_DIR = os.path.join(REPO_ROOT, 'knowledge_base', 'resume_raw')
PROFILE_DIR = os.path.join(REPO_ROOT, 'knowledge_base', 'staff_profiles')
INDEX_PATH = os.path.join(REPO_ROOT, 'knowledge_base', 'staff_capability_index.json')
FINANCIAL_SUMMARY_PATH = os.path.join(REPO_ROOT, 'knowledge_base', 'paragon_financial_summary.json')

def _increment_counters(profile: Dict, category_counter: Counter, cert_counter: Counter, agency_counter: Counter) -> None:
    for category in profile['skill_categories']:
        category_counter[category] += 1
    for cert in profile['certifications']:
        cert_counter[cert] += 1
    for agency in profile['agencies']:
        agency_counter[agency] += 1


def _write_profile(path: str, profile: Dict) -> None:
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump(profile, handle, indent=2, ensure_ascii=False)


def run_indexing() -> Dict:
    os.makedirs(PROFILE_DIR, exist_ok=True)
    profiles = []
    category_counter = Counter()
    cert_counter = Counter()
    agency_counter = Counter()
    financial_summaries = []

    for filename in sorted(os.listdir(RAW_RESUME_DIR)):
        path = os.path.join(RAW_RESUME_DIR, filename)
        lower = filename.lower()
        if lower.endswith('.pdf'):
            try:
                profile = build_profile(path)
            except Exception as exc:
                print(f'Failed to parse {filename}: {exc}')
                continue
            profiles.append(profile)
            _increment_counters(profile, category_counter, cert_counter, agency_counter)

            out_path = os.path.join(PROFILE_DIR, os.path.splitext(filename)[0] + '.json')
            _write_profile(out_path, profile)
        elif lower.endswith('.xlsx'):
            try:
                fin = parse_xlsx_summary(path)
            except Exception as exc:
                print(f'Failed to parse workbook {filename}: {exc}')
                continue
            financial_summaries.append(fin)

    capability_index = {
        'staff_count': len(profiles),
        'skill_category_counts': dict(category_counter),
        'certification_counts': dict(cert_counter),
        'agency_counts': dict(agency_counter),
        'profiles': profiles,
        'financial_summaries': financial_summaries,
    }

    with open(INDEX_PATH, 'w', encoding='utf-8') as f:
        json.dump(capability_index, f, indent=2, ensure_ascii=False)

    if financial_summaries:
        with open(FINANCIAL_SUMMARY_PATH, 'w', encoding='utf-8') as f:
            json.dump(financial_summaries, f, indent=2, ensure_ascii=False)

    return capability_index


if __name__ == '__main__':
    result = run_indexing()
    print(f"Indexed {result['staff_count']} staff profiles")
