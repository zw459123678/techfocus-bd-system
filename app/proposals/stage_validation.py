import json
import os
from pathlib import Path
from typing import Dict, List, Optional

from docx import Document

import app.pipeline.pipeline_helpers as pipeline_helpers
from app.common.type_models.proposals import ensure_submission_package_result
from app.common.type_models.rules import ClassificationResult
from app.pipeline.pipeline_helpers import generate_docs_and_package


STAGE_VALIDATION_SAMPLES: List[Dict] = [
    {
        'name': 'go_bid',
        'notice_id': 'VAL-GOBID-001',
        'classification': {'go_type': 'GO_BID', 'tier': 'MUST_BID', 'classification_basis': {'notice_type': 'solicitation'}},
        'recommendation': 'GO',
        'requirements': {'response_type': 'technical proposal', 'clearance_required': 'public trust', 'contract_type': 'IDIQ'},
        'docs': {
            'executive_summary': 'Formal summary paragraph',
            'technical_approach': 'Technical approach details',
            'management_approach': 'Management approach details',
            'staffing_plan': 'Staffing details',
            'past_performance': 'Past performance details',
            'pricing_assumptions': 'Pricing assumptions',
            'submission_email': 'Submission note',
            'compliance_bullets': '• compliant with core requirements',
            'capability_summary': 'Capability backup summary',
        },
    },
    {
        'name': 'go_capture',
        'notice_id': 'VAL-GOCAP-001',
        'classification': {'go_type': 'GO_CAPTURE', 'tier': 'OPPORTUNITY', 'classification_basis': {'notice_type': 'sources_sought'}},
        'recommendation': 'GO',
        'requirements': {'response_type': 'capability statement', 'clearance_required': 'secret', 'contract_type': 'BPA'},
        'docs': {
            'capture_response_package': 'Integrated capture package',
            'capability_summary': 'Capture positioning summary',
            'sources_sought_draft': 'Response body',
            'relevant_experience': 'Relevant experience',
            'compliance_bullets': '- compliant',
            'capability_statement_email': 'Capability email',
            'teaming_outreach': 'Teaming outreach',
            'submission_email': 'Response email',
        },
    },
    {
        'name': 'watch',
        'notice_id': 'VAL-WATCH-001',
        'classification': {'go_type': 'WATCH', 'tier': 'OPPORTUNITY', 'classification_basis': {'notice_type': 'sources_sought'}},
        'recommendation': 'WATCH',
        'requirements': {'response_type': 'capability statement'},
        'docs': {
            'capability_statement_email': 'Short outreach note',
        },
    },
    {
        'name': 'go_intel',
        'notice_id': 'VAL-INTEL-001',
        'classification': {'go_type': 'GO_INTEL', 'tier': 'OPPORTUNITY', 'classification_basis': {'notice_type': 'market_research'}},
        'recommendation': 'NO-GO',
        'requirements': {},
        'docs': {
            'internal_capture_summary': 'Internal summary only',
        },
    },
]


EXPECTED_BY_STAGE = {
    'go_bid': {
        'package_type': 'full_proposal',
        'docx_generated': True,
        'required_headings': [
            'Executive Summary',
            '1. Technical Capability',
            '2. Proposed Key Personnel',
            '3. Past Performance and Relevant Experience',
            '4. Teaming Strategy',
            '5. Key Differentiators',
            '6. Market Capacity Confirmation',
            '7. Points of Contact and Closing',
            'Submitted to',
        ],
        'placeholder_present': False,
        'required_table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
    },
    'go_capture': {
        'package_type': 'capture_response',
        'docx_generated': True,
        'required_headings': [
            'Executive Summary',
            '1. Technical Capability',
            '2. Proposed Key Personnel',
            '3. Past Performance and Relevant Experience',
            '4. Teaming Strategy',
            '5. Key Differentiators',
            '6. Market Capacity Confirmation',
            '7. Points of Contact and Closing',
            'Submitted to',
        ],
        'placeholder_present': False,
        'required_table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
    },
    'watch': {
        'package_type': 'opportunity_light',
        'docx_generated': True,
        'required_headings': [
            'Executive Summary',
            '1. Technical Capability',
            '2. Proposed Key Personnel',
            '3. Past Performance and Relevant Experience',
            '4. Teaming Strategy',
            '5. Key Differentiators',
            '6. Market Capacity Confirmation',
            '7. Points of Contact and Closing',
            'Submitted to',
        ],
        'placeholder_present': False,
        'required_table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
    },
    'go_intel': {
        'package_type': 'intel_only',
        'docx_generated': True,
        'required_headings': [
            'Executive Summary',
            '1. Technical Capability',
            '2. Proposed Key Personnel',
            '3. Past Performance and Relevant Experience',
            '4. Teaming Strategy',
            '5. Key Differentiators',
            '6. Market Capacity Confirmation',
            '7. Points of Contact and Closing',
            'Submitted to',
        ],
        'placeholder_present': False,
        'required_table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
    },
}


