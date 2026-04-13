from app.common.type_models.proposals import SubmissionPackageResult
from app.common.type_models.rules import ClassificationResult
from app.common.type_models.serialization import to_serializable
from app.proposals.proposal_strategy_router import route_proposal_strategy
from app.workflow.workflow import assemble_submission_package, build_submission_email, run_validation_checks


def test_submission_package_result_serializes_round_trip():
    payload = SubmissionPackageResult(
        base_dir='outputs/submissions/notice-1',
        package_type='fast_bid',
        review_policy={'policy': 'light'},
        email_subject='Subject',
        email_body='Body',
        validation={'ok': True},
        written_files=['a.md'],
        metadata_path='meta.json',
        checklist_path='check.json',
        manifest_path='manifest.json',
        compliance_matrix_path='matrix.xlsx',
    )

    serialized = to_serializable(payload)
    assert serialized['package_type'] == 'fast_bid'
    assert serialized['compliance_matrix_path'] == 'matrix.xlsx'
    assert serialized['proposal_docx_path'] is None


def test_build_submission_email_changes_subject_for_capture():
    subject, body = build_submission_email(
        {'notice_id': 'N-1', 'title': 'AI Opportunity'},
        ClassificationResult.from_dict({'go_type': 'GO_CAPTURE'}),
        {'capability_summary': 'Summary'},
    )
    assert 'Capability Response' in subject
    assert 'AI Opportunity' in body


def test_run_validation_checks_flags_missing_title_as_error():
    result = run_validation_checks(
        {'agency': 'Air Force', 'url': 'https://example.com', 'notice_id': 'N-1'},
        ClassificationResult.from_dict({'go_type': 'GO_BID'}),
        {},
        review_policy={'policy': 'light', 'review_depth': 'light', 'required_sections': []},
    )
    assert result['ok'] is False
    assert 'Opportunity title missing.' in result['errors']


def test_go_capture_routes_to_capture_response_package():
    strategy = route_proposal_strategy(ClassificationResult.from_dict({'go_type': 'GO_CAPTURE', 'tier': 'OPPORTUNITY'}))
    assert strategy['package_type'] == 'capture_response'
    assert 'capture_response_package' in strategy['artifacts']


def test_assemble_submission_package_includes_capture_modules(tmp_path):
    result = assemble_submission_package(
        str(tmp_path),
        {'notice_id': 'N-2', 'title': 'Capture Opportunity', 'agency': 'Navy', 'url': 'https://sam.gov/opp/2/view'},
        ClassificationResult.from_dict({'go_type': 'GO_CAPTURE', 'tier': 'OPPORTUNITY'}),
        {
            'capture_response_package': 'Integrated capture response',
            'sources_sought_draft': 'Draft response',
            'capability_summary': 'Capability summary',
            'relevant_experience': 'Relevant experience',
            'compliance_bullets': 'Compliance bullets',
            'capability_statement_email': 'Capability email',
            'teaming_outreach': 'Teaming outreach',
        },
        {'requirement_lines': ['shall provide support']},
    )

    written = '\n'.join(result.written_files)
    assert '01_capture_response_package.md' in written
    assert '06_capability_statement_email.md' in written
    assert '07_teaming_outreach.md' in written
