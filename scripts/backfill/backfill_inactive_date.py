import argparse
import os
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.pipeline.pipeline_config import HEADERS
from app.pipeline.pipeline_runtime import get_db_conn
from app.pipeline.pipeline_text import normalize_date
from app.integrations.sam_fetcher import fetch_opportunity_details


def extract_inactive_date(detail_record):
    if not isinstance(detail_record, dict):
        return ''
    solicitation = detail_record.get('solicitation') if isinstance(detail_record.get('solicitation'), dict) else {}
    deadlines = solicitation.get('deadlines') if isinstance(solicitation.get('deadlines'), dict) else {}
    archive = detail_record.get('archive') if isinstance(detail_record.get('archive'), dict) else {}
    return normalize_date(archive.get('date') or detail_record.get('archiveDate') or deadlines.get('archiveDate') or '') or ''


def load_candidates(limit=300, offset=0):
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT notice_id, source_record_id
        FROM opportunities
        WHERE source = 'sam.gov'
          AND COALESCE(inactive_date::text, '') = ''
          AND COALESCE(source_record_id, '') <> ''
        ORDER BY last_processed_at DESC NULLS LAST, created_at DESC NULLS LAST
        LIMIT %s OFFSET %s
        """,
        (limit, offset),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def update_inactive_date(notice_id, inactive_date):
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE opportunities
        SET inactive_date = %s
        WHERE notice_id = %s
          AND COALESCE(inactive_date::text, '') = ''
        """,
        (inactive_date, notice_id),
    )
    updated = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    return updated


def main(limit=300, offset=0, sleep_seconds=0.03):
    rows = load_candidates(limit=limit, offset=offset)
    print(f'Found {len(rows)} candidates.', flush=True)
    updated = 0
    for idx, (notice_id, source_record_id) in enumerate(rows, 1):
        detail = fetch_opportunity_details(HEADERS, source_record_id)
        if not detail:
            print(f'[{idx}/{len(rows)}] {notice_id}: detail fetch failed', flush=True)
            continue
        inactive_date = extract_inactive_date(detail)
        if inactive_date:
            updated += update_inactive_date(notice_id, inactive_date)
        print(f'[{idx}/{len(rows)}] {notice_id}: inactive_date={inactive_date or "<missing>"}', flush=True)
        if sleep_seconds > 0:
            time.sleep(sleep_seconds)
    print(f'Backfill complete. updated_rows={updated}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=300)
    parser.add_argument('--offset', type=int, default=0)
    parser.add_argument('--sleep', type=float, default=0.03)
    args = parser.parse_args()
    main(limit=args.limit, offset=args.offset, sleep_seconds=args.sleep)
