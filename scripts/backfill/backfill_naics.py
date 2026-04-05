import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import psycopg2
from app.common.naics_utils import format_naics_candidates


def best_effort_naics(raw_description, normalized_description, canonical_json):
    candidates = []

    if canonical_json:
        try:
            canonical = json.loads(canonical_json) if isinstance(canonical_json, str) else canonical_json
        except Exception:
            canonical = {}
        candidates.extend([
            canonical.get('naics'),
            canonical.get('raw_description'),
            canonical.get('normalized_description'),
            canonical,
        ])

    candidates.extend([raw_description, normalized_description])

    for value in candidates:
        text = format_naics_candidates(value)
        if text:
            return text
    return ''


def main():
    conn = psycopg2.connect(dbname='sam_opportunities', user='techfocus', password='techfocus_pass', host='localhost', port='5432')
    cur = conn.cursor()
    cur.execute("""
        SELECT id, notice_id, naics_code, raw_description, normalized_description, canonical_json
        FROM opportunities
    """)
    rows = cur.fetchall()

    updated = 0
    unresolved = 0
    cleared = 0

    for row_id, notice_id, existing_naics, raw_description, normalized_description, canonical_json in rows:
        naics = best_effort_naics(raw_description, normalized_description, canonical_json)
        existing = (existing_naics or '').strip()

        if not naics:
            if existing:
                cur.execute("UPDATE opportunities SET naics_code = %s WHERE id = %s", ('', row_id))
                try:
                    canonical = json.loads(canonical_json) if isinstance(canonical_json, str) else (canonical_json or {})
                except Exception:
                    canonical = {}
                canonical['naics'] = []
                cur.execute("UPDATE opportunities SET canonical_json = %s WHERE id = %s", (json.dumps(canonical), row_id))
                cleared += 1
            unresolved += 1
            continue

        if existing != naics:
            cur.execute(
                "UPDATE opportunities SET naics_code = %s WHERE id = %s",
                (naics, row_id),
            )
            try:
                canonical = json.loads(canonical_json) if isinstance(canonical_json, str) else (canonical_json or {})
            except Exception:
                canonical = {}
            canonical['naics'] = [x.strip() for x in naics.split(',') if x.strip()]
            cur.execute(
                "UPDATE opportunities SET canonical_json = %s WHERE id = %s",
                (json.dumps(canonical), row_id),
            )
            updated += 1

    conn.commit()
    print(f"NAICS_BACKFILL_UPDATED={updated}")
    print(f"NAICS_BACKFILL_CLEARED={cleared}")
    print(f"NAICS_BACKFILL_UNRESOLVED={unresolved}")

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
