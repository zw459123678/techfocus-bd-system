import re
from typing import Dict, List


KEYWORD_BUCKETS = {
    'capability_keywords': [
        'cybersecurity', 'compliance', 'rmf', 'ato', 'cloud', 'ai', 'machine learning',
        'data analytics', 'data engineering', 'zero trust', 'systems engineering',
        'software development', 'application development', 'devsecops', 'integration'
    ],
    'contract_type': ['idiq', 'task order', 'bpa', 'rfp', 'rfq', 'sources sought', 'rfi', 'ota', 'cso', 'baa', 'ara', 'broad agency announcement', 'agency research announcement'],
    'clearance_required': ['top secret', 'ts/sci', 'secret', 'public trust', 'clearance'],
    'response_type': ['capability statement', 'white paper', 'technical proposal', 'oral presentation', 'quote', 'rfi', 'sources sought', 'baa', 'ara', 'broad agency announcement', 'agency research announcement'],
    'named_products': ['uipath', 'medialab', 'archibus', 'planon', 'fm:systems', 'fm systems', 'servicenow', 'salesforce'],
    'delivery_model': ['oconus', 'sofa', 'onsite', 'on-site', 'local presence', 'resident on-site'],
    'mandatory_credentials': ['faa part 107', 'rad ii', 'industrial hygienist', 'top secret', 'ts/sci', 'professional engineer', 'public trust', '8140'],
    'competition': ['full and open', 'unrestricted'],
    'timing_signals': ['industry day', 'capability brief', 'site visit', 'questions due', 'question deadline'],
}


SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])\s+')
ON_SITE_PERCENT_RE = re.compile(r'\b(\d{1,3})\s*%\s*(?:remote\s*/\s*)?onsite\b|\bonsite\s*(\d{1,3})\s*%')


def _norm(text: str) -> str:
    return re.sub(r'\s+', ' ', (text or '').strip())


def split_sentences(text: str) -> List[str]:
    cleaned = _norm(text)
    if not cleaned:
        return []
    return [s.strip() for s in SENTENCE_SPLIT_RE.split(cleaned) if s.strip()]


def extract_keyword_matches(text: str, keywords: List[str]) -> List[str]:
    hay = (text or '').lower()
    matches = []
    for keyword in keywords:
        if keyword.lower() in hay:
            matches.append(keyword)
    return matches


def _extract_onsite_percent(text: str) -> int:
    hay = (text or '').lower()
    match = ON_SITE_PERCENT_RE.search(hay)
    if not match:
        return 0
    for group in match.groups():
        if group:
            try:
                return int(group)
            except Exception:
                return 0
    return 0


def extract_requirements(title: str, description: str, pdf_text: str) -> Dict:
    corpus = '\n'.join([title or '', description or '', pdf_text or ''])
    lower = corpus.lower()
    sentences = split_sentences(corpus)

    capability_keywords = extract_keyword_matches(lower, KEYWORD_BUCKETS['capability_keywords'])
    contract_types = extract_keyword_matches(lower, KEYWORD_BUCKETS['contract_type'])
    clearances = extract_keyword_matches(lower, KEYWORD_BUCKETS['clearance_required'])
    response_types = extract_keyword_matches(lower, KEYWORD_BUCKETS['response_type'])
    named_products = extract_keyword_matches(lower, KEYWORD_BUCKETS['named_products'])
    delivery_model = extract_keyword_matches(lower, KEYWORD_BUCKETS['delivery_model'])
    mandatory_credentials = extract_keyword_matches(lower, KEYWORD_BUCKETS['mandatory_credentials'])
    competition_terms = extract_keyword_matches(lower, KEYWORD_BUCKETS['competition'])
    timing_signals = extract_keyword_matches(lower, KEYWORD_BUCKETS['timing_signals'])
    onsite_percent = _extract_onsite_percent(lower)

    incumbent_risk = ''
    if any(token in lower for token in ['incumbent', 'follow-on', 'bridge', 'existing contractor']):
        incumbent_risk = 'high'
    elif any(token in lower for token in ['enterprise', 'multiple award', 'seaport', 'gwac', 'full and open']):
        incumbent_risk = 'medium'
    else:
        incumbent_risk = 'low'

    requirement_lines = []
    for sentence in sentences[:120]:
        lowered_sentence = sentence.lower()
        if any(token in lowered_sentence for token in ['shall', 'must', 'required', 'provide', 'support', 'demonstrate', 'submit']):
            requirement_lines.append(sentence)

    return {
        'capability_keywords': capability_keywords[:20],
        'clearance_required': clearances[0] if clearances else '',
        'contract_type': contract_types[0] if contract_types else '',
        'incumbent_risk': incumbent_risk,
        'response_type': response_types[0] if response_types else '',
        'named_products': named_products[:10],
        'delivery_model_keywords': delivery_model[:10],
        'mandatory_credentials': mandatory_credentials[:10],
        'competition_terms': competition_terms[:10],
        'timing_signals': timing_signals[:10],
        'onsite_percent': onsite_percent,
        'requirement_lines': requirement_lines[:25],
        'requirement_parse_confidence': min(1.0, 0.25 + (len(requirement_lines[:10]) * 0.05)),
    }
