import os
import re
from typing import Dict, List

import fitz


SKILL_PATTERNS = {
    'ai_ml': [r'\bmachine learning\b', r'\bllm\b', r'\bgenai\b', r'\bartificial intelligence\b', r'\bdeep learning\b'],
    'data': [r'\bdata analytics\b', r'\banalytics\b', r'\bdata engineering\b', r'\betl\b', r'\bsql\b', r'\bsnowflake\b', r'\bssis\b', r'\bssrs\b', r'\btableau\b', r'\bpower bi\b'],
    'cloud': [r'\baws\b', r'\bazure\b', r'\bgcp\b', r'\bcloud\b', r'\bkubernetes\b', r'\bdocker\b', r'\bdevops\b'],
    'cyber': [r'\bcybersecurity\b', r'\bzero trust\b', r'\bnist\b', r'\bsoc2\b', r'\bcissp\b', r'\bceh\b', r'\bcisa\b', r'\bcrisc\b', r'\bsecurity\+\b'],
    'systems': [r'\bsystems engineering\b', r'\bintegration\b', r'\bapplication development\b', r'\bsoftware development\b'],
    'pm': [r'\bproject manager\b', r'\bprogram manager\b', r'\bpmp\b', r'\bscrum\b', r'\bagile\b', r'\bitil\b'],
}
CERT_PATTERNS = [
    'PMP', 'ACP', 'CPHIMS', 'ITIL', 'CISSP', 'CISA', 'CRISC', 'CEH', 'Security+', 'Network+', 'MCSE'
]
AGENCY_PATTERNS = [
    r'\bDoD\b', r'\bDHS\b', r'\bUSAF\b', r'\bNavy\b', r'\bArmy\b', r'\bHHS\b', r'\bNASA\b', r'\bTreasury\b', r'\bCISA\b',
    r'\bDepartment of Veterans Affairs\b', r'\bVeterans Affairs\b'
]
CLEARANCE_PATTERNS = ['top secret', 'ts/sci', 'public trust', 'secret clearance', 'active secret']
SECTION_HEADERS = {
    'internal', 'resume', 'curriculum vitae', 'education', 'professional experience', 'skills', 'activities and awards',
    'summary', 'objective', 'work experience', 'performance profile', 'core competencies'
}
ROLE_HINTS = ['engineer', 'developer', 'architect', 'manager', 'analyst', 'officer', 'consultant', 'specialist', 'scientist']


def filename_to_name(filename: str) -> str:
    stem = os.path.splitext(os.path.basename(filename))[0]
    stem = re.sub(r'^[0-9]+', '', stem)
    stem = re.sub(r'(?i)resume|cv|res', '', stem)
    stem = stem.replace('+', ' ').replace('_', ' ')
    stem = re.sub(r'\s+', ' ', stem).strip(' -')
    return stem.title() if stem else os.path.splitext(os.path.basename(filename))[0]


def extract_pdf_text(path: str, max_pages: int = 4) -> str:
    doc = fitz.open(path)
    text = '\n'.join(doc.load_page(i).get_text() for i in range(min(doc.page_count, max_pages)))
    doc.close()
    return text


def first_match(pattern: str, text: str) -> str:
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).strip() if match else ''


def clean_person_name(text: str) -> str:
    text = re.sub(r'\s+', ' ', text).strip(' -|,')
    text = re.sub(r'\bInternal\b', '', text, flags=re.IGNORECASE).strip(' -|,')
    return text


def detect_name(lines: List[str], fallback: str) -> str:
    fallback_name = filename_to_name(fallback)
    for line in lines[:8]:
        line = line.strip()
        if not line:
            continue
        lower = line.lower().strip(':')
        if lower in SECTION_HEADERS:
            continue
        if any(token in lower for token in ['phone', 'email']) or '@' in line:
            possible = re.split(r'\||\(|\d', line)[0].strip()
            possible = clean_person_name(possible)
            if len(possible.split()) >= 2:
                return possible
            continue
        cleaned = clean_person_name(line)
        if len(cleaned.split()) >= 2 and len(cleaned) < 80 and lower not in SECTION_HEADERS:
            if cleaned.lower() in SECTION_HEADERS:
                continue
            return cleaned
    return fallback_name


def detect_headline(lines: List[str]) -> str:
    for line in lines[1:20]:
        cleaned = re.sub(r'\s+', ' ', line).strip()
        lower = cleaned.lower().strip(':')
        if not cleaned or lower in SECTION_HEADERS:
            continue
        if '@' in cleaned or re.search(r'\d{3,}', cleaned):
            continue
        if any(hint in lower for hint in ROLE_HINTS) and len(cleaned) <= 120:
            return cleaned
    return ''


def detect_skills(text: str) -> Dict[str, List[str]]:
    found = {}
    for category, patterns in SKILL_PATTERNS.items():
        hits = []
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                hits.append(re.sub(r'\\b', '', pattern).replace('\\+', '+'))
        if hits:
            found[category] = hits
    return found


def detect_certs(text: str) -> List[str]:
    return [cert for cert in CERT_PATTERNS if cert.lower() in text.lower()]


def detect_agencies(text: str) -> List[str]:
    found = []
    for agency_pattern in AGENCY_PATTERNS:
        if re.search(agency_pattern, text, re.IGNORECASE):
            found.append(agency_pattern.replace('\\b', ''))
    return sorted(set(found))


def detect_clearance(text: str) -> List[str]:
    lower = text.lower()
    return [pattern for pattern in CLEARANCE_PATTERNS if pattern in lower]


def detect_years(text: str) -> int:
    matches = re.findall(r'(\d{1,2})\+?\s+years', text, re.IGNORECASE)
    years = [int(match) for match in matches]
    if years:
        return max(years)
    if '25-year career' in text.lower():
        return 25
    return 0


def classify_primary_role(headline: str, skill_map: Dict[str, List[str]]) -> str:
    lower = headline.lower()
    if 'security' in lower or 'cyber' in lower or 'officer' in lower:
        return 'cybersecurity'
    if 'project manager' in lower or 'program manager' in lower or 'manager' in lower:
        return 'project/program management'
    if 'data' in lower or 'etl' in lower or 'bi' in lower:
        return 'data'
    if 'architect' in lower:
        return 'architecture'
    if 'developer' in lower or 'engineer' in lower:
        return 'engineering'
    if 'cyber' in skill_map:
        return 'cybersecurity'
    if 'data' in skill_map:
        return 'data'
    if 'pm' in skill_map:
        return 'project/program management'
    return 'general technology'


def build_profile(path: str) -> Dict:
    text = extract_pdf_text(path)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = detect_name(lines, os.path.basename(path))
    headline = detect_headline(lines)
    email = first_match(r'([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})', text)
    phone = first_match(r'(\+?\d[\d\-(). ]{7,}\d)', text)
    skill_map = detect_skills(text)
    certifications = detect_certs(text)
    agencies = detect_agencies(text)
    clearances = detect_clearance(text)
    years = detect_years(text)
    primary_role = classify_primary_role(headline, skill_map)

    return {
        'source_file': os.path.basename(path),
        'name': name,
        'headline': headline,
        'primary_role': primary_role,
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
