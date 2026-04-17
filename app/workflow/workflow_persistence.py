from typing import Dict, Optional

from app.common.type_models.pipeline import WorkflowStateResult
from app.common.type_models.proposals import SubmissionPackageResult
from app.common.type_models.rules import ClassificationResult
from app.workflow.state_machine import can_transition
from app.workflow.submission_modes import determine_submission_mode, mode_to_submission_status, mode_to_workflow_status

FINAL_GO_TYPES = {'GO_BID', 'GO_CAPTURE'}


def _final_go_type_for_recommendation(classification: ClassificationResult, recommendation: str) -> str:
    if (recommendation or '').strip().upper() != 'GO':
        return 'NO_GO'
    go_type = (classification.go_type or '').strip().upper()
    return go_type if go_type in FINAL_GO_TYPES else 'NO_GO'


def derive_workflow_state(classification: ClassificationResult, submission_package: Optional[SubmissionPackageResult], recommendation: str) -> WorkflowStateResult:
    proposal_status = 'not_started'
    if recommendation == 'GO':
        proposal_status = 'draft_generated'
        if submission_package and submission_package.validation.get('ok'):
            proposal_status = 'package_ready'

    validation = submission_package.validation if submission_package else None
    submission_mode = determine_submission_mode(classification, validation, recommendation)
    submission_status = mode_to_submission_status(submission_mode)
    workflow_status = mode_to_workflow_status(submission_mode, 'UNDER_REVIEW')

    return WorkflowStateResult(
        proposal_status=proposal_status,
        submission_mode=submission_mode,
        submission_status=submission_status,
        workflow_status=workflow_status,
    )


def persist_workflow_state(cur, notice_id: str, content_hash: str, rules_hash: str, recommendation: str, run_id: str, classification: ClassificationResult, derived_state: WorkflowStateResult, existing_workflow_status: Optional[str]):
    final_recommendation = 'GO' if (recommendation or '').strip().upper() == 'GO' else 'NO-GO'
    final_go_type = _final_go_type_for_recommendation(classification, final_recommendation)
    workflow_status = derived_state.workflow_status or 'UNDER_REVIEW'
    if not can_transition(existing_workflow_status, workflow_status):
        workflow_status = existing_workflow_status or workflow_status

    cur.execute("SELECT last_recommendation FROM opportunities WHERE notice_id = %s", (notice_id,))
    existing_row = cur.fetchone() or (None,)
    previous_recommendation = existing_row[0]
    is_go_change = previous_recommendation != 'GO' and final_recommendation == 'GO'

    cur.execute(
        '''
        UPDATE opportunities
        SET last_processed_at = CURRENT_TIMESTAMP,
            last_content_hash = %s,
            last_rules_hash = %s,
            last_recommendation = %s,
            last_run_id = %s,
            go_type = %s,
            tier = %s,
            effort_level = %s,
            workflow_status = %s,
            proposal_status = %s,
            submission_status = %s,
            go_first_detected_at = CASE
                WHEN %s = 'GO' THEN COALESCE(go_first_detected_at, CURRENT_TIMESTAMP)
                ELSE go_first_detected_at
            END,
            go_last_changed_at = CASE
                WHEN %s THEN CURRENT_TIMESTAMP
                ELSE go_last_changed_at
            END
        WHERE notice_id = %s
        ''',
        (
            content_hash,
            rules_hash,
            final_recommendation,
            run_id,
            final_go_type,
            classification.tier or 'OPPORTUNITY',
            classification.effort_level or 'low',
            workflow_status,
            derived_state.proposal_status or 'not_started',
            derived_state.submission_status or 'not_submitted',
            final_recommendation,
            is_go_change,
            notice_id,
        )
    )
    if (existing_workflow_status or 'DISCOVERED') != workflow_status:
        cur.execute(
            '''
            INSERT INTO workflow_transitions (notice_id, from_status, to_status, reason, actor)
            VALUES (%s, %s, %s, %s, %s)
            ''',
            (notice_id, existing_workflow_status or 'DISCOVERED', workflow_status, 'pipeline-auto-update', 'system')
        )

    return workflow_status


def persist_rule_filtered_result(cur, notice_id: str, content_hash: str, rules_hash: str, recommendation: str, run_id: str):
    cur.execute(
        '''
        UPDATE opportunities
        SET last_processed_at = CURRENT_TIMESTAMP,
            last_content_hash = %s,
            last_rules_hash = %s,
            last_recommendation = %s,
            last_run_id = %s
        WHERE notice_id = %s
        ''',
        (content_hash, rules_hash, recommendation, run_id, notice_id)
    )
    cur.execute(
        '''
        INSERT INTO opportunity_run_history (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
        VALUES (%s, %s, %s, %s, FALSE, %s)
        ''',
        (run_id, notice_id, recommendation, content_hash, 'rule-filtered')
    )
