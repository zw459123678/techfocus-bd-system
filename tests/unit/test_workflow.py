from app.types import SubmissionPackageResult
from app.workflow import build_submission_email, run_validation_checks


def test_submission_package_result_as_dict_round_trip():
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
    ).as_dict()

    assert payload['package_type'] == 'fast_bid'
    assert payload['compliance_matrix_path'] == 'matrix.xlsx'


def test_build_submission_email_changes_subject_for_capture():
    subject, body = build_submission_email(
        {'notice_id': 'N-1', 'title': 'AI Opportunity'},
        {'go_type': 'GO_CAPTURE'},
        {'capability_summary': 'Summary'},
    )
    assert 'Capability Response' in subject
    assert 'AI Opportunity' in body


def test_run_validation_checks_flags_missing_title_as_error():
    result = run_validation_checks(
        {'agency': 'Air Force', 'url': 'https://example.com', 'notice_id': 'N-1'},
        {'go_type': 'GO_BID'},
        {},
        review_policy={'policy': 'light', 'review_depth': 'light', 'required_sections': []},
    )
    assert result['ok'] is False
    assert 'Opportunity title missing.' in result['errors']
