from typing import Dict

from app.rule_engine import load_rules
from app.types import ClassificationResult


ACTIVE_BID_TYPES = {'solicitation'}
CAPTURE_TYPES = {'sources_sought', 'rfi', 'draft_rfp', 'proposers_day', 'open_call', 'cso', 'ota', 'market_research'}


def classify_with_policy(rule_eval: Dict, hard_eval: Dict, score: Dict, ai_recommendation: str) -> Dict:
    policy = load_rules().get('classification_policy', {})
    notice_type = rule_eval.get('notice_type', 'other')
    total_score = int(score.get('total_score', 0) or 0)
    win_probability_value = float(score.get('win_probability_value', 0) or 0)
    hard_disposition = hard_eval.get('hard_disposition', 'PASS')
    recommendation = (ai_recommendation or '').upper().strip()

    if hard_disposition == 'NO_GO':
        go_type = 'NO_GO'
    elif hard_disposition == 'GO_INTEL':
        go_type = 'GO_INTEL'
    elif hard_disposition == 'GO_CAPTURE':
        go_type = 'GO_CAPTURE'
    elif notice_type in ACTIVE_BID_TYPES and not rule_eval.get('is_past_due'):
        go_type = 'GO_BID' if recommendation == 'GO' and total_score >= int(policy.get('solicitation_go_bid_min', 75)) else 'WATCH'
    elif notice_type in CAPTURE_TYPES:
        go_type = 'GO_CAPTURE' if total_score >= int(policy.get('sources_sought_go_capture_min', 64)) else 'WATCH'
    elif rule_eval.get('is_past_due'):
        go_type = 'GO_INTEL' if total_score >= int(policy.get('past_due_sources_sought_go_intel_min', 60)) else 'NO_GO'
    elif recommendation == 'WATCH':
        go_type = 'WATCH'
    else:
        go_type = 'NO_GO'

    if go_type == 'GO_BID':
        if total_score >= int(policy.get('must_bid_min_total_score', 85)) and win_probability_value >= 0.64:
            tier = 'MUST_BID'
            effort_level = 'high'
        elif total_score >= int(policy.get('fast_bid_go_bid_min', 75)):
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
    elif go_type == 'GO_INTEL':
        tier = 'OPPORTUNITY'
        effort_level = 'low'
    elif go_type == 'WATCH':
        tier = 'OPPORTUNITY'
        effort_level = 'low'
    else:
        tier = 'ARCHIVE'
        effort_level = 'low'

    workflow_status = 'ARCHIVED' if go_type == 'NO_GO' else 'QUALIFIED'
    return {
        'go_type': go_type,
        'tier': tier,
        'effort_level': effort_level,
        'workflow_status': workflow_status,
        'classification_basis': {
            'hard_disposition': hard_disposition,
            'notice_type': notice_type,
            'total_score': total_score,
            'win_probability_value': win_probability_value,
        },
    }
