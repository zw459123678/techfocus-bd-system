from app.common.run_stats import increment_run_stat


def handle_go_email(cur, title, opp_id, target_dir, proposal_docx_path, docs, ai_reason, notice_id, content_hash, existing_recommendation, existing_email_hash, run_id, run_stats, decide_go_email_action, send_go_package, persist_run_history, package_type=None, notice_type=None, deadline_text=None, inactive_date_text=None):
    allowed_package_types = {'full_proposal', 'fast_bid', 'capture_response', 'opportunity_light', 'capability_statement'}
    normalized_package_type = (package_type or '').strip().lower()
    if normalized_package_type not in allowed_package_types:
        increment_run_stat(run_stats, 'go_emails_skipped')
        persist_run_history(cur, run_id, notice_id, 'GO', content_hash, False, f'package-type-blocked:{normalized_package_type or "unknown"}')
        return False, False

    should_email, email_reason, is_new_or_upgraded_go, is_material_go_update = decide_go_email_action(
        existing_recommendation,
        existing_email_hash,
        content_hash,
        notice_type,
        deadline_text,
        inactive_date_text,
    )
    emailed = False
    if should_email:
        emailed = send_go_package(
            {
                'title': title,
                'url': f'https://sam.gov/opp/{opp_id}/view',
            },
            target_dir,
            proposal_docx_path,
            docs.get('capability_summary', ai_reason),
        )
        if emailed:
            increment_run_stat(run_stats, 'go_emails_sent')
            cur.execute(
                '''
                UPDATE opportunities
                SET last_email_sent_at = CURRENT_TIMESTAMP,
                    last_email_hash = %s,
                    last_email_type = %s
                WHERE notice_id = %s
                ''',
                (content_hash, email_reason, notice_id)
            )
        else:
            increment_run_stat(run_stats, 'go_emails_skipped')
    else:
        increment_run_stat(run_stats, 'go_emails_skipped')

    persist_run_history(cur, run_id, notice_id, 'GO', content_hash, emailed, email_reason)
    return is_new_or_upgraded_go, is_material_go_update
