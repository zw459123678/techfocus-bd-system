import json
import os
import re
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
RULES_CONFIG_PATH = os.path.join(REPO_ROOT, 'knowledges', 'rules_config.json')

_DEFAULT_RULES = {
    'naics': {
        'core': ['541511', '541512', '541513', '541519', '541330', '541715', '518210'],
        'strict_required': False,
    },
    'set_asides': {
        'preferred': ['8(a)', 'wosb', 'edwosb', 'small business', 'total small business set-aside'],
    },
    'keywords': {
        'include': [
            'ai', 'machine learning', 'cyber', 'zero trust', 'cloud', 'data analytics',
            'data engineering', 'hpc', 'scientific computing', 'systems engineering',
            'mission support', 'software development', 'application development',
            'grc', 'compliance', 'vulnerability assessment', 'training', 'workforce development'
        ],
        'exclude': ['construction', 'furniture', 'janitorial', 'medical supplies', 'commodity', 'hvac', 'roofing', 'plumbing'],
    },
    'agencies': {
        'preferred': ['DoD', 'Army', 'Navy', 'Air Force', 'Space Force', 'SOCOM', 'TRANSCOM', 'DHS', 'CISA', 'VA'],
    },
    'watch_rules': {
        'large_vehicle_but_possible_sub_wedge': {
            'enabled': True,
            'keywords_any': ['idiq', 'ota', 'multiple award', 'broad agency announcement', 'sources sought', 'rfi'],
            'reason': 'Strategic WATCH: large or early-stage vehicle may still have a viable niche subcontract or capture-monitoring value even if not a clean GO.',
        },
    },
    'scoring': {
        'naics_match': 3,
        'preferred_set_aside': 2,
        'preferred_agency': 1,
        'include_keyword_cap': 4,
        'exclude_penalty': 5,
        'minimum_pass_score': 2,
        'watch_score_floor': 1,
        'sources_sought_bonus': 1,
        'past_due_sources_sought_penalty': 1,
        'past_due_other_penalty': 2,
        'past_due_solicitation_penalty': 100,
    },
    'classification_policy': {
        'past_due_sources_sought_go_intel_min': 60,
        'solicitation_go_bid_min': 75,
        'solicitation_watch_min': 60,
        'solicitation_min_timing_for_go_bid': 6,
        'sources_sought_go_capture_min': 64,
        'sources_sought_go_intel_min': 52,
        'other_go_capture_min': 72,
        'other_watch_min': 58,
        'must_bid_min_total_score': 85,
        'must_bid_min_competition_risk': 6,
        'must_bid_min_timing': 7,
        'fast_bid_go_bid_min': 75,
        'fast_bid_go_capture_min': 82,
        'strategic_capture_min': 72,
        'strategic_capture_min_value': 8,
    },
    'dimension_weights': {
        'capability_fit': 25,
        'accessibility': 20,
        'agency_fit': 15,
        'competition_risk': 10,
        'timing_actionability': 10,
        'contract_type_fit': 10,
        'strategic_value': 10,
    },
    'win_probability_policy': {
        'high_min_total_score': 85,
        'medium_min_total_score': 65,
        'high_value': 0.75,
        'medium_value': 0.5,
        'low_value': 0.25,
    },
}


