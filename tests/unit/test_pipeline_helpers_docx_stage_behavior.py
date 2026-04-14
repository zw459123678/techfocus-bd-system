from pathlib import Path

import pytest
from app.common.type_models.rules import ClassificationResult
from app.pipeline.pipeline_helpers import generate_docs_and_package


class _DummyScore(dict):
    pass


CAPTURE_DOCS = {
    'capture_response_package': 'Capture package',
    'sources_sought_draft': 'Sources sought draft',
    'capability_summary': 'Capture summary',
    'relevant_experience': 'Relevant experience',
    'compliance_bullets': '- compliant',
    'capability_statement_email': 'Capability email draft',
    'teaming_outreach': 'Teaming outreach draft',
    'submission_email': 'Submission email',
}


@pytest.fixture(autouse=True)
def _disable_ai_template_calls(monkeypatch):
    monkeypatch.setattr('app.proposals.template_ai_sections.generate_field_json', lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('disabled in unit test')))


def test_generate_docs_and_package_builds_docx_for_capture_opportunity(tmp_path: Path, monkeypatch):
    monkeypatch.setattr('app.pipeline.pipeline_helpers.generate_go_docs', lambda opportunity, ai_score, **kwargs: dict(CAPTURE_DOCS))
    monkeypatch.setattr('app.pipeline.pipeline_helpers.write_generated_docs', lambda base_dir, docs: [])
    docs, written_docs, submission_package, proposal_docx_path = generate_docs_and_package(
        repo_root=str(tmp_path),
        target_dir=str(tmp_path / 'target'),
        notice_id='CAP-1',
        title='Capture Stage Opportunity',
        agency='FAA',
        subagency='AIO',
        office='Acquisition',
        naics_code='541519',
        set_aside='WOSB',
        deadline='2026-04-01',
        url='https://sam.gov/opp/cap-1/view',
        description='Sources sought for AI engineering support.',
        classification=ClassificationResult(
            go_type='GO_CAPTURE',
            tier='OPPORTUNITY',
            effort_level='low',
            workflow_status='QUALIFIED',
            classification_basis={'notice_type': 'sources_sought'},
        ),
        recommendation='GO',
        score=_DummyScore(win_probability='Medium', risks=[], missing_capabilities=[]),
        ai_reason='Strong wedge and fit.',
        suggested_next_step='Prepare capture response.',
        requirements={'response_type': 'capability statement'},
        folder_name='CAP-1_folder',
    )

    assert submission_package.package_type == 'capture_response'
    assert proposal_docx_path is not None
    assert proposal_docx_path.endswith('_Capability_Response.docx')
    assert any(path.endswith('.docx') for path in submission_package.written_files)
