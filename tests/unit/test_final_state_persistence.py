from pathlib import Path

from app.common.type_models.pipeline import WorkflowStateResult
from app.opportunity.final_state_persistence import persist_final_opportunity_state, write_final_opportunity_json


class RecordingCur:
    def __init__(self):
        self.calls = []

    def execute(self, query, params):
        self.calls.append((query, params))


def test_persist_final_opportunity_state_updates_record(monkeypatch):
    monkeypatch.setattr(
        'app.opportunity.final_state_persistence.derive_workflow_state',
        lambda classification, submission_package, recommendation: WorkflowStateResult(
            proposal_status='draft_generated',
            submission_mode=None,
            submission_status='not_submitted',
            workflow_status='QUALIFIED',
        ),
    )
    monkeypatch.setattr(
        'app.opportunity.final_state_persistence.persist_workflow_state',
        lambda cur, notice_id, content_hash, recommendation, run_id, classification, derived_state, existing_workflow_status: 'QUALIFIED',
    )

    cur = RecordingCur()
    opportunity = {
        'attachments': [],
        'links': {},
        'parsed_requirements': {},
        'workflow': {},
        'source_status': 'active',
        'pipeline_status': 'qualified',
        'raw_description': 'raw',
        'normalized_description': 'normalized',
        'solicitation_number': 'sol-1',
        'source_record_id': 'src-1',
        'opportunity_id': 'opp-1',
        'psc': ['R425'],
    }

    updated = persist_final_opportunity_state(cur, 'notice-1', opportunity, {'go_type': 'GO_BID'}, {}, 'GO', 'hash', 'run-1', 'DISCOVERED')
    assert updated.workflow.workflow_status == 'QUALIFIED'
    assert len(cur.calls) == 1
    assert cur.calls[0][1][-1] == 'notice-1'


def test_persist_final_opportunity_state_preserves_existing_status_when_artifacts_reused(monkeypatch):
    monkeypatch.setattr(
        'app.opportunity.final_state_persistence.derive_workflow_state',
        lambda classification, submission_package, recommendation: WorkflowStateResult(
            proposal_status='draft_generated',
            submission_mode=None,
            submission_status='not_submitted',
            workflow_status='UNDER_REVIEW',
        ),
    )
    monkeypatch.setattr(
        'app.opportunity.final_state_persistence.persist_workflow_state',
        lambda cur, notice_id, content_hash, recommendation, run_id, classification, derived_state, existing_workflow_status: derived_state.workflow_status,
    )

    cur = RecordingCur()
    opportunity = {
        'attachments': [],
        'links': {},
        'parsed_requirements': {},
        'workflow': {},
        'source_status': 'active',
        'pipeline_status': 'qualified',
        'raw_description': 'raw',
        'normalized_description': 'normalized',
        'solicitation_number': 'sol-1',
        'source_record_id': 'src-1',
        'opportunity_id': 'opp-1',
        'psc': ['R425'],
    }

    updated = persist_final_opportunity_state(
        cur,
        'notice-1',
        opportunity,
        {'go_type': 'GO_BID'},
        None,
        'GO',
        'hash',
        'run-1',
        'UNDER_REVIEW',
        existing_proposal_status='package_ready',
        existing_submission_status='not_submitted',
        artifacts_reused=True,
    )

    assert updated.workflow.proposal_status == 'package_ready'
    assert updated.workflow.workflow_status == 'UNDER_REVIEW'


def test_write_final_opportunity_json_outputs_file(tmp_path: Path):
    write_final_opportunity_json(str(tmp_path), {'title': 'Final'})
    assert 'Final' in (tmp_path / 'opportunity.json').read_text(encoding='utf-8')
