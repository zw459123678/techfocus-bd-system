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
    persist_rule_filtered_result(cur, notice_id, content_hash, recommendation, run_id)

    if disposition == 'watch':
        run_stats['watches'] += 1
        print(f"Rule-watch: {title} :: {'; '.join(rule_eval.get('reasons', []))}")
        return ('RULE_WATCH', title, '; '.join(rule_eval.get('reasons', [])), f'https://sam.gov/opp/{opp_id}/view')

    run_stats['no_gos'] += 1
    print(f"Rule-rejected: {title} :: {'; '.join(rule_eval.get('reasons', []))}")
    return None
