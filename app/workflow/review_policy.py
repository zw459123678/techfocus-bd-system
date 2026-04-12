from typing import Dict, List

from app.common.types import coerce_classification_result


def determine_review_policy(classification: Dict, package_type: str = '') -> Dict:
    classification = coerce_classification_result(classification)
    go_type = classification.go_type
    tier = classification.tier

    if tier == 'MUST_BID' or package_type == 'full_proposal':
        return {
            'policy': 'full_review',
            'required_sections': [
                'executive_summary', 'technical_approach', 'management_approach',
                'staffing_plan', 'past_performance', 'submission_email'
            ],
            'review_depth': 'high',
        }
    if go_type == 'GO_CAPTURE' or package_type == 'capture_response':
        return {
            'policy': 'partial_review',
            'required_sections': ['sources_sought_draft', 'capability_summary', 'submission_email'],
            'review_depth': 'medium',
        }
    if tier == 'FAST_BID' or package_type == 'fast_bid':
        return {
            'policy': 'partial_review',
            'required_sections': ['capability_summary', 'technical_response', 'submission_email'],
            'review_depth': 'medium',
        }
    if package_type == 'opportunity_light' or tier == 'OPPORTUNITY':
        return {
            'policy': 'light_review',
            'required_sections': ['capability_statement_email', 'interest_notice'],
            'review_depth': 'low',
        }
    if go_type == 'GO_INTEL':
        return {
            'policy': 'light_review',
            'required_sections': ['internal_capture_summary'],
            'review_depth': 'low',
        }
    return {
        'policy': 'none',
        'required_sections': [],
        'review_depth': 'none',
    }


def find_missing_review_sections(review_policy: Dict, docs: Dict[str, str]) -> List[str]:
    missing = []
    for section in review_policy.get('required_sections', []):
        if not docs.get(section):
            missing.append(section)
    return missing
