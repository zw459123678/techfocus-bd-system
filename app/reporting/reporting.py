import json
import os

from app.common.config import REPORTS_DIR
from app.db.connection import get_db_conn
from app.reporting.report_outputs import build_workbook, write_markdown_report
from app.reporting.report_queries import fetch_opportunity_rows


def generate_reports(reports_dir: str = REPORTS_DIR):
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    rows = fetch_opportunity_rows(cur)

    os.makedirs(reports_dir, exist_ok=True)

    markdown_path = os.path.join(reports_dir, 'Daily_SAM_Opportunities_Report.md')
    workbook_path = os.path.join(reports_dir, 'Master_Opportunities_Summary.xlsx')
    write_markdown_report(markdown_path, rows)
    workbook = build_workbook(cur, rows)
    workbook.save(workbook_path)

    cur.close()
    conn.close()
    return {
        'markdown_path': markdown_path,
        'workbook_path': workbook_path,
    }


def main():
    generate_reports(REPORTS_DIR)


if __name__ == '__main__':
    main()
