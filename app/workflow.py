import json
import os
from datetime import datetime
from typing import Dict, List, Tuple

from openpyxl import Workbook

from app.artifact_manifest import build_artifact_manifest, write_manifest
from app.compliance_mapper import build_compliance_matrix
from app.review_policy import determine_review_policy, find_missing_review_sections
from app.proposal_strategy_router import route_proposal_strategy
from app.types import SubmissionPackageResult


SUBMISSION_ROOT = os.path.join('outputs', 'submissions')


COMPANY_FACTS = {
    'company_name': 'TechFocus LLC',
    'president': 'Lijuan Wang',
    'email': 'maidong1024@gmail.com',
    'certifications': ['8(a)', 'WOSB'],
}


def select_output_mode(classification: Dict[str, str]) -> Dict[str, str]:
    return route_proposal_strategy(classification)


def build_submission_email(opportunity: Dict, classification: Dict, docs: Dict[str, str]) -> Tuple[str, str]:
    solicitation_number = opportunity.get('notice_id') or opportunity.get('solicitation_number') or 'Unknown'
    title = opportunity.get('title', '')
    go_type = classification.get('go_type', '')
    if go_type == 'GO_CAPTURE':
        subject = f"Capability Response to {solicitation_number} – TechFocus LLC"
    else:
        subject = f"Response to {solicitation_number} – TechFocus LLC"

    lines = [
        'Hello,',
        '',
        f"Attached please find TechFocus LLC's response to {title}.",
        f"TechFocus LLC is an SBA 8(a) and WOSB federal contractor with capabilities in AI, cybersecurity, data engineering, cloud modernization, and systems engineering.",
        '',
        'Included:',
    ]

    for key in sorted(docs.keys()):
        lines.append(f"- {key}")

    lines.extend([
        '',
        'Please let us know if any additional information is needed.',
        '',
        f"Best regards,",
        COMPANY_FACTS['president'],
        'President, TechFocus LLC',
        COMPANY_FACTS['email'],
    ])
    return subject, '\n'.join(lines)


def run_validation_checks(opportunity: Dict, classification: Dict, docs: Dict[str, str], review_policy: Dict = None) -> Dict:
    errors: List[str] = []
    warnings: List[str] = []

    if not opportunity.get('deadline') and classification.get('go_type') == 'GO_BID':
        warnings.append('Missing due date for GO_BID opportunity.')
    if not opportunity.get('agency'):
        warnings.append('Agency missing.')
    if not opportunity.get('title'):
        errors.append('Opportunity title missing.')
    if not opportunity.get('url'):
        warnings.append('Opportunity URL missing.')
    if not opportunity.get('notice_id'):
        warnings.append('Solicitation / notice identifier missing.')

    package_type = select_output_mode(classification)['package_type']
    review_policy = review_policy or determine_review_policy(classification, package_type)

    for doc_name in review_policy.get('required_sections', []):
        if not docs.get(doc_name):
            warnings.append(f'Missing expected artifact: {doc_name}')

    for section in find_missing_review_sections(review_policy, docs):
        if f'Missing expected artifact: {section}' not in warnings:
            warnings.append(f'Missing expected artifact: {section}')

    ok = len(errors) == 0
    return {
        'ok': ok,
        'errors': errors,
        'warnings': warnings,
        'review_policy': review_policy.get('policy', 'none'),
        'review_depth': review_policy.get('review_depth', 'none'),
        'validated_at': datetime.utcnow().isoformat() + 'Z',
    }


def _normalize_text(value) -> str:
    if value is None:
        return ''
    if isinstance(value, list):
        return '\n'.join(str(item).strip() for item in value if item is not None).strip()
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, indent=2).strip()
    return str(value).strip()


