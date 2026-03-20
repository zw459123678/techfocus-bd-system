import re
from typing import Dict, List


KEYWORD_BUCKETS = {
    'capability_keywords': [
        'cybersecurity', 'compliance', 'rmf', 'ato', 'cloud', 'ai', 'machine learning',
        'data analytics', 'data engineering', 'zero trust', 'systems engineering',
        'software development', 'application development', 'devsecops', 'integration'
    ],
    'contract_type': ['idiq', 'task order', 'bpa', 'rfp', 'rfq', 'sources sought', 'rfi', 'ota', 'cso'],
    'clearance_required': ['top secret', 'ts/sci', 'secret', 'public trust', 'clearance'],
    'response_type': ['capability statement', 'white paper', 'technical proposal', 'oral presentation', 'quote'],
}


SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])\s+')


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
    for kw in keywords:
        if kw.lower() in hay:
            matches.append(kw)
    return matches


def extract_requirements(title: str, description: str, pdf_text: str) -> Dict:
    corpus = '\n'.join([title or '', description or '', pdf_text or ''])
    lower = corpus.lower()
    sentences = split_sentences(corpus)

    capability_keywords = extract_keyword_matches(lower, KEYWORD_BUCKETS['capability_keywords'])
    contract_types = extract_keyword_matches(lower, KEYWORD_BUCKETS['contract_type'])
    clearances = extract_keyword_matches(lower, KEYWORD_BUCKETS['clearance_required'])
    response_types = extract_keyword_matches(lower, KEYWORD_BUCKETS['response_type'])

    incumbent_risk = ''
    if any(token in lower for token in ['incumbent', 'follow-on', 'bridge', 'existing contractor']):
        incumbent_risk = 'high'
    elif any(token in lower for token in ['enterprise', 'multiple award', 'seaport', 'gwac', 'full and open']):
        incumbent_risk = 'medium'
    else:
        incumbent_risk = 'low'

    requirement_lines = []
    for sentence in sentences[:120]:
        s = sentence.lower()
        if any(token in s for token in ['shall', 'must', 'required', 'provide', 'support', 'demonstrate', 'submit']):
            requirement_lines.append(sentence)

    return {
        'capability_keywords': capability_keywords[:20],
        'clearance_required': clearances[0] if clearances else '',
        'contract_type': contract_types[0] if contract_types else '',
        'incumbent_risk': incumbent_risk,
        'response_type': response_types[0] if response_types else '',
        'requirement_lines': requirement_lines[:25],
        'requirement_parse_confidence': min(1.0, 0.25 + (len(requirement_lines[:10]) * 0.05)),
    }
