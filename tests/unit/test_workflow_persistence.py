from app.common.type_models.pipeline import WorkflowStateResult
from app.common.type_models.rules import ClassificationResult
from app.workflow.workflow_persistence import persist_workflow_state


class RecordingCur:
    def __init__(self, previous_recommendation='GO'):
        self.previous_recommendation = previous_recommendation
        self.calls = []

    def execute(self, query, params=None):
        self.calls.append((query, params))

    def fetchone(self):
        return (self.previous_recommendation,)


def test_persist_workflow_state_preserves_no_go_recommendation_even_if_classification_is_go():
    cur = RecordingCur(previous_recommendation='GO')
    workflow_status = persist_workflow_state(
        cur=cur,
        notice_id='notice-1',
        content_hash='hash-1',
        rules_hash='rules-1',
        recommendation='NO-GO',
        run_id='run-1',
        classification=ClassificationResult.from_dict(
            {
                'go_type': 'GO_CAPTURE',
                'tier': 'OPPORTUNITY',
                'effort_level': 'low',
                'workflow_status': 'ARCHIVED',
            }
        ),
        derived_state=WorkflowStateResult(
            proposal_status='not_started',
            submission_mode=None,
            submission_status='not_submitted',
            workflow_status='ARCHIVED',
        ),
        existing_workflow_status='UNDER_REVIEW',
    )

    assert workflow_status == 'ARCHIVED'
    update_params = cur.calls[1][1]
    assert update_params[2] == 'NO-GO'
    assert update_params[4] == 'NO_GO'
