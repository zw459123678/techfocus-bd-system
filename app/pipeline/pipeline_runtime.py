import os
import time

import psycopg2

from app.common.config import POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER


def get_db_conn(retries=1, retry_delay_seconds=0):
    last_error = None
    attempts = max(1, int(retries))
    for attempt in range(1, attempts + 1):
        try:
            return psycopg2.connect(
                dbname=POSTGRES_DB,
                user=POSTGRES_USER,
                password=POSTGRES_PASSWORD,
                host=POSTGRES_HOST,
                port=POSTGRES_PORT,
            )
        except psycopg2.OperationalError as exc:
            last_error = exc
            if attempt >= attempts:
                break
            print(
                f"Database not ready yet ({attempt}/{attempts}); retrying in {retry_delay_seconds}s...",
                flush=True,
            )
            time.sleep(max(0, retry_delay_seconds))
    raise last_error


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


def finalize_run_record(get_db_conn_fn, run_id, run_stats, raw_hits, unique_hits):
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
