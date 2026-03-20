from typing import Any, Dict


CAPTURE_NOTICE_TYPES = {
    'sources_sought', 'rfi', 'draft_rfp', 'proposers_day', 'open_call', 'cso', 'ota', 'market_research'
}

INTEL_NOTICE_TYPES = {
    'award_notice', 'historical_pattern'
}

AUTO_NO_GO_TERMS = {
    'brand_name_only': ['brand name only', 'sole source brand name'],
    'pure_hardware': ['hardware procurement', 'equipment purchase', 'appliance purchase'],
    'construction_ae': ['construction', 'architect-engineer', 'architect engineer', 'civil engineering', 'ae services', 'a-e services'],
    'medical_clinical': ['clinical research', 'cro', 'medical supplies', 'patient care', 'diagnostic evaluation'],
    'space_hardware': ['space hardware', 'manufacturing', 'weapons', 'munitions', 'physical engineering'],
}


def _text(record: Dict[str, Any]) -> str:
    parts = [
        str(record.get('title') or ''),
        str(record.get('description') or ''),
        ' '.join(str((d or {}).get('content') or '') for d in (record.get('descriptions') or []) if isinstance(d, dict)),
        str(record.get('type') or ''),
        str(record.get('noticeType') or ''),
    ]
    return ' '.join(parts).lower()


def evaluate_hard_rules(record: Dict[str, Any], rule_eval: Dict[str, Any]) -> Dict[str, Any]:
    text = _text(record)
    notice_type = rule_eval.get('notice_type', 'other')
    reasons = []

    if rule_eval.get('is_past_due') and notice_type not in INTEL_NOTICE_TYPES and notice_type != 'sources_sought':
        return {'hard_disposition': 'NO_GO', 'hard_reasons': ['Past due and not eligible for intel mode']}

    for label, terms in AUTO_NO_GO_TERMS.items():
        if any(term in text for term in terms):
            reasons.append(label)
    if reasons:
        return {'hard_disposition': 'NO_GO', 'hard_reasons': reasons}

    if notice_type in CAPTURE_NOTICE_TYPES:
        return {'hard_disposition': 'GO_CAPTURE', 'hard_reasons': [f'Capture notice type: {notice_type}']}

    if notice_type in INTEL_NOTICE_TYPES:
        return {'hard_disposition': 'GO_INTEL', 'hard_reasons': [f'Intel notice type: {notice_type}']}

    if rule_eval.get('is_past_due') and notice_type == 'sources_sought':
        return {'hard_disposition': 'GO_INTEL', 'hard_reasons': ['Expired but relevant sources sought / historical demand signal']}

    return {'hard_disposition': 'PASS', 'hard_reasons': []}
