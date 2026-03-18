import re
from typing import Any, Dict, List, Tuple

CORE_NAICS = ['541511', '541512', '541513', '541519', '541330', '541715', '518210']
PREFERRED_SET_ASIDES = [
    '8(a)',
    'wosb',
    'edwosb',
    'small business',
    'total small business set-aside',
]
INCLUDE_KEYWORDS = [
    'ai',
    'machine learning',
    'cyber',
    'zero trust',
    'cloud',
    'data analytics',
    'data engineering',
    'hpc',
    'scientific computing',
    'systems engineering',
    'mission support',
]
EXCLUDE_KEYWORDS = [
    'construction',
    'furniture',
    'janitorial',
    'medical supplies',
    'commodity',
]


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
    possible = [
        record.get('naicsCode'),
        record.get('naics'),
        record.get('naics_cd'),
    ]
    for value in possible:
        text = _norm(value)
        if text:
            return text
    return ''


def _extract_set_aside(record: Dict[str, Any]) -> str:
    for key in ['typeOfSetAside', 'setAside', 'setAsideCode', 'typeOfSetAsideDescription']:
        text = _norm(record.get(key))
        if text:
            return text
    return ''


def evaluate_record(record: Dict[str, Any]) -> Dict[str, Any]:
    text = _collect_text(record)
    naics = _extract_naics(record)
    set_aside = _extract_set_aside(record)

    matched_keywords = [kw for kw in INCLUDE_KEYWORDS if kw in text]
    excluded_keywords = [kw for kw in EXCLUDE_KEYWORDS if kw in text]
    set_aside_lower = set_aside.lower()
    preferred_set_aside = any(token in set_aside_lower for token in PREFERRED_SET_ASIDES)
    naics_match = any(code in naics for code in CORE_NAICS)

    hard_reject = bool(excluded_keywords)
    passes = (naics_match or matched_keywords or preferred_set_aside) and not hard_reject

    rule_score = 0
    if naics_match:
        rule_score += 2
    if preferred_set_aside:
        rule_score += 1
    rule_score += min(len(matched_keywords), 3)
    if excluded_keywords:
        rule_score -= 3

    reasons: List[str] = []
    if naics_match:
        reasons.append(f'NAICS match: {naics or "unknown"}')
    if preferred_set_aside:
        reasons.append(f'Preferred set-aside: {set_aside}')
    if matched_keywords:
        reasons.append('Keyword match: ' + ', '.join(matched_keywords[:5]))
    if excluded_keywords:
        reasons.append('Excluded by keyword: ' + ', '.join(excluded_keywords[:5]))
    if not reasons:
        reasons.append('No strong rule match')

    return {
        'passes': passes,
        'rule_score': rule_score,
        'naics_code': naics,
        'set_aside': set_aside,
        'matched_keywords': matched_keywords,
        'excluded_keywords': excluded_keywords,
        'reasons': reasons,
    }
