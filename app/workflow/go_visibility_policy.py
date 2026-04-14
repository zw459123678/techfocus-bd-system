from datetime import date
from typing import Optional, Tuple


ALLOWED_PRE_SOLICITATION_NOTICE_TYPES = {'sources_sought', 'rfi'}
EXCLUDED_NOTICE_TYPES = {'award_notice'}
GO_RECOMMENDATION_VALUES = {'GO', 'GO_BID', 'GO_CAPTURE'}


def _is_past(iso_date_text: Optional[str]) -> bool:
    value = (iso_date_text or '').strip()
    if not value:
        return False
    try:
        return date.fromisoformat(value) < date.today()
    except Exception:
        return False


def can_surface_go_today(
    notice_type: Optional[str],
    deadline_text: Optional[str],
    inactive_date_text: Optional[str],
    first_detected_today: bool,
    recommendation: Optional[str],
) -> Tuple[bool, str]:
    normalized_notice_type = (notice_type or '').strip().lower()
    normalized_recommendation = (recommendation or '').strip().upper()
    deadline_text = (deadline_text or '').strip()
    inactive_date_text = (inactive_date_text or '').strip()

    if not first_detected_today:
        return False, 'not-first-detected-today'
    if normalized_recommendation not in GO_RECOMMENDATION_VALUES:
        return False, 'not-go'
    if normalized_notice_type in EXCLUDED_NOTICE_TYPES:
        return False, 'excluded-notice-type'
    if _is_past(inactive_date_text):
        return False, 'inactive-date-past'
    if normalized_notice_type in ALLOWED_PRE_SOLICITATION_NOTICE_TYPES:
        return True, 'first-detected-pre-solicitation'
    if _is_past(deadline_text):
        return False, 'deadline-past'
    return True, 'first-detected-open-solicitation'


def should_email_go_today(
    existing_recommendation: Optional[str],
    notice_type: Optional[str],
    deadline_text: Optional[str],
    inactive_date_text: Optional[str],
) -> Tuple[bool, str, bool, bool]:
    is_new_go = (existing_recommendation or '').strip().upper() != 'GO'
    if not is_new_go:
        return False, 'unchanged-go-skip', False, False

    can_surface, reason = can_surface_go_today(
        notice_type=notice_type,
        deadline_text=deadline_text,
        inactive_date_text=inactive_date_text,
        first_detected_today=True,
        recommendation='GO',
    )
    if not can_surface:
        return False, f'go-locked:{reason}', True, False

    return True, 'new-go-first-detected', True, False
