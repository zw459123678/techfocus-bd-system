from typing import Dict, List

from app.common.types import coerce_classification_result


FULL_PROPOSAL_ARTIFACTS = [
    'executive_summary',
    'technical_approach',
    'management_approach',
    'staffing_plan',
    'past_performance',
    'compliance_matrix',
    'pricing_assumptions',
    'submission_email',
]

FAST_BID_ARTIFACTS = [
    'capability_summary',
    'technical_response',
    'relevant_experience',
    'compliance_bullets',
    'submission_email',
]

CAPTURE_RESPONSE_ARTIFACTS = [
    'capture_response_package',
    'sources_sought_draft',
    'capability_summary',
    'relevant_experience',
    'compliance_bullets',
    'capability_statement_email',
    'teaming_outreach',
    'submission_email',
]

CAPABILITY_STATEMENT_ARTIFACTS = [
    'capability_statement',
    'capability_summary',
    'relevant_experience',
    'sources_sought_draft',
    'submission_email',
]

OPPORTUNITY_ARTIFACTS = [
    'capability_statement_email',
    'interest_notice',
    'teaming_outreach',
]


def route_proposal_strategy(classification: Dict, notice_type: str = '') -> Dict:
    classification = coerce_classification_result(classification)
    go_type = classification.go_type
    tier = classification.tier
    normalized_notice_type = (notice_type or '').strip().lower()
    is_sources_sought_like = normalized_notice_type in {'sources_sought', 'sources sought', 'rfi', 'request_for_information'}

    if tier == 'MUST_BID' or (go_type == 'GO_BID' and tier == 'FAST_BID'):
        package_type = 'full_proposal' if tier == 'MUST_BID' else 'fast_bid'
    elif tier == 'FAST_BID':
        package_type = 'fast_bid'
    elif tier == 'OPPORTUNITY':
        package_type = 'capability_statement' if is_sources_sought_like else 'opportunity_light'
    else:
        package_type = 'archive_only'

    if go_type == 'GO_CAPTURE':
        package_type = 'capture_response'
    elif go_type == 'GO_INTEL':
        package_type = 'intel_only' if tier != 'FAST_BID' else 'capture_response'
    elif go_type == 'WATCH':
        package_type = 'opportunity_light'
    elif go_type == 'NO_GO':
        package_type = 'archive_only'

    if package_type == 'full_proposal':
        artifacts = FULL_PROPOSAL_ARTIFACTS
        prompt_route = 'go_bid_full_proposal'
    elif package_type == 'fast_bid':
        artifacts = FAST_BID_ARTIFACTS
        prompt_route = 'fast_bid_short_response'
    elif package_type == 'capture_response':
        artifacts = CAPTURE_RESPONSE_ARTIFACTS
        prompt_route = 'sources_sought_rfi'
    elif package_type == 'capability_statement':
        artifacts = CAPABILITY_STATEMENT_ARTIFACTS
        prompt_route = 'sources_sought_rfi'
    elif package_type == 'opportunity_light':
        artifacts = OPPORTUNITY_ARTIFACTS
        prompt_route = 'opportunity_light_touch'
    elif package_type == 'intel_only':
        artifacts = ['internal_capture_summary', 'interest_notice']
        prompt_route = 'intel_capture_note'
    else:
        artifacts = []
        prompt_route = 'archive_only'

    return {
        'package_type': package_type,
        'artifacts': artifacts,
        'prompt_route': prompt_route,
        'notice_type': notice_type,
    }