def load_rules() -> Dict[str, Any]:
    if not os.path.exists(RULES_CONFIG_PATH):
        return _DEFAULT_RULES
    with open(RULES_CONFIG_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    merged = json.loads(json.dumps(_DEFAULT_RULES))
    for section, value in data.items():
        if isinstance(value, dict) and isinstance(merged.get(section), dict):
            merged[section].update(value)
        else:
            merged[section] = value
    return merged


def get_core_naics() -> List[str]:
    return load_rules()['naics']['core']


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

    text = ' '.join(p for p in parts if p).lower()
    text = re.sub(r'[^a-z0-9+/().\-]+', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def _keyword_matches(text: str, keyword: str) -> bool:
    kw = (keyword or '').strip().lower()
    if not kw:
        return False

    if re.fullmatch(r'[a-z0-9+/().-]+', kw):
        pattern = rf'(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])'
        return re.search(pattern, text) is not None

    normalized_kw = re.sub(r'[^a-z0-9+/().\-]+', ' ', kw)
    normalized_kw = re.sub(r'\s+', ' ', normalized_kw).strip()
    if not normalized_kw:
        return False
    pattern = rf'(?<![a-z0-9]){re.escape(normalized_kw)}(?![a-z0-9])'
    return re.search(pattern, text) is not None


def _extract_naics(record: Dict[str, Any]) -> str:
    possible = [record.get('naicsCode'), record.get('naics'), record.get('naics_cd')]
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


def _extract_agency(record: Dict[str, Any]) -> str:
    return ' '.join(filter(None, [_norm(record.get('department')), _norm(record.get('subTier')), _norm(record.get('office'))])).strip()


def _parse_date(value: Any) -> Optional[date]:
    text = _norm(value)
    if not text:
        return None
    text = text.strip()
    candidates = [text]
    if len(text) >= 10:
        candidates.append(text[:10])
    normalized = text.replace('Z', '+00:00')
    candidates.append(normalized)
    if len(normalized) >= 10:
        candidates.append(normalized[:10])

    for candidate in candidates:
        candidate = candidate.strip()
        if not candidate:
            continue
        try:
            if len(candidate) == 10:
                return datetime.strptime(candidate, '%Y-%m-%d').date()
            return datetime.fromisoformat(candidate).date()
        except Exception:
            continue
    return None


def _extract_notice_type(record: Dict[str, Any]) -> str:
    fields = [
        record.get('type'),
        record.get('noticeType'),
        record.get('solicitationType'),
        record.get('solicitation'),
        record.get('classificationCode'),
        record.get('title'),
    ]
    text = ' '.join(_norm(v) for v in fields if _norm(v)).lower()

    if any(token in text for token in ['proposers day', 'proposer day']):
        return 'proposers_day'
    if any(token in text for token in ['industry day']):
        return 'industry_day'
    if any(token in text for token in ['draft rfp', 'draft request for proposal']):
        return 'draft_rfp'
    if any(token in text for token in ['open call']):
        return 'open_call'
    if any(token in text for token in ['cso', 'commercial solutions opening']):
        return 'cso'
    if any(token in text for token in ['ota', 'other transaction', 'other transaction authority']):
        return 'ota'
    if any(token in text for token in ['market research']):
        return 'market_research'
    if any(token in text for token in ['award notice', 'award', 'intent to award']):
        return 'award_notice'
    if any(token in text for token in ['rfi', 'request for information']):
        return 'rfi'
    if any(token in text for token in ['source sought', 'sources sought']):
        return 'sources_sought'
    if any(token in text for token in ['solicitation', 'rfp', 'request for proposal', 'rfq', 'request for quote', 'ifb', 'invitation for bid']):
        return 'solicitation'
    if any(token in text for token in ['presolicitation', 'pre-solicitation', 'combined synopsis/solicitation']):
        return 'solicitation'
    return 'other'


def _extract_deadline(record: Dict[str, Any]) -> Optional[date]:
    for key in ['responseDeadLine', 'responseDeadline', 'archiveDate', 'dueDate', 'closeDate']:
        parsed = _parse_date(record.get(key))
        if parsed:
            return parsed
    solicitation = record.get('solicitation')
    if isinstance(solicitation, dict):
        deadlines = solicitation.get('deadlines') or {}
        for key in ['response', 'offerReceipt', 'archiveDate']:
            parsed = _parse_date(deadlines.get(key))
            if parsed:
                return parsed
    return None


def classify_opportunity(rule_eval: Dict[str, Any], ai_recommendation: Optional[str] = None, ai_win_probability: Optional[str] = None, score: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    score = score or {}
    policy = load_rules().get('classification_policy', {})
    notice_type = rule_eval.get('notice_type', 'other')
    is_past_due = bool(rule_eval.get('is_past_due'))
    rule_score = int(rule_eval.get('rule_score', 0) or 0)
    total_score = int(score.get('total_score', 0) or 0)
    competition_risk = int(score.get('competition_risk', 0) or 0)
    timing_actionability = int(score.get('timing_actionability', 0) or 0)
    strategic_value = int(score.get('strategic_value', 0) or 0)
    recommendation = (ai_recommendation or '').upper().strip()
    win_probability = (ai_win_probability or '').strip().lower()
    disposition = rule_eval.get('rule_disposition', 'reject')

    if disposition == 'watch':
        go_type = 'WATCH'
    elif not rule_eval.get('passes') and not is_past_due:
        go_type = 'NO_GO'
    elif is_past_due:
        if notice_type == 'sources_sought' and total_score >= int(policy.get('past_due_sources_sought_go_intel_min', 60)):
            go_type = 'GO_INTEL'
        else:
            go_type = 'NO_GO'
    elif recommendation == 'NO-GO':
        go_type = 'NO_GO'
    elif notice_type == 'solicitation':
        if recommendation == 'GO' and total_score >= int(policy.get('solicitation_go_bid_min', 75)) and timing_actionability >= int(policy.get('solicitation_min_timing_for_go_bid', 6)):
            go_type = 'GO_BID'
        elif total_score >= int(policy.get('solicitation_watch_min', 60)):
            go_type = 'WATCH'
        else:
            go_type = 'NO_GO'
    elif notice_type == 'sources_sought':
        if recommendation == 'GO' and total_score >= int(policy.get('sources_sought_go_capture_min', 64)):
            go_type = 'GO_CAPTURE'
        elif total_score >= int(policy.get('sources_sought_go_intel_min', 52)):
            go_type = 'GO_INTEL'
        else:
            go_type = 'WATCH'
    else:
        if recommendation == 'GO' and total_score >= int(policy.get('other_go_capture_min', 72)):
            go_type = 'GO_CAPTURE'
        elif total_score >= int(policy.get('other_watch_min', 58)) or recommendation == 'WATCH':
            go_type = 'WATCH'
        else:
            go_type = 'NO_GO'

    if go_type == 'GO_BID':
        if total_score >= int(policy.get('must_bid_min_total_score', 85)) and win_probability == 'high' and competition_risk >= int(policy.get('must_bid_min_competition_risk', 6)) and timing_actionability >= int(policy.get('must_bid_min_timing', 7)):
            tier = 'MUST_BID'
            effort_level = 'high'
        elif total_score >= int(policy.get('fast_bid_go_bid_min', 75)):
            tier = 'FAST_BID'
            effort_level = 'medium'
        else:
            tier = 'OPPORTUNITY'
            effort_level = 'medium'
    elif go_type == 'GO_CAPTURE':
        if total_score >= int(policy.get('fast_bid_go_capture_min', 82)) or (strategic_value >= int(policy.get('strategic_capture_min_value', 8)) and total_score >= int(policy.get('strategic_capture_min', 72))):
            tier = 'FAST_BID'
            effort_level = 'medium'
        else:
            tier = 'OPPORTUNITY'
            effort_level = 'low'
    elif go_type == 'GO_INTEL':
        tier = 'OPPORTUNITY'
        effort_level = 'low'
    elif go_type == 'WATCH':
        tier = 'OPPORTUNITY'
        effort_level = 'low'
    else:
        tier = 'ARCHIVE'
        effort_level = 'low'

    workflow_status = 'DISCOVERED'
    if go_type in {'GO_BID', 'GO_CAPTURE', 'GO_INTEL', 'WATCH'}:
        workflow_status = 'QUALIFIED'
    elif go_type == 'NO_GO':
        workflow_status = 'ARCHIVED'

    return {
        'go_type': go_type,
        'tier': tier,
        'effort_level': effort_level,
        'workflow_status': workflow_status,
        'classification_basis': {
            'total_score': total_score,
            'rule_score': rule_score,
            'competition_risk': competition_risk,
            'timing_actionability': timing_actionability,
            'strategic_value': strategic_value,
            'notice_type': notice_type,
            'is_past_due': is_past_due,
            'recommendation': recommendation,
            'win_probability': win_probability,
        },
    }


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
    strategic_rules = rules.get('strategic_rules', {})
    watch_rules = rules.get('watch_rules', {})
    core_naics = rules['naics']['core']
    strict_required = rules['naics'].get('strict_required', False)
    scoring = rules['scoring']
    notice_type = _extract_notice_type(record)
    deadline_date = _extract_deadline(record)
    today = datetime.now(timezone.utc).date()
    is_past_due = bool(deadline_date and deadline_date < today)

    matched_keywords = [kw for kw in include_keywords if _keyword_matches(text, kw)]
    excluded_keywords = [kw for kw in exclude_keywords if _keyword_matches(text, kw)]
    preferred_set_aside = any(_keyword_matches(set_aside.lower(), token) for token in preferred_set_asides)
    preferred_agency = any(_keyword_matches(agency.lower(), token) for token in preferred_agencies)
    naics_match = any(code in naics for code in core_naics)

    rule_score = 0
    reasons: List[str] = []
    score_breakdown: Dict[str, int] = {
        'naics_match': 0,
        'preferred_set_aside': 0,
        'preferred_agency': 0,
        'include_keywords': 0,
        'exclude_penalty': 0,
        'time_filter': 0,
        'notice_type_adjustment': 0,
    }

    if naics_match:
        score_breakdown['naics_match'] = scoring['naics_match']
        rule_score += scoring['naics_match']
        reasons.append(f'NAICS match: {naics or "unknown"}')
    elif strict_required:
        reasons.append('Rejected: NAICS did not match strict allowlist')

    if preferred_set_aside:
        score_breakdown['preferred_set_aside'] = scoring['preferred_set_aside']
        rule_score += scoring['preferred_set_aside']
        reasons.append(f'Preferred set-aside: {set_aside}')

    if preferred_agency:
        score_breakdown['preferred_agency'] = scoring['preferred_agency']
        rule_score += scoring['preferred_agency']
        reasons.append(f'Preferred agency: {agency}')

    if matched_keywords:
        keyword_points = min(len(matched_keywords), scoring['include_keyword_cap'])
        score_breakdown['include_keywords'] = keyword_points
        rule_score += keyword_points
        reasons.append('Keyword match: ' + ', '.join(matched_keywords[:6]))

    if notice_type == 'sources_sought':
        sources_sought_bonus = int(scoring.get('sources_sought_bonus', 1))
        score_breakdown['notice_type_adjustment'] = sources_sought_bonus
        rule_score += sources_sought_bonus
        reasons.append('Notice type: Sources Sought / RFI (capture signal)')
    elif notice_type == 'solicitation':
        reasons.append('Notice type: Solicitation')

    hard_reject = bool(excluded_keywords)
    if excluded_keywords:
        score_breakdown['exclude_penalty'] = -scoring['exclude_penalty']
        rule_score -= scoring['exclude_penalty']
        reasons.append('Excluded by keyword: ' + ', '.join(excluded_keywords[:6]))

    if is_past_due:
        if notice_type == 'solicitation':
            penalty = int(scoring.get('past_due_solicitation_penalty', 100))
            score_breakdown['time_filter'] = -penalty
            rule_score -= penalty
            hard_reject = True
            reasons.append(f'Time filter: solicitation is past due ({deadline_date.isoformat()})')
        elif notice_type == 'sources_sought':
            penalty = int(scoring.get('past_due_sources_sought_penalty', 1))
            score_breakdown['time_filter'] = -penalty
            rule_score -= penalty
            reasons.append(f'Time filter: sources sought is past due but still reviewable ({deadline_date.isoformat()})')
        else:
            penalty = int(scoring.get('past_due_other_penalty', 2))
            score_breakdown['time_filter'] = -penalty
            rule_score -= penalty
            reasons.append(f'Time filter: notice is past due ({deadline_date.isoformat()})')
    elif deadline_date:
        reasons.append(f'Time filter: open through {deadline_date.isoformat()}')

    for rule_name, strategic_rule in strategic_rules.items():
        if not strategic_rule.get('enabled', False):
            continue
        rule_naics = strategic_rule.get('naics', [])
        keywords_all = [k.lower() for k in strategic_rule.get('keywords_all', [])]
        keywords_any = [k.lower() for k in strategic_rule.get('keywords_any', [])]
        set_aside_absent = strategic_rule.get('set_aside_absent', False)

        naics_ok = (not rule_naics) or any(code in naics for code in rule_naics)
        all_ok = all(_keyword_matches(text, k) for k in keywords_all) if keywords_all else True
        any_ok = any(_keyword_matches(text, k) for k in keywords_any) if keywords_any else True
        set_aside_ok = (not set_aside_absent) or (not set_aside.strip())

        if naics_ok and all_ok and any_ok and set_aside_ok:
            hard_reject = True
            reasons.append(strategic_rule.get('reason', f'Strategic reject: {rule_name}'))

    watch_reasons: List[str] = []
    for rule_name, watch_rule in watch_rules.items():
        if not watch_rule.get('enabled', False):
            continue
        rule_naics = watch_rule.get('naics', [])
        keywords_all = [k.lower() for k in watch_rule.get('keywords_all', [])]
        keywords_any = [k.lower() for k in watch_rule.get('keywords_any', [])]
        naics_ok = (not rule_naics) or any(code in naics for code in rule_naics)
        all_ok = all(_keyword_matches(text, k) for k in keywords_all) if keywords_all else True
        any_ok = any(_keyword_matches(text, k) for k in keywords_any) if keywords_any else True
        if naics_ok and all_ok and any_ok:
            watch_reasons.append(watch_rule.get('reason', f'Strategic watch: {rule_name}'))

    capture_like_notice = notice_type in {'sources_sought', 'rfi', 'draft_rfp', 'proposers_day', 'industry_day', 'open_call', 'cso', 'ota', 'market_research', 'award_notice'}
    has_signal = bool(matched_keywords or preferred_agency or preferred_set_aside or naics_match)

    passes = not hard_reject and (
        rule_score >= scoring['minimum_pass_score']
        or (capture_like_notice and has_signal)
        or (is_past_due and has_signal)
    )
    if strict_required and not naics_match and not capture_like_notice:
        passes = False
    if watch_reasons and not hard_reject and rule_score >= scoring.get('watch_score_floor', 1):
        reasons.extend(watch_reasons)
    if not reasons:
        reasons.append('No strong rule match')

    qualified_watch = bool(watch_reasons) and (rule_score >= scoring.get('watch_score_floor', 1))

    rule_disposition = 'reject'
    if hard_reject:
        rule_disposition = 'reject'
    elif passes:
        rule_disposition = 'pass'
    elif qualified_watch:
        rule_disposition = 'watch'

    return {
        'passes': passes,
        'rule_score': rule_score,
        'score_breakdown': score_breakdown,
        'naics_code': naics,
        'set_aside': set_aside,
        'agency': agency,
        'naics_match': naics_match,
        'preferred_set_aside': preferred_set_aside,
        'preferred_agency': preferred_agency,
        'matched_keywords': matched_keywords,
        'excluded_keywords': excluded_keywords,
        'reasons': reasons,
        'watch_reasons': watch_reasons,
        'rule_disposition': rule_disposition,
        'notice_type': notice_type,
        'deadline_date': deadline_date.isoformat() if deadline_date else None,
        'is_past_due': is_past_due,
    }
