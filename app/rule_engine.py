import json
import os
from typing import Any, Dict, List

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
RULES_CONFIG_PATH = os.path.join(REPO_ROOT, 'knowledges', 'rules_config.json')

DEFAULT_RULES = {
    'naics': {
        'core': ['541511', '541512', '541513', '541519', '541330', '541715', '518210'],
        'strict_required': False,
    },
    'set_asides': {
        'preferred': ['8(a)', 'wosb', 'edwosb', 'small business', 'total small business set-aside'],
    },
    'keywords': {
        'include': ['ai', 'machine learning', 'cyber', 'zero trust', 'cloud', 'data analytics', 'data engineering', 'hpc', 'scientific computing', 'systems engineering', 'mission support'],
        'exclude': ['construction', 'furniture', 'janitorial', 'medical supplies', 'commodity'],
    },
    'agencies': {
        'preferred': ['DoD', 'Army', 'Navy', 'Air Force', 'Space Force', 'SOCOM', 'TRANSCOM', 'DHS', 'CISA', 'VA'],
    },
    'scoring': {
        'naics_match': 3,
        'preferred_set_aside': 2,
        'preferred_agency': 1,
        'include_keyword_cap': 4,
        'exclude_penalty': 5,
        'minimum_pass_score': 2,
    },
}


def load_rules() -> Dict[str, Any]:
    if not os.path.exists(RULES_CONFIG_PATH):
        return DEFAULT_RULES
    with open(RULES_CONFIG_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    merged = json.loads(json.dumps(DEFAULT_RULES))
    for section, values in data.items():
        if isinstance(values, dict) and isinstance(merged.get(section), dict):
            merged[section].update(values)
        else:
            merged[section] = values
    return merged


RULES = load_rules()
CORE_NAICS = RULES['naics']['core']


def _norm(value: Any) -> str:
    if value is None:
        return ''
    if isinstance(value, list):
        return ' '.join(_norm(v) for v in value)
    return str(value).strip()


def _collect_text(record: Dict[str, Any]) -> str:
    parts: List[str] = []
    for key in [
        'title', 'department', 'subTier', 'office', 'description', 'setAside',
        'type', 'classificationCode', 'placeOfPerformance', 'placeOfPerformanceText'
    ]:
        parts.append(_norm(record.get(key)))
    descriptions = record.get('descriptions') or []
    for d in descriptions:
        if isinstance(d, dict):
            parts.append(_norm(d.get('content')))
    return ' '.join(p for p in parts if p).lower()


def _extract_naics(record: Dict[str, Any]) -> str:
    for key in ['naicsCode', 'naics', 'naics_cd']:
        text = _norm(record.get(key))
        if text:
            return text
    return ''


def _extract_set_aside(record: Dict[str, Any]) -> str:
    for key in ['typeOfSetAside', 'setAside', 'setAsideCode', 'typeOfSetAsideDescription']:
        text = _norm(record.get(key))
        if text:
            return text
    return ''


def _extract_agency(record: Dict[str, Any]) -> str:
    return _norm(record.get('department') or record.get('subTier') or record.get('office'))


def evaluate_record(record: Dict[str, Any]) -> Dict[str, Any]:
    rules = load_rules()
    text = _collect_text(record)
    naics = _extract_naics(record)
    set_aside = _extract_set_aside(record)
    agency = _extract_agency(record)

    include_keywords = rules['keywords']['include']
    exclude_keywords = rules['keywords']['exclude']
    preferred_set_asides = [s.lower() for s in rules['set_asides']['preferred']]
    preferred_agencies = [a.lower() for a in rules['agencies']['preferred']]
    scoring = rules['scoring']

    matched_keywords = [kw for kw in include_keywords if kw.lower() in text]
    excluded_keywords = [kw for kw in exclude_keywords if kw.lower() in text]
    preferred_set_aside = any(token in set_aside.lower() for token in preferred_set_asides) if set_aside else False
    naics_match = any(code in naics for code in rules['naics']['core']) if naics else False
    preferred_agency = any(token in agency.lower() for token in preferred_agencies) if agency else False

    rule_score = 0
    if naics_match:
        rule_score += scoring['naics_match']
    if preferred_set_aside:
        rule_score += scoring['preferred_set_aside']
    if preferred_agency:
        rule_score += scoring['preferred_agency']
    rule_score += min(len(matched_keywords), scoring['include_keyword_cap'])
    if excluded_keywords:
        rule_score -= scoring['exclude_penalty']

    strict_required = rules['naics'].get('strict_required', False)
    hard_reject = bool(excluded_keywords)
    if strict_required and not naics_match:
        hard_reject = True

    passes = (rule_score >= scoring['minimum_pass_score']) and not hard_reject and (naics_match or matched_keywords or preferred_set_aside)

    reasons: List[str] = []
    if naics_match:
        reasons.append(f'NAICS match: {naics}')
    if preferred_set_aside:
        reasons.append(f'Preferred set-aside: {set_aside}')
    if preferred_agency:
        reasons.append(f'Preferred agency: {agency}')
    if matched_keywords:
        reasons.append('Keyword match: ' + ', '.join(matched_keywords[:6]))
    if excluded_keywords:
        reasons.append('Excluded by keyword: ' + ', '.join(excluded_keywords[:6]))
    if strict_required and not naics_match:
        reasons.append('Rejected: missing required NAICS match')
    if not reasons:
        reasons.append('No strong rule match')

    return {
        'passes': passes,
        'rule_score': rule_score,
        'naics_code': naics,
        'set_aside': set_aside,
        'agency': agency,
        'matched_keywords': matched_keywords,
        'excluded_keywords': excluded_keywords,
        'preferred_agency': preferred_agency,
        'preferred_set_aside': preferred_set_aside,
        'reasons': reasons,
        'config_path': RULES_CONFIG_PATH,
    }
