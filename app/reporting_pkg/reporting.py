import json
import os

from app.db.connection import get_db_conn
from app.reporting_pkg.report_outputs import build_workbook, write_markdown_report
from app.reporting_pkg.report_queries import fetch_opportunity_rows


def main():
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    rows = fetch_opportunity_rows(cur)

    repo_root = os.path.dirname(os.path.dirname(__file__))
    reports_dir = os.environ.get('REPORTS_DIR') or os.path.join(repo_root, 'outputs', 'reports')
    os.makedirs(reports_dir, exist_ok=True)

    write_markdown_report(os.path.join(reports_dir, 'Daily_SAM_Opportunities_Report.md'), rows)
    workbook = build_workbook(cur, rows)
    workbook.save(os.path.join(reports_dir, 'Master_Opportunities_Summary.xlsx'))

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
