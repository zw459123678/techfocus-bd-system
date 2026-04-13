from typing import Dict

from app.common.type_models.pipeline import ExistingOpportunityStateResult, ScoreContextResult
from app.opportunity.final_state_persistence import persist_final_opportunity_state, write_final_opportunity_json
from app.workflow.email_policy import decide_go_email_action
from app.integrations.emailing import send_go_package
from app.proposals.artifact_orchestrator import create_artifacts_bundle
from app.reporting.run_history import persist_run_history


def load_existing_state(cur, notice_id: str) -> ExistingOpportunityStateResult:
    cur.execute(
        "SELECT last_content_hash, last_email_hash, last_recommendation, workflow_status, proposal_status, submission_status FROM opportunities WHERE notice_id = %s",
        (notice_id,),
    )
    existing_row = cur.fetchone()
    return ExistingOpportunityStateResult(
        content_hash=existing_row[0] if existing_row else None,
        email_hash=existing_row[1] if existing_row else None,
        recommendation=existing_row[2] if existing_row else None,
        workflow_status=existing_row[3] if existing_row else "DISCOVERED",
        proposal_status=existing_row[4] if existing_row else "not_started",
        submission_status=existing_row[5] if existing_row else "not_submitted",
    )


def build_score_context(rule_eval: Dict, hard_eval: Dict, requirements: Dict) -> ScoreContextResult:
    return ScoreContextResult(
        rule_score=rule_eval.rule_score,
        score_breakdown=rule_eval.score_breakdown,
        notice_type=rule_eval.notice_type,
        deadline_date=rule_eval.deadline_date,
        is_past_due=rule_eval.is_past_due,
        rule_reasons=list(rule_eval.reasons),
        hard_disposition=hard_eval.hard_disposition,
        hard_reasons=list(hard_eval.hard_reasons),
        requirements=requirements,
    )


def finalize_scored_opportunity(
    cur,
    context: Dict,
    record: Dict,
    scored: Dict,
    runtime,
    downloaded_files,
    existing_state: Dict,
    generate_docs_and_package,
    write_opportunity_description,
    build_target_dir,
    move_downloaded_files,
    compute_content_hash,
):
    artifact_result = create_artifacts_bundle(
        cur,
        context,
        record,
        scored,
        runtime.run_id,
        runtime.run_stats,
        runtime.repo_root,
        runtime.run_downloads_dir,
        generate_docs_and_package,
        write_opportunity_description,
        build_target_dir,
        move_downloaded_files,
        compute_content_hash,
        persist_run_history,
        decide_go_email_action,
        send_go_package,
        downloaded_files,
        existing_state,
    )
    conn = cur.connection
    conn.commit()

    opportunity = persist_final_opportunity_state(
        cur,
        context.notice_id,
        scored.opportunity,
        scored.classification,
        artifact_result["submission_package"],
        scored.recommendation,
        artifact_result["content_hash"],
        runtime.run_id,
        existing_state.workflow_status,
        existing_state.proposal_status,
        existing_state.submission_status,
        artifact_result["artifacts_reused"],
    )
    write_final_opportunity_json(artifact_result["target_dir"], opportunity)
    conn.commit()
    return artifact_result["result"]
