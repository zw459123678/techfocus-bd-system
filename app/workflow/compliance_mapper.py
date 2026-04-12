from typing import Dict, List

from app.common.types import coerce_classification_result


def build_compliance_matrix(requirements: Dict, docs: Dict[str, str], classification: Dict) -> List[Dict]:
    classification = coerce_classification_result(classification)
    rows = []
    requirement_lines = requirements.get('requirement_lines', [])
    for idx, line in enumerate(requirement_lines[:20], 1):
        lower = line.lower()
        category = 'general'
        response_location = 'capability_summary'
        if any(token in lower for token in ['technical', 'architecture', 'system', 'integration', 'software']):
            category = 'technical'
            response_location = 'technical_approach' if docs.get('technical_approach') else 'technical_response'
        elif any(token in lower for token in ['management', 'staff', 'program', 'schedule']):
            category = 'management'
            response_location = 'management_approach'
        elif any(token in lower for token in ['submit', 'response', 'email', 'quote']):
            category = 'submission'
            response_location = 'submission_email'

        rows.append({
            'requirement_id': f'REQ-{idx:03d}',
            'source_text': line,
            'category': category,
            'mandatory': True,
            'response_status': 'covered' if docs.get(response_location) else 'pending',
            'response_location': response_location,
            'confidence': requirements.get('requirement_parse_confidence', 0.0),
            'go_type': classification.go_type,
        })

    if not rows:
        rows.append({
            'requirement_id': 'REQ-001',
            'source_text': 'No explicit requirements parsed; manual review required.',
            'category': 'general',
            'mandatory': True,
            'response_status': 'pending',
            'response_location': 'manual_review',
            'confidence': requirements.get('requirement_parse_confidence', 0.0),
            'go_type': classification.go_type,
        })
    return rows
