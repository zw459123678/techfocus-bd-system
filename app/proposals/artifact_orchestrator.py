from app.workflow.go_email_handler import handle_go_email
from app.opportunity.opportunity_result import update_run_stats_for_recommendation
from app.proposals.artifact_persistence import persist_artifact_files, persist_generated_docs
from app.common.type_models.proposals import ArtifactBundleResult
from app.pipeline.pipeline_text import build_processing_fingerprint_payload


def _is_fail_open_artifact_error(exc) -> bool:
    message = str(exc).lower()
    return any(token in message for token in [
        'resourceexhausted',
        'quota exceeded',
        'exceeded your current quota',
        'generate_requests_per_model_per_day',
        '429',
        'throttled',
        'rate limit',
        'rate-limits',
    ])


def _should_reuse_existing_artifacts(recommendation, content_hash, existing_state) -> bool:
    if recommendation != 'GO':
        return False
    if not existing_state:
        return False
    if content_hash != existing_state.content_hash:
        return False
    if recommendation != existing_state.recommendation:
        return False
    return (existing_state.proposal_status or 'not_started') in {'draft_generated', 'package_ready'}


def create_artifacts_bundle(
    cur,
    context,
    r,
    scored,
    run_id,
    run_stats,
    repo_root,
    run_downloads_dir,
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
):
    title = context.title
    opp_id = context.opp_id
    notice_id = context.notice_id
    agency = context.agency
    office = context.office
    rule_eval = context.rule_eval
    desc = context.desc
    deadline = context.deadline
    updated_date = context.updated_date

    recommendation = 'GO' if scored.recommendation == 'GO' else 'NO-GO'
    classification = scored.classification
    score = scored.score
    ai_reason = scored.ai_reason
    suggested_next_step = scored.suggested_next_step
    requirements = context.requirements or {}

    safe_title = ''.join([c for c in title if c.isalpha() or c.isdigit() or c == ' ']).rstrip()[:50]
    folder_name = f"{opp_id}_{safe_title}"
    target_dir = build_target_dir(run_downloads_dir, recommendation, folder_name)
    content_hash = compute_content_hash(
        build_processing_fingerprint_payload(
            title=title,
            notice_id=notice_id,
            description=desc,
            updated_date=updated_date,
            deadline=deadline,
            set_aside=rule_eval.set_aside,
            notice_type=rule_eval.notice_type,
            naics_code=rule_eval.naics_code,
            agency=agency,
            office=office,
            query_bundle=r.get('_query_bundle', []),
            query_set_aside_variant=r.get('_query_set_aside_variant', []),
        )
    )

    write_opportunity_description(
        target_dir,
        run_id,
        title,
        opp_id,
        rule_eval.naics_code,
        rule_eval.set_aside,
        rule_eval.reasons,
        desc,
    )
    move_downloaded_files(downloaded_files, target_dir)

    docs = {}
    submission_package = None
    proposal_docx_path = None
    final_package_type = None
    is_new_or_upgraded_go = False
    is_material_go_update = False

    if _should_reuse_existing_artifacts(recommendation, content_hash, existing_state):
        print(f"Reusing existing proposal artifacts for {notice_id}; content hash unchanged.")
        persist_run_history(cur, run_id, notice_id, recommendation, content_hash, False, 'artifacts-reused')
        return ArtifactBundleResult(
            content_hash=content_hash,
            submission_package=None,
            target_dir=target_dir,
            result=update_run_stats_for_recommendation(
                run_stats,
                recommendation,
                (title, score.get('reason'), f"https://sam.gov/opp/{opp_id}/view"),
                False,
                False,
            ),
            artifacts_reused=True,
        )

    if recommendation == 'GO':
        try:
            docs, written_docs, submission_package, proposal_docx_path = generate_docs_and_package(
                repo_root,
                target_dir,
                notice_id,
                title,
                agency,
                context.sub_agency or r.get('subTier'),
                office,
                rule_eval.naics_code,
                rule_eval.set_aside,
                deadline,
                f"https://sam.gov/opp/{opp_id}/view",
                desc,
                classification,
                recommendation,
                score,
                ai_reason,
                suggested_next_step,
                requirements,
                folder_name,
            )
            final_package_type = submission_package.package_type if submission_package else None
            persist_generated_docs(cur, notice_id, written_docs)
            persist_artifact_files(cur, notice_id, [
                submission_package.metadata_path,
                submission_package.checklist_path,
                submission_package.manifest_path,
            ])

            is_new_or_upgraded_go, is_material_go_update = handle_go_email(
                cur,
                title,
                opp_id,
                target_dir,
                proposal_docx_path,
                docs,
                ai_reason,
                notice_id,
                content_hash,
                existing_state.recommendation,
                existing_state.email_hash,
                run_id,
                run_stats,
                decide_go_email_action,
                send_go_package,
                persist_run_history,
                final_package_type,
                rule_eval.notice_type,
                deadline,
                context.inactive_date,
            )
        except Exception as exc:
            if not _is_fail_open_artifact_error(exc):
                raise
            print(f'Artifact generation skipped for {notice_id} due to fail-open AI/artifact error: {exc}')
            persist_run_history(cur, run_id, notice_id, recommendation, content_hash, False, 'artifact-generation-skipped')

    if recommendation != 'GO':
        persist_run_history(cur, run_id, notice_id, recommendation, content_hash, False, 'no-go')

    return ArtifactBundleResult(
        content_hash=content_hash,
        submission_package=submission_package,
        target_dir=target_dir,
        result=update_run_stats_for_recommendation(
            run_stats,
            recommendation,
            (title, score.get('reason'), f"https://sam.gov/opp/{opp_id}/view"),
            is_new_or_upgraded_go if recommendation == 'GO' else False,
            is_material_go_update if recommendation == 'GO' else False,
        ),
        artifacts_reused=False,
    )
