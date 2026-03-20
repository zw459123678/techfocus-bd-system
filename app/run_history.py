def persist_run_history(cur, run_id: str, notice_id: str, recommendation: str, content_hash: str, was_emailed: bool, email_reason: str):
    cur.execute(
        '''
        INSERT INTO opportunity_run_history (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
        VALUES (%s, %s, %s, %s, %s, %s)
        ''',
        (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
    )
