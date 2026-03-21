import json
import os

from app.go_email_handler import handle_go_email
from app.opportunity_model import update_model_classification, update_model_scoring, update_model_workflow, write_canonical_opportunity_json
from app.opportunity_result import update_run_stats_for_recommendation
from app.persistence import persist_artifact_files, persist_generated_docs
from app.score_persistence import persist_score
from app.workflow_persistence import derive_workflow_state, persist_workflow_state


def score_and_classify_opportunity(r, rule_eval, hard_eval, score, requirements, opportunity, notice_id, classify_with_policy, score_opportunity_dimensions, compute_win_probability, load_rules, normalize_win_probability_value):
    score = {**score, **score_opportunity_dimensions(r, rule_eval, score, requirements)}
    score = {**score, **compute_win_probability(score, load_rules().get('dimension_weights', {}))}
    opportunity = update_model_scoring(opportunity, score)
    recommendation = score.get('recommendation', 'NO-GO')
    classification = classify_with_policy(rule_eval, hard_eval, score, recommendation)
    opportunity = update_model_classification(opportunity, classification)
    win_probability_value = score.get('win_probability_value') or normalize_win_probability_value(score.get('win_probability', ''))
    rule_reason = '; '.join(rule_eval.get('reasons', []))
    ai_reason = score.get('reason', '')
    combined_reason = f"Rules: {rule_reason}\nAI: {ai_reason}" if rule_reason else ai_reason
    suggested_next_step = score.get('suggested_next_step', '')
    return {
        'score': score,
        'opportunity': opportunity,
        'recommendation': recommendation,
        'classification': classification,
        'win_probability_value': win_probability_value,
        'combined_reason': combined_reason,
        'ai_reason': ai_reason,
        'suggested_next_step': suggested_next_step,
    }


def persist_scored_opportunity(cur, notice_id, rule_eval, scored):
    persist_score(
        cur,
        notice_id,
        rule_eval,
        scored['classification'],
        scored['recommendation'],
        scored['score'],
        scored['combined_reason'],
        scored['suggested_next_step'],
        scored['win_probability_value'],
    )


def create_artifacts_and_email(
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
    existing_recommendation,
    existing_email_hash,
):
    title = context['title']
    opp_id = context['opp_id']
    notice_id = context['notice_id']
    agency = context['agency']
    office = context['office']
    rule_eval = context['rule_eval']
    desc = context['desc']
    deadline = context['deadline']
    updated_date = context['updated_date']

    recommendation = scored['recommendation']
    classification = scored['classification']
    score = scored['score']
    ai_reason = scored['ai_reason']
    suggested_next_step = scored['suggested_next_step']
    requirements = context['requirements']

    safe_title = ''.join([c for c in title if c.isalpha() or c.isdigit() or c == ' ']).rstrip()[:50]
    folder_name = f"{opp_id}_{safe_title}"
    target_dir = build_target_dir(run_downloads_dir, recommendation, folder_name)
    content_hash = compute_content_hash({
        'title': title,
        'notice_id': notice_id,
        'description': desc,
        'updated_date': updated_date,
        'deadline': deadline,
        'set_aside': rule_eval.get('set_aside', ''),
        'recommendation': recommendation,
        'query_bundle': r.get('_query_bundle', []),
        'query_set_aside_variant': r.get('_query_set_aside_variant', []),
    })

    write_opportunity_description(
        target_dir,
        run_id,
        title,
        opp_id,
        rule_eval.get('naics_code', ''),
        rule_eval.get('set_aside', ''),
        rule_eval.get('reasons', []),
        desc,
    )
    move_downloaded_files(downloaded_files, target_dir)

    docs = {}
    submission_package = None
    proposal_docx_path = None
    is_new_or_upgraded_go = False
    is_material_go_update = False

    if recommendation in {'GO', 'WATCH'}:
        docs, written_docs, submission_package, proposal_docx_path = generate_docs_and_package(
            repo_root,
            target_dir,
            notice_id,
            title,
            agency,
            r.get('subTier'),
            office,
            rule_eval.get('naics_code', ''),
            rule_eval.get('set_aside', ''),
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
        persist_generated_docs(cur, notice_id, written_docs)
        persist_artifact_files(cur, notice_id, [
            submission_package.get('metadata_path'),
            submission_package.get('checklist_path'),
            submission_package.get('manifest_path'),
        ])

        if recommendation == 'GO':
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
                existing_recommendation,
                existing_email_hash,
                run_id,
                run_stats,
                decide_go_email_action,
                send_go_package,
                persist_run_history,
            )

    if recommendation != 'GO':
        persist_run_history(cur, run_id, notice_id, recommendation, content_hash, False, 'no-go-or-watch')

    return {
        'content_hash': content_hash,
        'submission_package': submission_package,
        'target_dir': target_dir,
        'result': update_run_stats_for_recommendation(
            run_stats,
            recommendation,
            (title, score.get('reason'), f"https://sam.gov/opp/{opp_id}/view"),
            is_new_or_upgraded_go if recommendation == 'GO' else False,
            is_material_go_update if recommendation == 'GO' else False,
        ),
    }


def persist_final_opportunity_state(cur, notice_id, opportunity, classification, submission_package, recommendation, content_hash, run_id, existing_workflow_status):
    derived_state = derive_workflow_state(classification, submission_package, recommendation)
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
    opportunity = update_model_workflow(opportunity, {**derived_state, 'workflow_status': workflow_status})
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
            json.dumps(opportunity.get('attachments', [])),
            json.dumps(opportunity.get('links', {})),
            json.dumps(opportunity.get('parsed_requirements', {})),
            json.dumps(opportunity.get('workflow', {})),
            json.dumps(opportunity),
            opportunity.get('source_status'),
            opportunity.get('pipeline_status'),
            opportunity.get('workflow', {}).get('assigned_to'),
            opportunity.get('raw_description'),
            opportunity.get('normalized_description'),
            opportunity.get('solicitation_number'),
            opportunity.get('source_record_id'),
            opportunity.get('opportunity_id'),
            ', '.join(opportunity.get('psc', [])),
            notice_id,
        )
    )
    return opportunity


def write_final_opportunity_json(target_dir, opportunity):
    write_canonical_opportunity_json(os.path.join(target_dir, 'opportunity.json'), opportunity)
