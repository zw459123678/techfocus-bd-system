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
    rules_hash,
    run_id,
    existing_workflow_status,
    existing_proposal_status='not_started',
    existing_submission_status='not_submitted',
    artifacts_reused: bool = False,
):
    opportunity = ensure_canonical_opportunity_result(opportunity)
    package_dir = submission_package.base_dir if submission_package else None
    proposal_docx_path = submission_package.proposal_docx_path if submission_package else None
    proposal_pdf_path = submission_package.proposal_pdf_path if submission_package else None
    metadata_path = submission_package.metadata_path if submission_package else None
    manifest_path = submission_package.manifest_path if submission_package else None
    compliance_matrix_path = submission_package.compliance_matrix_path if submission_package else None
    proposal_storage_provider = submission_package.proposal_storage_provider if submission_package else None
    proposal_storage_path = submission_package.proposal_storage_path if submission_package else None
    proposal_remote_storage_provider = submission_package.proposal_remote_storage_provider if submission_package else None
    proposal_remote_storage_path = submission_package.proposal_remote_storage_path if submission_package else None
    proposal_remote_storage_url = submission_package.proposal_remote_storage_url if submission_package else None
    proposal_pdf_storage_path = submission_package.proposal_pdf_storage_path if submission_package else None
    proposal_pdf_remote_storage_path = submission_package.proposal_pdf_remote_storage_path if submission_package else None
    proposal_pdf_remote_storage_url = submission_package.proposal_pdf_remote_storage_url if submission_package else None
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
        rules_hash,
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
            psc_code = %s,
            package_dir = COALESCE(%s, package_dir),
            proposal_docx_path = COALESCE(%s, proposal_docx_path),
            proposal_pdf_path = COALESCE(%s, proposal_pdf_path),
            proposal_metadata_path = COALESCE(%s, proposal_metadata_path),
            proposal_manifest_path = COALESCE(%s, proposal_manifest_path),
            compliance_matrix_path = COALESCE(%s, compliance_matrix_path),
            proposal_storage_provider = COALESCE(%s, proposal_storage_provider),
            proposal_storage_path = COALESCE(%s, proposal_storage_path),
            proposal_remote_storage_provider = COALESCE(%s, proposal_remote_storage_provider),
            proposal_remote_storage_path = COALESCE(%s, proposal_remote_storage_path),
            proposal_remote_storage_url = COALESCE(%s, proposal_remote_storage_url),
            proposal_pdf_storage_path = COALESCE(%s, proposal_pdf_storage_path),
            proposal_pdf_remote_storage_path = COALESCE(%s, proposal_pdf_remote_storage_path),
            proposal_pdf_remote_storage_url = COALESCE(%s, proposal_pdf_remote_storage_url)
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
            package_dir,
            proposal_docx_path,
            proposal_pdf_path,
            metadata_path,
            manifest_path,
            compliance_matrix_path,
            proposal_storage_provider,
            proposal_storage_path,
            proposal_remote_storage_provider,
            proposal_remote_storage_path,
            proposal_remote_storage_url,
            proposal_pdf_storage_path,
            proposal_pdf_remote_storage_path,
            proposal_pdf_remote_storage_url,
            notice_id,
        )
    )
    return opportunity


def write_final_opportunity_json(target_dir, opportunity):
    write_canonical_opportunity_json(os.path.join(target_dir, 'opportunity.json'), opportunity)
