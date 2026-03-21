import os

import psycopg2


def get_db_conn():
    return psycopg2.connect(
        dbname=os.getenv('POSTGRES_DB', 'sam_opportunities'),
        user=os.getenv('POSTGRES_USER', 'techfocus'),
        password=os.getenv('POSTGRES_PASSWORD', 'techfocus_pass'),
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', '5432'),
    )


def ensure_run_record(get_db_conn_fn, run_id, raw_hits=0, unique_hits=0):
    conn = get_db_conn_fn()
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


def finalize_run_record(get_db_conn_fn, run_id, run_stats, raw_hits, unique_hits):
    conn = get_db_conn_fn()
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
            go_emails_sent = %s,
            go_emails_skipped = %s,
            summary_email_sent = TRUE
        WHERE run_id = %s
        ''',
        (
            raw_hits,
            unique_hits,
            run_stats['new_goes'],
            run_stats['watches'],
            run_stats['no_gos'],
            run_stats['go_emails_sent'],
            run_stats['go_emails_skipped'],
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
