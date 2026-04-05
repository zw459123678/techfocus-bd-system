import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.pipeline.pipeline_runtime import get_db_conn


def main():
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE opportunities
        SET go_type = CASE
            WHEN go_type IN ('GO_BID', 'GO_CAPTURE', 'GO_INTEL') THEN 'GO'
            WHEN go_type = 'WATCH' THEN 'WATCH'
            WHEN go_type = 'NO_GO' THEN 'NO_GO'
            ELSE go_type
        END
        WHERE source = 'sam.gov'
        """
    )
    updated = cur.rowcount
    conn.commit()

    cur.execute(
        """
        SELECT go_type, COUNT(*)
        FROM opportunities
        WHERE source = 'sam.gov'
        GROUP BY go_type
        ORDER BY COUNT(*) DESC
        """
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    print(f'Reclassified rows: {updated}', flush=True)
    for row in rows:
        print(row, flush=True)


if __name__ == '__main__':
    main()
