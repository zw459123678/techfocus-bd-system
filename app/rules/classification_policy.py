from typing import Dict

from app.common.type_models.rules import ClassificationResult, HardRuleEvaluationResult, RuleEvaluationResult
from app.common.type_models.serialization import to_serializable
from app.rules.rule_engine import load_rules


HIGH_FIT_CAPTURE_KEYWORDS = {
    'technology transformation',
    'digital transformation',
    'digital modernization',
    'hrsm',
    'human resource service management',
    'solution',
    'platform',
    'analytics',
    'software',
    'automation',
    'data platform',
    'data management',
    'enterprise it',
}


ACTIVE_BID_TYPES = {'solicitation'}
CAPTURE_TYPES = {'sources_sought', 'rfi', 'draft_rfp', 'proposers_day', 'industry_day', 'open_call', 'cso', 'ota', 'market_research', 'baa', 'ara'}


def classify_with_policy(rule_eval: RuleEvaluationResult, hard_eval: HardRuleEvaluationResult, score: Dict, ai_recommendation: str) -> Dict:
    raw_rule_eval = to_serializable(rule_eval) or {}
    policy = load_rules().get('classification_policy', {})
    notice_type = rule_eval.notice_type or 'other'
    total_score = int(score.get('total_score', 0) or 0)
    win_probability_value = float(score.get('win_probability_value', 0) or 0)
    hard_disposition = hard_eval.hard_disposition or 'PASS'
    recommendation = (ai_recommendation or '').upper().strip()
    timing_actionability = int(score.get('timing_actionability', 0) or 0)
    response_type = str(score.get('response_type', '') or '').lower()
    white_paper_signal = bool(score.get('white_paper_signal'))
    reference_alignment_score = int(score.get('reference_alignment_score', 0) or 0)
    reference_conditional_flags = list(score.get('reference_conditional_flags', []) or [])
    preferred_set_aside_signal = bool(score.get('preferred_set_aside_signal'))
    past_performance_signal = bool(score.get('past_performance_signal'))
    staffing_feasible = bool(score.get('staffing_feasible'))
    paragon_dod_cyber_signal = bool(score.get('paragon_dod_cyber_signal'))
    paragon_high_clearance_signal = bool(score.get('paragon_high_clearance_signal'))
    ai_data_priority_signal = bool(score.get('ai_data_priority_signal'))
    reference_min_go = int(policy.get('reference_min_go', 8))
    reference_min_watch = int(policy.get('reference_min_watch', 5))
    reference_min_bid = int(policy.get('reference_min_bid', 9))
    text_blob = ' '.join([
        str(raw_rule_eval.get('title', '') or ''),
        str(raw_rule_eval.get('description', '') or ''),
        str(score.get('reason', '') or ''),
    ]).lower()
    high_fit_capture_signal = (
        bool(score.get('high_fit_capture_signal'))
        or bool(raw_rule_eval.get('high_fit_capture_signal'))
        or any(keyword in text_blob for keyword in HIGH_FIT_CAPTURE_KEYWORDS)
    )
    base_go_capture_min_win_probability = float(policy.get('go_capture_min_win_probability', 0.40))
    effective_go_capture_min_win_probability = base_go_capture_min_win_probability
    if ai_data_priority_signal or paragon_high_clearance_signal or high_fit_capture_signal:
        effective_go_capture_min_win_probability = min(effective_go_capture_min_win_probability, 0.35)
    effective_capture_total_min = int(policy.get('sources_sought_go_capture_min', 59))
    if ai_data_priority_signal or paragon_high_clearance_signal or high_fit_capture_signal:
        effective_capture_total_min = min(effective_capture_total_min, 50)
    if white_paper_signal and (ai_data_priority_signal or paragon_high_clearance_signal):
        effective_capture_total_min = min(effective_capture_total_min, 48)
    has_capture_wedge = (
        preferred_set_aside_signal
        or past_performance_signal
        or paragon_dod_cyber_signal
        or paragon_high_clearance_signal
        or ai_data_priority_signal
        or high_fit_capture_signal
    )
    conditional_risk_present = bool(reference_conditional_flags)
    effective_capture_notice = notice_type in CAPTURE_TYPES or (notice_type in ACTIVE_BID_TYPES and white_paper_signal)
    manual_go_override = (
        effective_capture_notice
        and white_paper_signal
        and reference_alignment_score >= reference_min_go
        and (paragon_high_clearance_signal or ai_data_priority_signal)
    )

    high_fit_capture_go = (
        recommendation == 'GO'
        and effective_capture_notice
        and high_fit_capture_signal
        and total_score >= int(policy.get('sources_sought_go_intel_min', 52))
        and timing_actionability >= int(policy.get('capture_min_timing_for_go', 3))
        and win_probability_value >= float(policy.get('high_fit_capture_min_win_probability', 0.25))
        and reference_alignment_score >= reference_min_go
    )

    if hard_disposition == 'NO_GO':
        go_type = 'NO_GO'
    elif reference_alignment_score < reference_min_watch:
        go_type = 'NO_GO'
    elif recommendation == 'NO-GO' and not manual_go_override:
        go_type = 'NO_GO'
    elif high_fit_capture_go:
        go_type = 'GO_CAPTURE'
    elif win_probability_value < effective_go_capture_min_win_probability:
        go_type = 'NO_GO'
    elif notice_type in ACTIVE_BID_TYPES and not rule_eval.is_past_due and not white_paper_signal:
        can_go_bid = (
            recommendation == 'GO'
            and total_score >= int(policy.get('solicitation_go_bid_min', 69))
            and reference_alignment_score >= reference_min_bid
            and (staffing_feasible or paragon_high_clearance_signal)
            and (preferred_set_aside_signal or past_performance_signal or paragon_high_clearance_signal or ai_data_priority_signal)
            and (not conditional_risk_present or paragon_high_clearance_signal)
        )
        go_type = 'GO_BID' if can_go_bid else 'NO_GO'
    elif effective_capture_notice:
        standard_capture_go = (
            (recommendation == 'GO' or (white_paper_signal and reference_alignment_score >= reference_min_go and has_capture_wedge))
            and total_score >= effective_capture_total_min
            and timing_actionability >= int(policy.get('capture_min_timing_for_go', 3))
            and reference_alignment_score >= reference_min_go
            and has_capture_wedge
            and (staffing_feasible or paragon_high_clearance_signal)
        )
        if conditional_risk_present and reference_alignment_score < reference_min_bid and not (paragon_high_clearance_signal or ai_data_priority_signal):
            standard_capture_go = False
        if standard_capture_go:
            go_type = 'GO_CAPTURE'
        else:
            go_type = 'NO_GO'
    elif rule_eval.is_past_due:
        go_type = 'NO_GO'
    else:
        go_type = 'NO_GO'

    if go_type == 'GO_BID':
        if total_score >= int(policy.get('must_bid_min_total_score', 85)) and win_probability_value >= 0.64:
            tier = 'MUST_BID'
            effort_level = 'high'
        elif total_score >= int(policy.get('fast_bid_go_bid_min', 69)):
            tier = 'FAST_BID'
            effort_level = 'medium'
        else:
            tier = 'OPPORTUNITY'
            effort_level = 'low'
    elif go_type == 'GO_CAPTURE':
        if total_score >= int(policy.get('fast_bid_go_capture_min', 82)):
            tier = 'FAST_BID'
            effort_level = 'medium'
        else:
            tier = 'OPPORTUNITY'
            effort_level = 'low'
    else:
        tier = 'ARCHIVE'
        effort_level = 'low'

    workflow_status = 'ARCHIVED' if go_type == 'NO_GO' else 'QUALIFIED'
    return ClassificationResult(
        go_type=go_type,
        tier=tier,
        effort_level=effort_level,
        workflow_status=workflow_status,
        classification_basis={
            'hard_disposition': hard_disposition,
            'notice_type': notice_type,
            'effective_capture_notice': effective_capture_notice,
            'response_type': response_type,
            'white_paper_signal': white_paper_signal,
            'total_score': total_score,
            'win_probability_value': win_probability_value,
            'timing_actionability': timing_actionability,
            'high_fit_capture_signal': high_fit_capture_signal,
            'reference_alignment_score': reference_alignment_score,
            'reference_conditional_flags': reference_conditional_flags,
            'has_capture_wedge': has_capture_wedge,
        },
    )
