from typing import Dict

from app.common.types import coerce_classification_result


VALID_SUBMISSION_MODES = {
    'DRAFT_ONLY',
    'READY_FOR_REVIEW',
    'READY_TO_SEND',
    'SUBMITTED',
    'INTEL_ONLY',
    'ARCHIVE_ONLY',
}


def determine_submission_mode(classification: Dict, validation: Dict = None, recommendation: str = '') -> str:
    validation = validation or {}
    classification = coerce_classification_result(classification)
    go_type = classification.go_type
    tier = classification.tier
    effort_level = classification.effort_level
    rec = (recommendation or '').upper().strip()

    if go_type == 'GO_INTEL':
        return 'READY_FOR_REVIEW'
    if go_type == 'NO_GO':
        return 'ARCHIVE_ONLY'
    if rec not in {'GO', 'WATCH'}:
        return 'DRAFT_ONLY'
    if validation.get('errors'):
        return 'DRAFT_ONLY'
    if go_type == 'WATCH':
        return 'READY_FOR_REVIEW'
    if tier == 'MUST_BID':
        return 'READY_FOR_REVIEW'
    if validation.get('warnings'):
        return 'READY_FOR_REVIEW'
    if go_type == 'GO_BID':
        return 'READY_TO_SEND' if effort_level in {'medium', 'low'} else 'READY_FOR_REVIEW'
    if go_type == 'GO_CAPTURE':
        return 'READY_FOR_REVIEW'
    return 'READY_FOR_REVIEW'


def mode_to_submission_status(mode: str) -> str:
    mode = (mode or '').upper()
    mapping = {
        'DRAFT_ONLY': 'draft_only',
        'READY_FOR_REVIEW': 'ready_for_review',
        'READY_TO_SEND': 'ready_to_send',
        'SUBMITTED': 'submitted',
        'INTEL_ONLY': 'intel_only',
        'ARCHIVE_ONLY': 'not_submitted',
    }
    return mapping.get(mode, 'not_submitted')


def mode_to_workflow_status(mode: str, current_default: str = 'UNDER_REVIEW') -> str:
    mode = (mode or '').upper()
    mapping = {
        'DRAFT_ONLY': 'DRAFTING',
        'READY_FOR_REVIEW': 'UNDER_REVIEW',
        'READY_TO_SEND': 'READY_TO_SUBMIT',
        'SUBMITTED': 'SUBMITTED',
        'INTEL_ONLY': 'QUALIFIED',
        'ARCHIVE_ONLY': 'ARCHIVED',
    }
    return mapping.get(mode, current_default)
