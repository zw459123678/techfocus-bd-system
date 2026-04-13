import json
import os

from app.common.type_models.opportunity import CanonicalOpportunityResult, ensure_canonical_opportunity_result
from app.common.type_models.pipeline import WorkflowStateResult
from app.common.type_models.serialization import to_serializable
from app.opportunity.opportunity_model import update_model_workflow, write_canonical_opportunity_json
from app.workflow.workflow_persistence import derive_workflow_state, persist_workflow_state


def persist_final_opportunity_state(
    cur,
    notice_id,
    opportunity: CanonicalOpportunityResult,
    classification,
    submission_package,
    recommendation,
    content_hash,
    run_id,
    existing_workflow_status,
    existing_proposal_status='not_started',
    existing_submission_status='not_submitted',
    artifacts_reused: bool = False,
):
    opportunity = ensure_canonical_opportunity_result(opportunity)
    derived_state = derive_workflow_state(classification, submission_package, recommendation)
    if artifacts_reused:
        derived_state = WorkflowStateResult(
            proposal_status=existing_proposal_status or derived_state.proposal_status,
            submission_mode=derived_state.submission_mode,
            submission_status=existing_submission_status or derived_state.submission_status,
            workflow_status=existing_workflow_status or derived_state.workflow_status,
        )
    workflow_status = persist_workflow_state(
        cur,
        notice_id,
        content_hash,
        recommendation,
        run_id,
        classification,
        derived_state,
        existing_workflow_status,
    )
    opportunity = update_model_workflow(
        opportunity,
        WorkflowStateResult(
            proposal_status=derived_state.proposal_status,
            submission_mode=derived_state.submission_mode,
            submission_status=derived_state.submission_status,
            workflow_status=workflow_status,
        ),
    )
    opportunity_payload = to_serializable(opportunity) or {}
    cur.execute(
        '''
        UPDATE opportunities
        SET attachments_json = %s,
            links_json = %s,
            parsed_requirements_json = %s,
            workflow_json = %s,
            canonical_json = %s,
            source_status = %s,
            pipeline_status = %s,
            assigned_to = %s,
            raw_description = %s,
            normalized_description = %s,
            solicitation_number = %s,
            source_record_id = %s,
            opportunity_id = %s,
            psc_code = %s
        WHERE notice_id = %s
        ''',
        (
            json.dumps(opportunity_payload.get('attachments', [])),
            json.dumps(opportunity_payload.get('links', {})),
            json.dumps(opportunity_payload.get('parsed_requirements', {})),
            json.dumps(opportunity_payload.get('workflow', {})),
            json.dumps(opportunity_payload),
            opportunity_payload.get('source_status'),
            opportunity_payload.get('pipeline_status'),
            (opportunity_payload.get('workflow', {}) or {}).get('assigned_to'),
            opportunity_payload.get('raw_description'),
            opportunity_payload.get('normalized_description'),
            opportunity_payload.get('solicitation_number'),
            opportunity_payload.get('source_record_id'),
            opportunity_payload.get('opportunity_id'),
            ', '.join(opportunity_payload.get('psc', [])),
            notice_id,
        )
    )
    return opportunity


def write_final_opportunity_json(target_dir, opportunity):
    write_canonical_opportunity_json(os.path.join(target_dir, 'opportunity.json'), opportunity)