def _write_text(path: str, text: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(_normalize_text(text) + '\n')


def _write_json(path: str, payload: Dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _write_compliance_matrix_xlsx(path: str, compliance_rows: List[Dict]):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Compliance Matrix'
    ws.append(['Requirement ID', 'Category', 'Mandatory', 'Response Status', 'Response Location', 'Confidence', 'Source Text'])
    for row in compliance_rows:
        ws.append([
            row.get('requirement_id', ''),
            row.get('category', ''),
            'yes' if row.get('mandatory') else 'no',
            row.get('response_status', ''),
            row.get('response_location', ''),
            row.get('confidence', ''),
            row.get('source_text', ''),
        ])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb.save(path)


def assemble_submission_package(repo_root: str, opportunity: Dict, classification: Dict, docs: Dict[str, str], requirements: Dict = None) -> Dict:
    notice_id = opportunity.get('notice_id') or 'unknown_notice'
    base_dir = os.path.join(repo_root, SUBMISSION_ROOT, notice_id)
    os.makedirs(base_dir, exist_ok=True)

    package_meta = select_output_mode(classification)
    review_policy = determine_review_policy(classification, package_meta['package_type'])
    subject, email_body = build_submission_email(opportunity, classification, docs)
    docs = dict(docs)
    docs['submission_email'] = f"Subject: {subject}\n\n{email_body}"

    written_files = []
    order_map = []

    if package_meta['package_type'] == 'full_proposal':
        order_map = [
            ('01_executive_summary.md', docs.get('executive_summary') or docs.get('capability_summary', '')),
            ('02_technical_response.md', docs.get('technical_approach', '')),
            ('03_management_approach.md', docs.get('management_approach', '')),
            ('04_staffing_plan.md', docs.get('staffing_plan', '')),
            ('05_past_performance.md', docs.get('past_performance', '')),
            ('06_pricing_assumptions.md', docs.get('pricing_assumptions', '')),
            ('07_submission_email.txt', docs.get('submission_email', '')),
        ]
    elif package_meta['package_type'] == 'fast_bid':
        order_map = [
            ('01_capability_summary.md', docs.get('capability_summary', '')),
            ('02_technical_response.md', docs.get('technical_response', docs.get('sources_sought_draft', ''))),
            ('03_compliance_bullets.md', docs.get('compliance_bullets', '')),
            ('07_submission_email.txt', docs.get('submission_email', '')),
        ]
    elif package_meta['package_type'] == 'capture_response':
        order_map = [
            ('01_sources_sought_response.md', docs.get('sources_sought_draft', '')),
            ('02_capability_summary.md', docs.get('capability_summary', '')),
            ('03_relevant_experience.md', docs.get('relevant_experience', docs.get('past_performance', ''))),
            ('04_compliance_bullets.md', docs.get('compliance_bullets', '')),
            ('07_submission_email.txt', docs.get('submission_email', '')),
        ]
    elif package_meta['package_type'] == 'opportunity_light':
        order_map = [
            ('01_capability_statement_email.md', docs.get('capability_statement_email', '')),
            ('02_interest_notice.md', docs.get('interest_notice', '')),
            ('03_teaming_outreach.md', docs.get('teaming_outreach', '')),
        ]
    elif package_meta['package_type'] == 'intel_only':
        order_map = [
            ('01_internal_capture_summary.md', docs.get('internal_capture_summary', '')),
            ('02_interest_notice.md', docs.get('interest_notice', '')),
        ]

    for filename, content in order_map:
        if content:
            path = os.path.join(base_dir, filename)
            _write_text(path, content)
            written_files.append(path)

    compliance_rows = build_compliance_matrix(requirements or {}, docs, classification)
    compliance_path = os.path.join(base_dir, '05_compliance_matrix.xlsx')
    _write_compliance_matrix_xlsx(compliance_path, compliance_rows)
    written_files.append(compliance_path)

    validation = run_validation_checks(opportunity, classification, docs, review_policy)
    checklist_path = os.path.join(base_dir, 'submission_checklist.json')
    metadata_path = os.path.join(base_dir, 'metadata.json')
    manifest_path = os.path.join(base_dir, 'artifact_manifest.json')
    _write_json(checklist_path, validation)
    _write_json(metadata_path, {
        'opportunity_id': notice_id,
        'package_type': package_meta['package_type'],
        'classification': classification,
        'requirements': requirements or {},
        'compliance_row_count': len(compliance_rows),
        'written_files': written_files,
        'email_subject': subject,
        'created_at': datetime.utcnow().isoformat() + 'Z',
    })
    write_manifest(
        manifest_path,
        build_artifact_manifest(
            opportunity,
            classification,
            package_meta['package_type'],
            requirements or {},
            written_files,
            subject,
            review_policy,
        )
    )

    return {
        'base_dir': base_dir,
        'package_type': package_meta['package_type'],
        'review_policy': review_policy,
        'email_subject': subject,
        'email_body': email_body,
        'validation': validation,
        'written_files': written_files,
        'metadata_path': metadata_path,
        'checklist_path': checklist_path,
        'manifest_path': manifest_path,
        'compliance_matrix_path': compliance_path,
    }
