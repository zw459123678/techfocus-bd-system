import json
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from typing import Dict, List

import fitz

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
RAW_RESUME_DIR = os.path.join(REPO_ROOT, 'knowledges', 'resume_raw')
PROFILE_DIR = os.path.join(REPO_ROOT, 'knowledges', 'staff_profiles')
INDEX_PATH = os.path.join(REPO_ROOT, 'knowledges', 'staff_capability_index.json')
FINANCIAL_SUMMARY_PATH = os.path.join(REPO_ROOT, 'knowledges', 'paragon_financial_summary.json')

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
    m = re.search(pattern, text, re.IGNORECASE)
    return m.group(1).strip() if m else ''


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
        if any(tok in lower for tok in ['phone', 'email']) or '@' in line:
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
    found = []
    for cert in CERT_PATTERNS:
        if cert.lower() in text.lower():
            found.append(cert)
    return found


def detect_agencies(text: str) -> List[str]:
    found = []
    for agency_pattern in AGENCY_PATTERNS:
        if re.search(agency_pattern, text, re.IGNORECASE):
            label = agency_pattern.replace('\\b', '')
            found.append(label)
    return sorted(set(found))


def detect_clearance(text: str) -> List[str]:
    lower = text.lower()
    return [p for p in CLEARANCE_PATTERNS if p in lower]


def detect_years(text: str) -> int:
    matches = re.findall(r'(\d{1,2})\+?\s+years', text, re.IGNORECASE)
    nums = [int(m) for m in matches]
    if nums:
        return max(nums)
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


def parse_xlsx_summary(path: str) -> Dict:
    ns = {
        'a': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
        'pr': 'http://schemas.openxmlformats.org/package/2006/relationships',
    }
    summary = {'source_file': os.path.basename(path), 'sheets': {}}
    with zipfile.ZipFile(path) as zf:
        shared_strings = []
        if 'xl/sharedStrings.xml' in zf.namelist():
            root = ET.fromstring(zf.read('xl/sharedStrings.xml'))
            for si in root.findall('a:si', ns):
                shared_strings.append(''.join(t.text or '' for t in si.iterfind('.//a:t', ns)))

        rels_root = ET.fromstring(zf.read('xl/_rels/workbook.xml.rels'))
        rel_map = {
            rel.attrib['Id']: rel.attrib['Target']
            for rel in rels_root.findall('pr:Relationship', ns)
        }

        workbook = ET.fromstring(zf.read('xl/workbook.xml'))
        for sheet in workbook.find('a:sheets', ns):
            name = sheet.attrib['name']
            rel_id = sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
            target = 'xl/' + rel_map[rel_id]
            sheet_root = ET.fromstring(zf.read(target))
            rows = []
            for row in sheet_root.findall('.//a:sheetData/a:row', ns):
                values = []
                for cell in row.findall('a:c', ns):
                    cell_type = cell.attrib.get('t')
                    v = cell.find('a:v', ns)
                    if v is None:
                        values.append('')
                        continue
                    val = v.text or ''
                    if cell_type == 's' and val.isdigit():
                        val = shared_strings[int(val)]
                    values.append(val)
                if any(values):
                    rows.append(values)
            summary['sheets'][name] = rows[:20]
    return summary


def build_profile(path: str) -> Dict:
    text = extract_pdf_text(path)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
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


def parse_xlsx_text_cells(path: str) -> Dict[str, List[List[str]]]:
    ns = {
        'a': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
        'pr': 'http://schemas.openxmlformats.org/package/2006/relationships',
    }
    with zipfile.ZipFile(path) as zf:
        shared_strings = []
        if 'xl/sharedStrings.xml' in zf.namelist():
            root = ET.fromstring(zf.read('xl/sharedStrings.xml'))
            for si in root.findall('a:si', ns):
                shared_strings.append(''.join(t.text or '' for t in si.iterfind('.//a:t', ns)))

        rel_root = ET.fromstring(zf.read('xl/_rels/workbook.xml.rels'))
        rel_map = {rel.attrib['Id']: rel.attrib['Target'] for rel in rel_root.findall('pr:Relationship', ns)}

        workbook = ET.fromstring(zf.read('xl/workbook.xml'))
        sheet_rows = {}
        for sheet in workbook.find('a:sheets', ns):
            name = sheet.attrib['name']
            rel_id = sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
            target = rel_map[rel_id]
            if not target.startswith('xl/'):
                target = f"xl/{target}"
            root = ET.fromstring(zf.read(target))
            rows = []
            for row in root.findall('.//a:sheetData/a:row', ns):
                vals = []
                for cell in row.findall('a:c', ns):
                    cell_type = cell.attrib.get('t')
                    value = cell.find('a:v', ns)
                    if value is None:
                        vals.append('')
                        continue
                    text = value.text or ''
                    if cell_type == 's':
                        text = shared_strings[int(text)]
                    vals.append(text)
                rows.append(vals)
            sheet_rows[name] = rows
        return sheet_rows


def build_financial_summary() -> Dict:
    workbook_path = os.path.join(RAW_RESUME_DIR, 'Paragon Financials_Expanded Summaries.xlsx')
    if not os.path.exists(workbook_path):
        return {}
    sheets = parse_xlsx_text_cells(workbook_path)
    summary = {'source_file': os.path.basename(workbook_path), 'sheets': {}}
    for sheet_name, rows in sheets.items():
        summary['sheets'][sheet_name] = rows[:12]
    contract_rows = sheets.get('Contract Financials', [])
    summary['contract_highlights'] = contract_rows[1:8] if len(contract_rows) > 1 else []
    if len(sheets.get('P&L Summary', [])) > 6:
        summary['revenue_summary'] = sheets['P&L Summary'][5:8]
    return summary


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
            for category in profile['skill_categories']:
                category_counter[category] += 1
            for cert in profile['certifications']:
                cert_counter[cert] += 1
            for agency in profile['agencies']:
                agency_counter[agency] += 1

            out_path = os.path.join(PROFILE_DIR, os.path.splitext(filename)[0] + '.json')
            with open(out_path, 'w', encoding='utf-8') as f:
                json.dump(profile, f, indent=2, ensure_ascii=False)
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
