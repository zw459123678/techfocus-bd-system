from pathlib import Path

import pytest
from app.common.type_models.rules import ClassificationResult
from app.pipeline.pipeline_helpers import generate_docs_and_package


class _DummyScore(dict):
    pass


WATCH_DOCS = {
    'capability_statement_email': 'Watch email draft',
}

INTEL_DOCS = {
    'internal_capture_summary': 'Internal only summary',
}


@pytest.fixture(autouse=True)
def _disable_ai_template_calls(monkeypatch):
    monkeypatch.setattr('app.proposals.template_payload_builder.generate_field_json', lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('disabled in unit test')))


def test_generate_docs_and_package_builds_docx_for_watch_opportunity(tmp_path: Path, monkeypatch):
    monkeypatch.setattr('app.pipeline.pipeline_helpers.generate_go_docs', lambda opportunity, ai_score, **kwargs: dict(WATCH_DOCS))
    monkeypatch.setattr('app.pipeline.pipeline_helpers.write_generated_docs', lambda base_dir, docs: [])
    docs, written_docs, submission_package, proposal_docx_path = generate_docs_and_package(
        repo_root=str(tmp_path),
        target_dir=str(tmp_path / 'target'),
        notice_id='WATCH-1',
        title='Watch Stage Opportunity',
        agency='FAA',
        subagency='AIO',
        office='Acquisition',
        naics_code='541519',
        set_aside='WOSB',
        deadline='2026-04-01',
        url='https://sam.gov/opp/watch-1/view',
        description='Sources sought for AI engineering support.',
        classification=ClassificationResult(
            go_type='WATCH',
            tier='OPPORTUNITY',
            effort_level='low',
            workflow_status='QUALIFIED',
            classification_basis={'notice_type': 'sources_sought'},
        ),
        recommendation='WATCH',
        score=_DummyScore(win_probability='Medium', risks=[], missing_capabilities=[]),
        ai_reason='Promising but early.',
        suggested_next_step='Monitor and position.',
        requirements={'response_type': 'capability statement'},
        folder_name='WATCH-1_folder',
    )

    assert submission_package.package_type == 'opportunity_light'
    assert proposal_docx_path is not None
    assert proposal_docx_path.endswith('_opportunity_light.docx')



def test_generate_docs_and_package_builds_docx_for_go_intel(tmp_path: Path, monkeypatch):
    monkeypatch.setattr('app.pipeline.pipeline_helpers.generate_go_docs', lambda opportunity, ai_score, **kwargs: dict(INTEL_DOCS))
    monkeypatch.setattr('app.pipeline.pipeline_helpers.write_generated_docs', lambda base_dir, docs: [])
    docs, written_docs, submission_package, proposal_docx_path = generate_docs_and_package(
        repo_root=str(tmp_path),
        target_dir=str(tmp_path / 'target'),
        notice_id='INTEL-1',
        title='Intel Stage Opportunity',
        agency='DHS',
        subagency='CISA',
        office='Mission Office',
        naics_code='541611',
        set_aside='',
        deadline='',
        url='https://sam.gov/opp/intel-1/view',
        description='Past due market research notice retained for internal capture analysis.',
        classification=ClassificationResult(
            go_type='GO_INTEL',
            tier='OPPORTUNITY',
            effort_level='low',
            workflow_status='QUALIFIED',
            classification_basis={'notice_type': 'market_research'},
        ),
        recommendation='NO-GO',
        score=_DummyScore(win_probability='Low', risks=[], missing_capabilities=[]),
        ai_reason='Internal tracking only.',
        suggested_next_step='Archive for capture reference.',
        requirements={},
        folder_name='INTEL-1_folder',
    )

    assert submission_package.package_type == 'intel_only'
    assert proposal_docx_path is not None
    assert proposal_docx_path.endswith('_intel_only.docx')
    assert any(path.endswith('.docx') for path in submission_package.written_files)
