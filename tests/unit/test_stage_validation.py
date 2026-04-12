from app.proposals.stage_validation import run_stage_validation, validate_stage_outputs


def test_validate_stage_outputs_accepts_expected_shape():
    errors = validate_stage_outputs([
        {
            'name': 'go_bid',
            'package_type': 'full_proposal',
            'docx_generated': True,
            'headings_present': [
                'Executive Summary', 'Technical Approach', 'Management Approach',
                'Staffing / Key Personnel', 'Past Performance', 'Pricing Assumptions', 'Submission Email Draft',
            ],
            'placeholder_present': False,
            'table_fields': ['Notice ID', 'Notice Type', 'Package Type'],
        },
        {
            'name': 'go_capture',
            'package_type': 'capture_response',
            'docx_generated': True,
            'headings_present': [
                'Capture Response Package', 'Sources Sought / RFI Response', 'Capture Positioning Summary',
                'Relevant Experience', 'Compliance Bullets', 'Capability Statement Email', 'Teaming Outreach', 'Submission Email Draft',
            ],
            'placeholder_present': False,
            'table_fields': ['Notice ID', 'Notice Type', 'Package Type'],
        },
        {
            'name': 'watch',
            'package_type': 'opportunity_light',
            'docx_generated': True,
            'headings_present': ['Capability Statement Email', 'Interest Notice', 'Teaming Outreach', 'Capability Summary'],
            'placeholder_present': True,
            'table_fields': ['Notice ID', 'Notice Type', 'Package Type'],
        },
        {
            'name': 'go_intel',
            'package_type': 'intel_only',
            'docx_generated': False,
            'headings_present': [],
        },
    ])

    assert errors == []



def test_run_stage_validation_generates_report_and_passes(tmp_path):
    report = run_stage_validation(str(tmp_path), output_dir=str(tmp_path / 'validation'))

    assert report['ok'] is True
    assert report['errors'] == []
    assert report['report_path'].endswith('stage_validation_report.json')
    assert len(report['results']) == 4
    assert any(item['name'] == 'watch' and item['placeholder_present'] is True for item in report['results'])
    assert any(item['name'] == 'go_intel' and item['docx_generated'] is False for item in report['results'])
