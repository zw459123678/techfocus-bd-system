from typing import Dict, Tuple

from app.common.types import coerce_rule_evaluation_result


def determine_go_type(policy: Dict, rule_eval: Dict, recommendation: str, total_score: int, timing_actionability: int) -> str:
    rule_eval = coerce_rule_evaluation_result(rule_eval)
    notice_type = rule_eval.notice_type or 'other'
    is_past_due = rule_eval.is_past_due
    disposition = rule_eval.rule_disposition or 'reject'
    recommendation = (recommendation or '').upper().strip()

    if disposition == 'watch':
        return 'WATCH'
    if not rule_eval.passes and not is_past_due:
        return 'NO_GO'
    if is_past_due:
        if notice_type == 'sources_sought' and total_score >= int(policy.get('past_due_sources_sought_go_intel_min', 60)):
            return 'GO_INTEL'
        return 'NO_GO'
    if recommendation == 'NO-GO':
        return 'NO_GO'
    if notice_type == 'solicitation':
        if recommendation == 'GO' and total_score >= int(policy.get('solicitation_go_bid_min', 75)) and timing_actionability >= int(policy.get('solicitation_min_timing_for_go_bid', 6)):
            return 'GO_BID'
        if total_score >= int(policy.get('solicitation_watch_min', 60)):
            return 'WATCH'
        return 'NO_GO'
    if notice_type == 'sources_sought':
        if recommendation == 'GO' and total_score >= int(policy.get('sources_sought_go_capture_min', 64)):
            return 'GO_CAPTURE'
        if total_score >= int(policy.get('sources_sought_go_intel_min', 52)):
            return 'GO_INTEL'
        return 'WATCH'
    if recommendation == 'GO' and total_score >= int(policy.get('other_go_capture_min', 72)):
        return 'GO_CAPTURE'
    if total_score >= int(policy.get('other_watch_min', 58)) or recommendation == 'WATCH':
        return 'WATCH'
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
    if go_type in {'GO_INTEL', 'WATCH'}:
        return 'OPPORTUNITY', 'low'
    return 'ARCHIVE', 'low'


def workflow_status_for_go_type(go_type: str) -> str:
    if go_type in {'GO_BID', 'GO_CAPTURE', 'GO_INTEL', 'WATCH'}:
        return 'QUALIFIED'
    if go_type == 'NO_GO':
        return 'ARCHIVED'
    return 'DISCOVERED'
