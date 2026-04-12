from app.common.run_stats import increment_run_stat


def handle_rule_filtered(cur, context, record, run_id, run_stats, compute_content_hash, persist_rule_filtered_result):
    title = context['title']
    notice_id = context['notice_id']
    opp_id = context['opp_id']
    rule_eval = context['rule_eval']
    desc = context['desc']
    posted_date = context['posted_date']
    deadline = context['deadline']
    disposition = rule_eval.get('rule_disposition')
    content_hash = compute_content_hash({
        'title': title,
        'notice_id': notice_id,
        'description': desc,
        'updated_date': posted_date,
        'deadline': deadline,
        'set_aside': rule_eval.get('set_aside', ''),
        'rule_reasons': rule_eval.get('reasons', []),
        'query_bundle': record.get('_query_bundle', []),
        'query_set_aside_variant': record.get('_query_set_aside_variant', []),
    })
    recommendation = 'WATCH' if disposition == 'watch' else 'NO-GO'
    combined_reason = '; '.join(rule_eval.get('reasons', []))

    persist_rule_filtered_result(cur, notice_id, content_hash, recommendation, run_id)

    if disposition == 'watch':
        increment_run_stat(run_stats, 'watches')
        print(f"Rule-watch: {title} :: {combined_reason}")
        return ('RULE_WATCH', title, combined_reason, f'https://sam.gov/opp/{opp_id}/view')

    increment_run_stat(run_stats, 'no_gos')
    print(f"Rule-rejected: {title} :: {combined_reason}")
    return None
