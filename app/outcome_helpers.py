VALID_OUTCOMES = {
    'NO_RESPONSE', 'ELIMINATED_NON_COMPLIANT', 'ELIMINATED_TECHNICAL', 'ELIMINATED_PRICE',
    'SHORTLISTED', 'INVITED_TO_NEXT_STEP', 'WON', 'LOST', 'LOST_TO_INCUMBENT', 'LOST_UNKNOWN'
}


def outcome_to_workflow_status(outcome: str) -> str:
    outcome = (outcome or '').upper().strip()
    if outcome == 'WON':
        return 'WON'
    if outcome in {'LOST', 'LOST_TO_INCUMBENT', 'LOST_UNKNOWN', 'ELIMINATED_NON_COMPLIANT', 'ELIMINATED_TECHNICAL', 'ELIMINATED_PRICE'}:
        return 'LOST'
    return 'PENDING'
