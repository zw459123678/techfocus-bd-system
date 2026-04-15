from app.common.run_stats import increment_run_stat


from app.pipeline.pipeline_text import build_processing_fingerprint_payload


def handle_rule_filtered(cur, context, record, run_id, run_stats, compute_content_hash, rules_hash, persist_rule_filtered_result):
    title = context.title
    notice_id = context.notice_id
    opp_id = context.opp_id
    rule_eval = context.rule_eval
    desc = context.desc
    posted_date = context.posted_date
    deadline = context.deadline
    disposition = rule_eval.rule_disposition
    content_hash = compute_content_hash(
        build_processing_fingerprint_payload(
            title=title,
            notice_id=notice_id,
            description=desc,
            updated_date=context.updated_date or posted_date,
            deadline=deadline,
            set_aside=rule_eval.set_aside,
            notice_type=rule_eval.notice_type,
            naics_code=rule_eval.naics_code,
            agency=context.agency,
            office=context.office,
            query_bundle=record.get('_query_bundle', []),
            query_set_aside_variant=record.get('_query_set_aside_variant', []),
        )
    )
    recommendation = 'NO-GO'
    combined_reason = '; '.join(rule_eval.reasons)

    persist_rule_filtered_result(cur, notice_id, content_hash, rules_hash, recommendation, run_id)

    increment_run_stat(run_stats, 'no_gos')
    print(f"Rule-rejected: {title} :: {combined_reason}")
    return None
