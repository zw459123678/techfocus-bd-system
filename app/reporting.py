import csv
import json
import os

import psycopg2
from openpyxl import Workbook


def parse_jsonish(value):
    try:
        return ", ".join(json.loads(value)) if value else ""
    except Exception:
        return str(value or "")


def main():
    conn = psycopg2.connect(dbname='sam_opportunities', user='techfocus', password='techfocus_pass', host='localhost', port='5432')
    cur = conn.cursor()
    cur.execute('''
        SELECT
            o.title,
            o.agency,
            o.naics_code,
            o.set_aside,
            o.deadline,
            o.url,
            o.status,
            s.rule_score,
            s.recommendation,
            s.win_probability,
            s.reason,
            s.risks,
            s.missing_capabilities,
            s.suggested_next_step
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        ORDER BY o.id DESC;
    ''')
    rows = cur.fetchall()

    repo_root = os.path.dirname(os.path.dirname(__file__))
    reports_dir = os.environ.get('REPORTS_DIR') or os.path.join(repo_root, 'outputs', 'reports')
    os.makedirs(reports_dir, exist_ok=True)

    with open(os.path.join(reports_dir, 'Daily_SAM_Opportunities_Report.md'), 'w', encoding='utf-8') as f:
        f.write('# Daily SAM.gov Opportunities Report\n\n')

        goes, watches, no_goes, rule_watches, pending = [], [], [], [], []
        for r in rows:
            rec = r[8]
            status = r[6]
            if rec == 'GO':
                goes.append(r)
            elif rec == 'WATCH':
                watches.append(r)
            elif rec == 'NO-GO':
                no_goes.append(r)
            elif status == 'Rule-Watch':
                rule_watches.append(r)
            else:
                pending.append(r)

        def write_section(title, items):
            f.write(f'## {title} ({len(items)})\n\n')
            for r in items:
                f.write(f'### [{r[0]}]({r[5]})\n')
                f.write(f'- **Agency:** {r[1]}\n')
                f.write(f'- **NAICS:** {r[2] or ""}\n')
                f.write(f'- **Set-Aside:** {r[3] or ""}\n')
                f.write(f'- **Deadline:** {r[4] or ""}\n')
                f.write(f'- **Rule Score:** {r[7] if r[7] is not None else ""}\n')
                f.write(f'- **Recommendation:** {r[8] or "Pending"}\n')
                f.write(f'- **Win Probability:** {r[9] or ""}\n')
                f.write(f'- **Reasoning:** {r[10] or ""}\n')
                f.write(f'- **Next Step:** {r[13] or ""}\n\n')

        write_section('🎯 GO Opportunities', goes)
        write_section('👀 AI WATCH Opportunities', watches)
        write_section('🟡 Rule WATCH Opportunities', rule_watches)
        write_section('⏳ Pending / Rule-Rejected', pending)

        f.write(f'## ❌ NO-GO Opportunities ({len(no_goes)})\n\n')
        for r in no_goes:
            f.write(f'- [{r[0]}]({r[5]}) - {r[10] or ""}\n')

    headers = [
        'Title', 'Agency', 'NAICS', 'Set-Aside', 'Deadline', 'URL', 'Status', 'Rule Score',
        'Recommendation', 'Win Probability', 'Reasoning', 'Risks', 'Missing Capabilities', 'Suggested Next Step'
    ]
    data_rows = []
    for r in rows:
        data_rows.append([
            r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8] or 'Pending', r[9] or '',
            r[10] or '', parse_jsonish(r[11]), parse_jsonish(r[12]), r[13] or ''
        ])

    with open(os.path.join(reports_dir, 'Master_Opportunities_Summary.csv'), 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(headers)
        for row in data_rows:
            writer.writerow(row)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Opportunities'
    sheet.append(headers)
    for row in data_rows:
        sheet.append(row)
    workbook.save(os.path.join(reports_dir, 'Master_Opportunities_Summary.xlsx'))

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
