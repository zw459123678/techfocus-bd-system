import argparse
import os
import sys

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.reporting.run_history import fetch_recent_pipeline_runs, format_recent_pipeline_runs
from scripts._operator_db import get_db_conn


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect recent pipeline runs from the database.")
    parser.add_argument("--limit", type=int, default=10, help="How many recent runs to show")
    args = parser.parse_args()

    conn = get_db_conn()
    cur = conn.cursor()
    try:
        rows = fetch_recent_pipeline_runs(cur, limit=args.limit)
    finally:
        cur.close()
        conn.close()

    print(format_recent_pipeline_runs(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
