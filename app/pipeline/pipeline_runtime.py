import os

from app.db.connection import get_db_conn


def ensure_run_record(get_db_conn_fn, run_id, raw_hits=0, unique_hits=0):
    conn = get_db_conn_fn(retries=12, retry_delay_seconds=10)
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO pipeline_runs (run_id, raw_hits, unique_hits)
        VALUES (%s, %s, %s)
        ON CONFLICT (run_id) DO UPDATE SET raw_hits = EXCLUDED.raw_hits, unique_hits = EXCLUDED.unique_hits
        ''',
        (run_id, raw_hits, unique_hits)
    )
    conn.commit()
    cur.close()
    conn.close()


def finalize_run_record(get_db_conn_fn, run_id, run_stats, raw_hits, unique_hits, summary_email_sent=False):
    conn = get_db_conn_fn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    cur.execute(
        '''
        UPDATE pipeline_runs
        SET finished_at = CURRENT_TIMESTAMP,
            raw_hits = %s,
            unique_hits = %s,
            go_count = %s,
            watch_count = %s,
            no_go_count = %s,
            processing_error_count = %s,
            go_emails_sent = %s,
            go_emails_skipped = %s,
            ai_request_count = %s,
            ai_input_tokens = %s,
            ai_output_tokens = %s,
            ai_cache_creation_input_tokens = %s,
            ai_cache_read_input_tokens = %s,
            ai_total_tokens = %s,
            summary_email_sent = %s
        WHERE run_id = %s
        ''',
        (
            raw_hits,
            unique_hits,
            run_stats['go_candidates'],
            run_stats['watches'],
            run_stats['no_gos'],
            run_stats['processing_errors'],
            run_stats['go_emails_sent'],
            run_stats['go_emails_skipped'],
            run_stats.get('ai_request_count', 0),
            run_stats.get('ai_input_tokens', 0),
            run_stats.get('ai_output_tokens', 0),
            run_stats.get('ai_cache_creation_input_tokens', 0),
            run_stats.get('ai_cache_read_input_tokens', 0),
            run_stats.get('ai_total_tokens', 0),
            bool(summary_email_sent),
            run_id,
        )
    )
    conn.commit()
    cur.close()
    conn.close()


def ensure_runtime_dirs(downloads_dir, run_downloads_dir, run_reports_dir):
    os.makedirs(downloads_dir, exist_ok=True)
    os.makedirs(run_downloads_dir, exist_ok=True)
    os.makedirs(os.path.join(run_downloads_dir, 'GO_Opportunities'), exist_ok=True)
    os.makedirs(os.path.join(run_downloads_dir, 'WATCH_Opportunities'), exist_ok=True)
    os.makedirs(os.path.join(run_downloads_dir, 'NOGO_Opportunities'), exist_ok=True)
    os.makedirs(run_reports_dir, exist_ok=True)
