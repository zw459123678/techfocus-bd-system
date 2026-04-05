from datetime import datetime
from typing import Dict, Optional

VALID_TRANSITIONS = {
    'DISCOVERED': {'NORMALIZED', 'QUALIFIED', 'ARCHIVED'},
    'NORMALIZED': {'QUALIFIED', 'ARCHIVED'},
    'QUALIFIED': {'SCORED', 'ARCHIVED'},
    'SCORED': {'ASSIGNED', 'DRAFTING', 'ARCHIVED'},
    'ASSIGNED': {'DRAFTING', 'ARCHIVED'},
    'DRAFTING': {'UNDER_REVIEW', 'ARCHIVED'},
    'UNDER_REVIEW': {'READY_TO_SUBMIT', 'DRAFTING', 'ARCHIVED'},
    'READY_TO_SUBMIT': {'SUBMITTED', 'UNDER_REVIEW', 'ARCHIVED'},
    'SUBMITTED': {'PENDING', 'WON', 'LOST', 'ARCHIVED'},
    'PENDING': {'WON', 'LOST', 'ARCHIVED'},
    'WON': {'ARCHIVED'},
    'LOST': {'ARCHIVED'},
    'ARCHIVED': {'QUALIFIED', 'DRAFTING', 'UNDER_REVIEW'},
}


def can_transition(current_status: Optional[str], next_status: str) -> bool:
    current = (current_status or 'DISCOVERED').upper()
    nxt = (next_status or '').upper()
    if current == nxt:
        return True
    allowed = VALID_TRANSITIONS.get(current, set())
    return nxt in allowed


def build_transition_record(notice_id: str, from_status: Optional[str], to_status: str, reason: str = '', actor: str = 'system') -> Dict:
    return {
        'notice_id': notice_id,
        'from_status': (from_status or 'DISCOVERED').upper(),
        'to_status': (to_status or '').upper(),
        'reason': reason,
        'actor': actor,
        'transitioned_at': datetime.utcnow().isoformat() + 'Z',
    }
