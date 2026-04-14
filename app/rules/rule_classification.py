from typing import Dict, Tuple

from app.common.type_models.rules import RuleEvaluationResult


def determine_go_type(policy: Dict, rule_eval: RuleEvaluationResult, recommendation: str, total_score: int, timing_actionability: int) -> str:
    notice_type = rule_eval.notice_type or 'other'
    is_past_due = rule_eval.is_past_due
    disposition = rule_eval.rule_disposition or 'reject'
    recommendation = (recommendation or '').upper().strip()

    if not rule_eval.passes and not is_past_due:
        return 'NO_GO'
    if is_past_due:
        return 'NO_GO'
    if recommendation == 'NO-GO':
        return 'NO_GO'
    if notice_type == 'solicitation':
        if recommendation == 'GO' and total_score >= int(policy.get('solicitation_go_bid_min', 75)) and timing_actionability >= int(policy.get('solicitation_min_timing_for_go_bid', 6)):
            return 'GO_BID'
        return 'NO_GO'
    if notice_type == 'sources_sought':
        if recommendation == 'GO' and total_score >= int(policy.get('sources_sought_go_capture_min', 64)):
            return 'GO_CAPTURE'
        return 'NO_GO'
    if recommendation == 'GO' and total_score >= int(policy.get('other_go_capture_min', 72)):
        return 'GO_CAPTURE'
    return 'NO_GO'


def determine_tier_and_effort(policy: Dict, go_type: str, total_score: int, win_probability: str, competition_risk: int, timing_actionability: int, strategic_value: int) -> Tuple[str, str]:
    normalized_win_probability = (win_probability or '').strip().lower()

    if go_type == 'GO_BID':
        if total_score >= int(policy.get('must_bid_min_total_score', 85)) and normalized_win_probability == 'high' and competition_risk >= int(policy.get('must_bid_min_competition_risk', 6)) and timing_actionability >= int(policy.get('must_bid_min_timing', 7)):
            return 'MUST_BID', 'high'
        if total_score >= int(policy.get('fast_bid_go_bid_min', 75)):
            return 'FAST_BID', 'medium'
        return 'OPPORTUNITY', 'medium'
    if go_type == 'GO_CAPTURE':
        if total_score >= int(policy.get('fast_bid_go_capture_min', 82)) or (strategic_value >= int(policy.get('strategic_capture_min_value', 8)) and total_score >= int(policy.get('strategic_capture_min', 72))):
            return 'FAST_BID', 'medium'
        return 'OPPORTUNITY', 'medium'
    return 'ARCHIVE', 'low'


def workflow_status_for_go_type(go_type: str) -> str:
    if go_type in {'GO_BID', 'GO_CAPTURE'}:
        return 'QUALIFIED'
    if go_type == 'NO_GO':
        return 'ARCHIVED'
    return 'DISCOVERED'
