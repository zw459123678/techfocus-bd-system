import json
import os
import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.common.paths import KNOWLEDGE_BASE_DIR
from app.common.type_models.rules import ClassificationResult, RuleEvaluationResult
from app.rules.rule_evaluation_helpers import (
    CAPTURE_LIKE_NOTICE_TYPES,
    apply_strategic_rules,
    collect_keyword_signals,
    collect_watch_reasons,
    determine_rule_disposition,
)
from app.rules.rule_classification import determine_go_type, determine_tier_and_effort, workflow_status_for_go_type
from app.rules.rule_parsing import (
    _norm,
    collect_text as _collect_text,
    extract_agency as _extract_agency,
    extract_deadline as _extract_deadline,
    extract_naics as _extract_naics,
    extract_notice_type as _extract_notice_type,
    extract_set_aside as _extract_set_aside,
    keyword_matches as _keyword_matches,
)
from app.rules.rule_scoring import apply_base_signals, apply_exclusion_and_timing

RULES_CONFIG_PATH = KNOWLEDGE_BASE_DIR / 'rules_config.json'

HIGH_FIT_CAPTURE_TERMS = [
    'technology transformation',
    'digital transformation',
    'digital modernization',
    'enterprise it',
    'human resource service management',
    'hrsm',
    'solution',
    'platform',
    'analytics',
    'software',
    'automation',
    'data platform',
    'data management',
]

RESTRICTED_VEHICLE_TERMS = [
    'seaport', 'stratus', 'cio-sp', 'eis', 'oasis', 'alliant', 'restricted pool', 'bpa holder'
]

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
    if not RULES_CONFIG_PATH.exists():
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


def get_rules_fingerprint() -> str:
    normalized = json.dumps(load_rules(), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


def get_core_naics() -> List[str]:
    return load_rules()['naics']['core']


def classify_opportunity(rule_eval: RuleEvaluationResult, ai_recommendation: Optional[str] = None, ai_win_probability: Optional[str] = None, score: Optional[Dict[str, Any]] = None) -> ClassificationResult:
    score = score or {}
    policy = load_rules().get('classification_policy', {})
    notice_type = rule_eval.notice_type or 'other'
    is_past_due = rule_eval.is_past_due
    rule_score = rule_eval.rule_score
    total_score = int(score.get('total_score', 0) or 0)
    competition_risk = int(score.get('competition_risk', 0) or 0)
    timing_actionability = int(score.get('timing_actionability', 0) or 0)
    strategic_value = int(score.get('strategic_value', 0) or 0)
    recommendation = (ai_recommendation or '').upper().strip()
    win_probability = (ai_win_probability or '').strip().lower()
    go_type = determine_go_type(policy, rule_eval, recommendation, total_score, timing_actionability)
    tier, effort_level = determine_tier_and_effort(
        policy,
        go_type,
        total_score,
        win_probability,
        competition_risk,
        timing_actionability,
        strategic_value,
    )
    workflow_status = workflow_status_for_go_type(go_type)

    return ClassificationResult(
        go_type=go_type,
        tier=tier,
        effort_level=effort_level,
        workflow_status=workflow_status,
        classification_basis={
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
    )


def evaluate_record(record: Dict[str, Any]) -> RuleEvaluationResult:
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

    matched_keywords, excluded_keywords = collect_keyword_signals(text, include_keywords, exclude_keywords)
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

    rule_score = apply_base_signals(
        scoring,
        naics_match,
        strict_required,
        preferred_set_aside,
        preferred_agency,
        matched_keywords,
        notice_type,
        naics,
        set_aside,
        agency,
        score_breakdown,
        reasons,
        rule_score,
    )

    rule_score, hard_reject = apply_exclusion_and_timing(
        scoring,
        excluded_keywords,
        is_past_due,
        notice_type,
        deadline_date,
        score_breakdown,
        reasons,
        rule_score,
    )

    strategic_reject_reasons = apply_strategic_rules(text, naics, set_aside, strategic_rules)
    if strategic_reject_reasons:
        hard_reject = True
        reasons.extend(strategic_reject_reasons)

    if strict_required and not naics_match:
        hard_reject = True
        reasons.append('NAICS outside approved core GovCon IT whitelist')

    watch_reasons = collect_watch_reasons(text, naics, watch_rules)

    capture_like_notice = notice_type in CAPTURE_LIKE_NOTICE_TYPES
    has_signal = bool(matched_keywords or preferred_agency or preferred_set_aside or naics_match)
    high_fit_capture_signal = capture_like_notice and any(term in text for term in HIGH_FIT_CAPTURE_TERMS)
    restricted_vehicle_signal = any(term in text for term in RESTRICTED_VEHICLE_TERMS)
    strong_capture_signal = (
        preferred_set_aside
        or high_fit_capture_signal
        or len(matched_keywords) >= 2
        or (preferred_agency and naics_match)
    )

    if capture_like_notice and not strong_capture_signal and not hard_reject:
        watch_reasons.append(
            'Early-stage notice lacks enough TechFocus-specific capture evidence (set-aside, stacked fit, or high-fit theme)'
        )

    if restricted_vehicle_signal and not preferred_set_aside and not hard_reject:
        watch_reasons.append('Restricted vehicle / large-prime capture pattern detected; require stronger wedge before GO')

    passes = not hard_reject and (
        rule_score >= scoring['minimum_pass_score']
        or (capture_like_notice and strong_capture_signal)
        or high_fit_capture_signal
        or (is_past_due and has_signal)
    )
    if strict_required and not naics_match:
        passes = False
    if watch_reasons and not hard_reject and rule_score >= scoring.get('watch_score_floor', 1):
        reasons.extend(watch_reasons)
    if not reasons:
        reasons.append('No strong rule match')

    qualified_watch = bool(watch_reasons) and (rule_score >= scoring.get('watch_score_floor', 1))

    rule_disposition = determine_rule_disposition(
        hard_reject,
        passes,
        watch_reasons,
        rule_score,
        scoring.get('watch_score_floor', 1),
    )
    if rule_disposition == 'watch' and high_fit_capture_signal:
        rule_disposition = 'pass'
        reasons.append('High-fit capture signal: allow downstream AI scoring/classification instead of early WATCH filter')

    return RuleEvaluationResult(
        passes=passes,
        rule_score=rule_score,
        score_breakdown=score_breakdown,
        naics_code=naics,
        set_aside=set_aside,
        agency=agency,
        naics_match=naics_match,
        preferred_set_aside=preferred_set_aside,
        preferred_agency=preferred_agency,
        matched_keywords=matched_keywords,
        excluded_keywords=excluded_keywords,
        reasons=reasons,
        watch_reasons=watch_reasons,
        rule_disposition=rule_disposition,
        notice_type=notice_type,
        deadline_date=deadline_date.isoformat() if deadline_date else None,
        is_past_due=is_past_due,
        high_fit_capture_signal=high_fit_capture_signal,
    )
