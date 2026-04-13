from typing import Dict, List


SECTION_MANIFEST: Dict[str, List[Dict[str, object]]] = {
    'full_proposal': [
        {
            'filename': '01_executive_summary.md',
            'heading': 'Executive Summary',
            'doc_keys': ['executive_summary', 'capability_summary'],
        },
        {
            'filename': '02_technical_response.md',
            'heading': 'Technical Approach',
            'doc_keys': ['technical_approach'],
        },
        {
            'filename': '03_management_approach.md',
            'heading': 'Management Approach',
            'doc_keys': ['management_approach'],
        },
        {
            'filename': '04_staffing_plan.md',
            'heading': 'Staffing / Key Personnel',
            'doc_keys': ['staffing_plan'],
        },
        {
            'filename': '05_past_performance.md',
            'heading': 'Past Performance',
            'doc_keys': ['past_performance', 'relevant_experience'],
        },
        {
            'filename': '06_pricing_assumptions.md',
            'heading': 'Pricing Assumptions',
            'doc_keys': ['pricing_assumptions'],
        },
        {
            'filename': '07_submission_email.txt',
            'heading': 'Submission Email Draft',
            'doc_keys': ['submission_email'],
        },
    ],
    'fast_bid': [
        {
            'filename': '01_capability_summary.md',
            'heading': 'Capability Summary',
            'doc_keys': ['capability_summary'],
        },
        {
            'filename': '02_technical_response.md',
            'heading': 'Concise Technical Response',
            'doc_keys': ['technical_response', 'technical_approach'],
        },
        {
            'filename': '03_relevant_experience.md',
            'heading': 'Relevant Experience',
            'doc_keys': ['relevant_experience'],
        },
        {
            'filename': '04_compliance_bullets.md',
            'heading': 'Compliance Bullets',
            'doc_keys': ['compliance_bullets'],
        },
        {
            'filename': '05_capture_response_package.md',
            'heading': 'Capture Response Package',
            'doc_keys': ['capture_response_package'],
        },
        {
            'filename': '07_submission_email.txt',
            'heading': 'Submission Email Draft',
            'doc_keys': ['submission_email'],
        },
    ],
    'capture_response': [
        {
            'filename': '01_capture_response_package.md',
            'heading': 'Capture Response Package',
            'doc_keys': ['capture_response_package', 'sources_sought_draft'],
        },
        {
            'filename': '02_sources_sought_response.md',
            'heading': 'Sources Sought / RFI Response',
            'doc_keys': ['sources_sought_draft'],
        },
        {
            'filename': '03_capability_summary.md',
            'heading': 'Capture Positioning Summary',
            'doc_keys': ['capability_summary', 'sources_sought_draft'],
        },
        {
            'filename': '04_relevant_experience.md',
            'heading': 'Relevant Experience',
            'doc_keys': ['relevant_experience', 'past_performance'],
        },
        {
            'filename': '05_compliance_bullets.md',
            'heading': 'Compliance Bullets',
            'doc_keys': ['compliance_bullets'],
        },
        {
            'filename': '06_capability_statement_email.md',
            'heading': 'Capability Statement Email',
            'doc_keys': ['capability_statement_email'],
        },
        {
            'filename': '07_teaming_outreach.md',
            'heading': 'Teaming Outreach',
            'doc_keys': ['teaming_outreach'],
        },
        {
            'filename': '08_submission_email.txt',
            'heading': 'Submission Email Draft',
            'doc_keys': ['submission_email'],
        },
    ],
    'capability_statement': [
        {
            'filename': '01_capability_statement.md',
            'heading': 'Capability Statement',
            'doc_keys': ['capability_statement'],
        },
        {
            'filename': '02_capability_summary.md',
            'heading': 'Capability Summary',
            'doc_keys': ['capability_summary'],
        },
        {
            'filename': '03_relevant_experience.md',
            'heading': 'Relevant Experience',
            'doc_keys': ['relevant_experience'],
        },
        {
            'filename': '04_opportunity_alignment.md',
            'heading': 'Opportunity Alignment',
            'doc_keys': ['sources_sought_draft'],
        },
        {
            'filename': '05_submission_email.txt',
            'heading': 'Submission Email Draft',
            'doc_keys': ['submission_email'],
        },
    ],
    'opportunity_light': [
        {
            'filename': '01_capability_statement_email.md',
            'heading': 'Capability Statement Email',
            'doc_keys': ['capability_statement_email'],
        },
        {
            'filename': '02_interest_notice.md',
            'heading': 'Interest Notice',
            'doc_keys': ['interest_notice'],
        },
        {
            'filename': '03_teaming_outreach.md',
            'heading': 'Teaming Outreach',
            'doc_keys': ['teaming_outreach'],
        },
        {
            'filename': '04_capability_summary.md',
            'heading': 'Capability Summary',
            'doc_keys': ['capability_summary'],
        },
    ],
    'intel_only': [
        {
            'filename': '01_internal_capture_summary.md',
            'heading': 'Internal Capture Summary',
            'doc_keys': ['internal_capture_summary'],
        },
        {
            'filename': '02_interest_notice.md',
            'heading': 'Interest Notice',
            'doc_keys': ['interest_notice'],
        },
    ],
}


DEFAULT_PLACEHOLDER_BY_PACKAGE = {
    'full_proposal': 'Pending manual completion.',
    'fast_bid': 'Pending manual completion.',
    'capture_response': 'Pending manual completion.',
    'capability_statement': 'Pending capability statement content.',
    'opportunity_light': 'Not generated yet.',
    'intel_only': 'TBD.',
}


def get_section_manifest(package_type: str) -> List[Dict[str, object]]:
    manifest = SECTION_MANIFEST.get(package_type)
    if manifest:
        return manifest
    return [
        {
            'filename': '01_archive_note.md',
            'heading': 'Archive Note',
            'doc_keys': ['internal_capture_summary'],
        }
    ]


def _doc_value_to_text(value) -> str:
    if isinstance(value, dict):
        for key in ('content', 'body', 'text'):
            if value.get(key):
                return str(value.get(key))
        return ''
    return str(value or '')


def resolve_section_body(docs: Dict[str, str], section: Dict[str, object]) -> str:
    for key in section.get('doc_keys', []):
        value = docs.get(str(key), '')
        if value:
            return _doc_value_to_text(value)
    return ''


def placeholder_for_package(package_type: str) -> str:
    return DEFAULT_PLACEHOLDER_BY_PACKAGE.get(package_type, 'TBD.')
