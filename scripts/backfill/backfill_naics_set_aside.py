import argparse
import os
import sys
import time
from typing import List, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.pipeline.pipeline_config import HEADERS
from app.pipeline.pipeline_runtime import get_db_conn
from app.integrations.sam_fetcher import fetch_opportunity_details


def _extract_naics(detail_record) -> str:
    if not isinstance(detail_record, dict):
        return ''
    values: List[str] = []
    for item in detail_record.get('naics') or []:
        if isinstance(item, dict):
            code = item.get('code')
            if isinstance(code, list):
                values.extend([str(v).strip() for v in code if str(v).strip()])
            elif code:
                values.append(str(code).strip())
            elif item.get('id'):
                values.append(str(item.get('id')).strip())
        elif item:
            values.append(str(item).strip())
    deduped = []
    for v in values:
        if v and v not in deduped:
            deduped.append(v)
    return ', '.join(deduped)


def _extract_set_aside(detail_record) -> str:
    if not isinstance(detail_record, dict):
        return ''
    solicitation = detail_record.get('solicitation') if isinstance(detail_record.get('solicitation'), dict) else {}
    for key in ('typeOfSetAsideDescription', 'setAside', 'typeOfSetAside', 'setAsideCode'):
        value = solicitation.get(key)
        if value:
            return str(value).strip()
    for key in ('typeOfSetAsideDescription', 'setAside', 'typeOfSetAside', 'setAsideCode'):
        value = detail_record.get(key)
        if value:
            return str(value).strip()
    return ''


def load_candidates(limit: int = 500, offset: int = 0, mode: str = 'either') -> List[Tuple[str, str]]:
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    where_clause = "(COALESCE(naics_code, '') = '' OR COALESCE(set_aside, '') = '')"
    if mode == 'naics-only':
        where_clause = "COALESCE(naics_code, '') = ''"
    elif mode == 'set-aside-only':
        where_clause = "COALESCE(set_aside, '') = ''"
    cur.execute(
        """
        SELECT notice_id, source_record_id
        FROM opportunities
        WHERE source = 'sam.gov'
          AND """ + where_clause + """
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


def update_row(notice_id: str, naics_code: str, set_aside: str):
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE opportunities
        SET naics_code = CASE WHEN COALESCE(naics_code, '') = '' AND %s <> '' THEN %s ELSE naics_code END,
            set_aside = CASE WHEN COALESCE(set_aside, '') = '' AND %s <> '' THEN %s ELSE set_aside END
        WHERE notice_id = %s
        """,
        (naics_code, naics_code, set_aside, set_aside, notice_id),
    )
    updated = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    return updated


def main(limit: int = 500, offset: int = 0, sleep_seconds: float = 0.2, mode: str = 'either'):
    rows = load_candidates(limit=limit, offset=offset, mode=mode)
    print(f'Found {len(rows)} candidate opportunities to backfill.', flush=True)
    updated = 0
    filled_naics = 0
    filled_set_aside = 0
    for idx, (notice_id, source_record_id) in enumerate(rows, 1):
        detail = fetch_opportunity_details(HEADERS, source_record_id)
        if not detail:
            print(f'[{idx}/{len(rows)}] {notice_id}: detail fetch failed', flush=True)
            continue
        naics_code = _extract_naics(detail)
        set_aside = _extract_set_aside(detail)
        row_updated = update_row(notice_id, naics_code, set_aside)
        updated += row_updated
        if naics_code:
            filled_naics += 1
        if set_aside:
            filled_set_aside += 1
        print(f'[{idx}/{len(rows)}] {notice_id}: naics={naics_code or "<missing>"} | set_aside={set_aside or "<missing>"}', flush=True)
        if sleep_seconds > 0:
            time.sleep(sleep_seconds)
    print(f'Backfill complete. updated_rows={updated}, rows_with_naics={filled_naics}, rows_with_set_aside={filled_set_aside}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=500)
    parser.add_argument('--offset', type=int, default=0)
    parser.add_argument('--sleep', type=float, default=0.2)
    parser.add_argument('--mode', choices=['either', 'naics-only', 'set-aside-only'], default='either')
    args = parser.parse_args()
    main(limit=args.limit, offset=args.offset, sleep_seconds=args.sleep, mode=args.mode)
