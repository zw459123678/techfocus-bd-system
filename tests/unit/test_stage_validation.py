import pytest

from app.proposals.stage_validation import run_stage_validation, validate_stage_outputs


@pytest.fixture(autouse=True)
def _disable_ai_template_calls(monkeypatch):
    monkeypatch.setattr("app.proposals.template_payload_builder.generate_field_json", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("disabled in unit test")))


def test_validate_stage_outputs_accepts_expected_shape():
    errors = validate_stage_outputs([
        {
            'name': 'go_bid',
            'package_type': 'full_proposal',
            'docx_generated': True,
            'headings_present': [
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
            'table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
        },
        {
            'name': 'go_capture',
            'package_type': 'capture_response',
            'docx_generated': True,
            'headings_present': [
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
            'table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
        },
        {
            'name': 'watch',
            'package_type': 'opportunity_light',
            'docx_generated': True,
            'headings_present': [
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
            'table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
        },
        {
            'name': 'go_intel',
            'package_type': 'intel_only',
            'docx_generated': True,
            'headings_present': [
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
            'table_fields': ['Company', 'CAGE', 'UEI', 'Primary Contact', 'Organization'],
        },
    ])

    assert errors == []



def test_run_stage_validation_generates_report_and_passes(tmp_path):
    report = run_stage_validation(str(tmp_path), output_dir=str(tmp_path / 'validation'))

    assert report['ok'] is True
    assert report['errors'] == []
    assert report['report_path'].endswith('stage_validation_report.json')
    assert len(report['results']) == 4
    assert any(item['name'] == 'watch' and item['placeholder_present'] is False for item in report['results'])
    assert any(item['name'] == 'go_intel' and item['docx_generated'] is True for item in report['results'])
