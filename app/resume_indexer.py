import json
import os
import re
from collections import Counter
from typing import Dict, List

import fitz

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
RAW_RESUME_DIR = os.path.join(REPO_ROOT, 'knowledges', 'resume_raw')
PROFILE_DIR = os.path.join(REPO_ROOT, 'knowledges', 'staff_profiles')
INDEX_PATH = os.path.join(REPO_ROOT, 'knowledges', 'staff_capability_index.json')

SKILL_PATTERNS = {
    'ai_ml': ['ai', 'machine learning', 'llm', 'genai', 'artificial intelligence'],
    'data': ['data analytics', 'analytics', 'data engineering', 'etl', 'sql', 'snowflake', 'ssis', 'ssrs', 'tableau', 'power bi'],
    'cloud': ['aws', 'azure', 'gcp', 'cloud', 'kubernetes', 'docker', 'devops'],
    'cyber': ['cybersecurity', 'zero trust', 'nist', 'soc2', 'cissp', 'ceh', 'cisa', 'crisc', 'security+'],
    'systems': ['systems engineering', 'integration', 'application development', 'software development'],
    'pm': ['project manager', 'program manager', 'pmp', 'scrum', 'agile', 'itil'],
}
CERT_PATTERNS = [
    'PMP', 'ACP', 'CPHIMS', 'ITIL', 'CISSP', 'CISA', 'CRISC', 'CEH', 'Security+', 'Network+', 'MCSE'
]
AGENCY_PATTERNS = [
    'DoD', 'DHS', 'USAF', 'Navy', 'Army', 'VA', 'HHS', 'NASA', 'Treasury', 'CISA'
]
CLEARANCE_PATTERNS = ['secret', 'top secret', 'ts/sci', 'public trust']


def extract_pdf_text(path: str, max_pages: int = 4) -> str:
    doc = fitz.open(path)
    text = '\n'.join(doc.load_page(i).get_text() for i in range(min(doc.page_count, max_pages)))
    doc.close()
    return text


def first_match(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.IGNORECASE)
    return m.group(1).strip() if m else ''


def detect_name(lines: List[str], fallback: str) -> str:
    for line in lines[:5]:
        line = line.strip()
        if not line:
            continue
        if line.lower() in {'internal', 'resume', 'curriculum vitae'}:
            continue
        if any(tok in line.lower() for tok in ['phone', 'email', '@']):
            continue
        cleaned = re.sub(r'\s+', ' ', line).strip(' -|')
        if len(cleaned.split()) >= 2 and len(cleaned) < 80:
            return cleaned
    return fallback


def detect_headline(lines: List[str]) -> str:
    for line in lines[1:12]:
        cleaned = re.sub(r'\s+', ' ', line).strip()
        if not cleaned:
            continue
        if '@' in cleaned or re.search(r'\d', cleaned):
            continue
        if len(cleaned) <= 100:
            return cleaned
    return ''


def detect_skills(text: str) -> Dict[str, List[str]]:
    lower = text.lower()
    found = {}
    for category, patterns in SKILL_PATTERNS.items():
        hits = [p for p in patterns if p in lower]
        if hits:
            found[category] = hits
    return found


def detect_certs(text: str) -> List[str]:
    found = []
    for cert in CERT_PATTERNS:
        if cert.lower() in text.lower():
            found.append(cert)
    return found


def detect_agencies(text: str) -> List[str]:
    found = []
    for agency in AGENCY_PATTERNS:
        if agency.lower() in text.lower():
            found.append(agency)
    return found


def detect_clearance(text: str) -> List[str]:
    lower = text.lower()
    return [p for p in CLEARANCE_PATTERNS if p in lower]


def detect_years(text: str) -> int:
    matches = re.findall(r'(\d{1,2})\+?\s+years', text, re.IGNORECASE)
    nums = [int(m) for m in matches]
    return max(nums) if nums else 0


def build_profile(path: str) -> Dict:
    text = extract_pdf_text(path)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    name = detect_name(lines, os.path.splitext(os.path.basename(path))[0])
    headline = detect_headline(lines)
    email = first_match(r'([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})', text)
    phone = first_match(r'(\+?\d[\d\-(). ]{7,}\d)', text)
    skill_map = detect_skills(text)
    certifications = detect_certs(text)
    agencies = detect_agencies(text)
    clearances = detect_clearance(text)
    years = detect_years(text)

    return {
        'source_file': os.path.basename(path),
        'name': name,
        'headline': headline,
        'email': email,
        'phone': phone,
        'years_experience': years,
        'skill_categories': skill_map,
        'top_skills': sorted({item for hits in skill_map.values() for item in hits}),
        'certifications': certifications,
        'agencies': agencies,
        'clearance_indicators': clearances,
        'summary_excerpt': text[:3000].strip(),
    }


def run_indexing() -> Dict:
    os.makedirs(PROFILE_DIR, exist_ok=True)
    profiles = []
    category_counter = Counter()
    cert_counter = Counter()
    agency_counter = Counter()

    for filename in sorted(os.listdir(RAW_RESUME_DIR)):
        if not filename.lower().endswith('.pdf'):
            continue
        path = os.path.join(RAW_RESUME_DIR, filename)
        try:
            profile = build_profile(path)
        except Exception as exc:
            print(f'Failed to parse {filename}: {exc}')
            continue
        profiles.append(profile)
        for category in profile['skill_categories']:
            category_counter[category] += 1
        for cert in profile['certifications']:
            cert_counter[cert] += 1
        for agency in profile['agencies']:
            agency_counter[agency] += 1

        out_path = os.path.join(PROFILE_DIR, os.path.splitext(filename)[0] + '.json')
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(profile, f, indent=2, ensure_ascii=False)

    capability_index = {
        'staff_count': len(profiles),
        'skill_category_counts': dict(category_counter),
        'certification_counts': dict(cert_counter),
        'agency_counts': dict(agency_counter),
        'profiles': profiles,
    }

    with open(INDEX_PATH, 'w', encoding='utf-8') as f:
        json.dump(capability_index, f, indent=2, ensure_ascii=False)

    return capability_index


if __name__ == '__main__':
    result = run_indexing()
    print(f"Indexed {result['staff_count']} staff profiles")