def _extract_docx_details(docx_path: str) -> Dict:
    document = Document(docx_path)
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    table_fields = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    return {
        'headings_present': [
            heading for heading in [
                'Executive Summary', 'Technical Approach', 'Management Approach', 'Staffing / Key Personnel',
                'Past Performance', 'Pricing Assumptions', 'Submission Email Draft',
                'Capture Response Package', 'Sources Sought / RFI Response', 'Capture Positioning Summary',
                'Relevant Experience', 'Compliance Bullets', 'Capability Statement Email', 'Teaming Outreach',
                'Interest Notice', 'Capability Summary', 'Internal Capture Summary',
                '1. Technical Capability', '2. Proposed Key Personnel',
                '3. Past Performance and Relevant Experience', '4. Teaming Strategy',
                '5. Key Differentiators', '6. Market Capacity Confirmation', '7. Points of Contact and Closing',
                'Submitted to',
            ] if heading in paragraphs
        ],
        'placeholder_present': any(text in paragraphs for text in ['Pending manual completion.', 'Not generated yet.', 'TBD.']),
        'table_fields': table_fields,
    }


def validate_stage_outputs(results: List[Dict]) -> List[str]:
    errors: List[str] = []
    by_name = {item['name']: item for item in results}
    for stage_name, expected in EXPECTED_BY_STAGE.items():
        item = by_name.get(stage_name)
        if not item:
            errors.append(f'Missing validation result for stage: {stage_name}')
            continue
        if item.get('package_type') != expected['package_type']:
            errors.append(f"{stage_name}: expected package_type={expected['package_type']}, got {item.get('package_type')}")
        if bool(item.get('docx_generated')) != bool(expected['docx_generated']):
            errors.append(f"{stage_name}: expected docx_generated={expected['docx_generated']}, got {item.get('docx_generated')}")
        for heading in expected.get('required_headings', []):
            if heading not in item.get('headings_present', []):
                errors.append(f'{stage_name}: missing expected heading: {heading}')
        if 'placeholder_present' in expected and item.get('placeholder_present') != expected['placeholder_present']:
            errors.append(
                f"{stage_name}: expected placeholder_present={expected['placeholder_present']}, got {item.get('placeholder_present')}"
            )
        if item.get('docx_generated'):
            required_table_fields = expected.get('required_table_fields', ['Notice ID', 'Notice Type', 'Package Type'])
            for field in required_table_fields:
                if not any(field in str(cell_text) for cell_text in item.get('table_fields', [])):
                    errors.append(f'{stage_name}: metadata table missing field: {field}')
    return errors


def run_stage_validation(repo_root: str, output_dir: Optional[str] = None) -> Dict:
    repo_root_path = Path(repo_root)
    validation_root = Path(output_dir) if output_dir else repo_root_path / 'tmp' / 'tmp_stage_validation'
    validation_root.mkdir(parents=True, exist_ok=True)

    results: List[Dict] = []
    original_generate_go_docs = pipeline_helpers.generate_go_docs
    original_write_generated_docs = pipeline_helpers.write_generated_docs
    pipeline_helpers.write_generated_docs = lambda base_dir, docs: []

    try:
        for sample in STAGE_VALIDATION_SAMPLES:
            pipeline_helpers.generate_go_docs = lambda opportunity, ai_score, docs=sample['docs'], **kwargs: dict(docs)
            target_dir = validation_root / sample['name']
            target_dir.mkdir(parents=True, exist_ok=True)
            _, _, submission_package, proposal_docx_path = generate_docs_and_package(
                repo_root=str(validation_root),
                target_dir=str(target_dir),
                notice_id=sample['notice_id'],
                title=f"Validation {sample['name']}",
                agency='Validation Agency',
                subagency='Validation Subagency',
                office='Validation Office',
                naics_code='541519',
                set_aside='WOSB',
                deadline='2026-04-15',
                url=f"https://sam.gov/opp/{sample['notice_id']}/view",
                description='Validation sample opportunity for docx stage checking.',
                classification=ClassificationResult.from_dict(sample['classification']),
                recommendation=sample['recommendation'],
                score={'win_probability': 'Medium', 'risks': [], 'missing_capabilities': []},
                ai_reason='Validation run',
                suggested_next_step='Validate output',
                requirements=sample['requirements'],
                folder_name=f"{sample['notice_id']}_folder",
            )
            submission_package = ensure_submission_package_result(submission_package)
            record = {
                'name': sample['name'],
                'package_type': submission_package.package_type,
                'docx_generated': bool(proposal_docx_path and os.path.exists(proposal_docx_path)),
                'docx_path': proposal_docx_path,
                'written_files': [os.path.basename(path) for path in submission_package.written_files],
            }
            if record['docx_generated']:
                record.update(_extract_docx_details(str(proposal_docx_path)))
            results.append(record)
    finally:
        pipeline_helpers.generate_go_docs = original_generate_go_docs
        pipeline_helpers.write_generated_docs = original_write_generated_docs

    errors = validate_stage_outputs(results)
    report = {
        'output_dir': str(validation_root),
        'results': results,
        'errors': errors,
        'ok': not errors,
    }
    report_path = validation_root / 'stage_validation_report.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    report['report_path'] = str(report_path)
    return report
