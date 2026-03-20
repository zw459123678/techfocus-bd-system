import json
import os

import psycopg2
from openpyxl import Workbook
from openpyxl.styles import Font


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
            o.notice_type,
            o.go_type,
            o.tier,
            o.workflow_status,
            o.naics_code,
            o.set_aside,
            o.deadline,
            o.url,
            o.status,
            s.total_score,
            s.rule_score,
            s.recommendation,
            s.win_probability,
            s.reason,
            s.risks,
            s.missing_capabilities,
            s.suggested_next_step
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        ORDER BY COALESCE(s.total_score, s.rule_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC;
    ''')
    rows = cur.fetchall()

    repo_root = os.path.dirname(os.path.dirname(__file__))
    reports_dir = os.environ.get('REPORTS_DIR') or os.path.join(repo_root, 'outputs', 'reports')
    os.makedirs(reports_dir, exist_ok=True)

    with open(os.path.join(reports_dir, 'Daily_SAM_Opportunities_Report.md'), 'w', encoding='utf-8') as f:
        f.write('# Daily SAM.gov Opportunities Report\n\n')

        goes, watches, no_goes, rule_watches, pending = [], [], [], [], []
        for r in rows:
            rec = r[13]
            status = r[10]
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
                f.write(f'### [{r[0]}]({r[9]})\n')
                f.write(f'- **Agency:** {r[1]}\n')
                f.write(f'- **Notice Type:** {r[2] or ""}\n')
                f.write(f'- **GO Type:** {r[3] or ""}\n')
                f.write(f'- **Tier:** {r[4] or ""}\n')
                f.write(f'- **Workflow Status:** {r[5] or ""}\n')
                f.write(f'- **NAICS:** {r[6] or ""}\n')
                f.write(f'- **Set-Aside:** {r[7] or ""}\n')
                f.write(f'- **Deadline:** {r[8] or ""}\n')
                f.write(f'- **Total Score:** {r[11] if r[11] is not None else ""}\n')
                f.write(f'- **Rule Score:** {r[12] if r[12] is not None else ""}\n')
                f.write(f'- **Recommendation:** {r[13] or "Pending"}\n')
                f.write(f'- **Win Probability:** {r[14] or ""}\n')
                f.write(f'- **Reasoning:** {r[15] or ""}\n')
                f.write(f'- **Next Step:** {r[18] or ""}\n\n')

        write_section('🎯 GO Opportunities', goes)
        write_section('👀 AI WATCH Opportunities', watches)
        write_section('🟡 Rule WATCH Opportunities', rule_watches)
        write_section('⏳ Pending / Rule-Rejected', pending)

        f.write(f'## ❌ NO-GO Opportunities ({len(no_goes)})\n\n')
        for r in no_goes:
            f.write(f'- [{r[0]}]({r[9]}) - Score: {r[11] if r[11] is not None else ""} - {r[15] or ""}\n')

    headers = [
        'Title', 'Agency', 'Notice Type', 'GO Type', 'Tier', 'Workflow Status', 'NAICS', 'Set-Aside', 'Deadline', 'URL', 'Status', 'Total Score', 'Rule Score',
        'Recommendation', 'Win Probability', 'Reasoning', 'Risks', 'Missing Capabilities', 'Suggested Next Step'
    ]
    data_rows = []
    for r in rows:
        data_rows.append([
            r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], r[13] or 'Pending', r[14] or '',
            r[15] or '', parse_jsonish(r[16]), parse_jsonish(r[17]), r[18] or ''
        ])

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Opportunities'
    sheet.append(headers)
    for row in data_rows:
        sheet.append(row)
    for cell in sheet[1]:
        cell.font = Font(bold=True)

    dashboard = workbook.create_sheet('Dashboard')
    dashboard.append(['Metric', 'Value'])
    for cell in dashboard[1]:
        cell.font = Font(bold=True)

    cur.execute("SELECT COUNT(*) FROM opportunities")
    total_opps = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE go_type = 'GO_BID'")
    go_bid_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE go_type = 'GO_CAPTURE'")
    go_capture_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE tier = 'MUST_BID'")
    must_bid_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE tier = 'FAST_BID'")
    fast_bid_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE deadline IS NOT NULL AND deadline <= CURRENT_DATE + INTERVAL '7 days'")
    due_next_7 = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM generated_docs WHERE created_at::date = CURRENT_DATE")
    docs_today = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE submission_status = 'submitted'")
    submitted_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE submission_status = 'ready_for_review'")
    review_queue_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunities WHERE submission_status = 'ready_to_send'")
    ready_to_send_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunity_outcomes WHERE outcome_status = 'WON'")
    won_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM opportunity_outcomes WHERE outcome_status = 'LOST'")
    lost_count = cur.fetchone()[0]

    dashboard_rows = [
        ['Total opportunities', total_opps],
        ['GO_BID count', go_bid_count],
        ['GO_CAPTURE count', go_capture_count],
        ['MUST_BID count', must_bid_count],
        ['FAST_BID count', fast_bid_count],
        ['Due in next 7 days', due_next_7],
        ['Proposals generated today', docs_today],
        ['Ready for review', review_queue_count],
        ['Ready to send', ready_to_send_count],
        ['Submissions tracked', submitted_count],
        ['Wins logged', won_count],
        ['Losses logged', lost_count],
    ]
    for row in dashboard_rows:
        dashboard.append(row)

    outcomes = workbook.create_sheet('Outcomes')
    outcomes_headers = ['Notice ID', 'Outcome Status', 'Submission Type', 'Response Received', 'Shortlisted', 'Estimated Value', 'Failure Reason', 'Agency Feedback', 'Notes', 'Logged At']
    outcomes.append(outcomes_headers)
    for cell in outcomes[1]:
        cell.font = Font(bold=True)
    cur.execute('''
        SELECT notice_id, outcome_status, submission_type, response_received, shortlisted, estimated_value, failure_reason, agency_feedback, notes, logged_at
        FROM opportunity_outcomes
        ORDER BY logged_at DESC
    ''')
    for row in cur.fetchall():
        outcomes.append(list(row))

    review_queue = workbook.create_sheet('Review_Queue')
    review_headers = ['Title', 'Agency', 'GO Type', 'Tier', 'Workflow Status', 'Submission Status', 'Deadline', 'URL', 'Recommendation', 'Total Score']
    review_queue.append(review_headers)
    for cell in review_queue[1]:
        cell.font = Font(bold=True)
    cur.execute('''
        SELECT o.title, o.agency, o.go_type, o.tier, o.workflow_status, o.submission_status, o.deadline, o.url, s.recommendation, s.total_score
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        WHERE o.submission_status = 'ready_for_review'
        ORDER BY COALESCE(s.total_score, 0) DESC, o.deadline ASC NULLS LAST
    ''')
    for row in cur.fetchall():
        review_queue.append(list(row))

    ready_to_send = workbook.create_sheet('Ready_To_Send')
    send_headers = ['Title', 'Agency', 'GO Type', 'Tier', 'Workflow Status', 'Submission Status', 'Deadline', 'URL', 'Recommendation', 'Total Score']
    ready_to_send.append(send_headers)
    for cell in ready_to_send[1]:
        cell.font = Font(bold=True)
    cur.execute('''
        SELECT o.title, o.agency, o.go_type, o.tier, o.workflow_status, o.submission_status, o.deadline, o.url, s.recommendation, s.total_score
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        WHERE o.submission_status = 'ready_to_send'
        ORDER BY COALESCE(s.total_score, 0) DESC, o.deadline ASC NULLS LAST
    ''')
    for row in cur.fetchall():
        ready_to_send.append(list(row))

    transitions = workbook.create_sheet('Workflow_Transitions')
    transition_headers = ['Notice ID', 'From Status', 'To Status', 'Reason', 'Actor', 'Transitioned At']
    transitions.append(transition_headers)
    for cell in transitions[1]:
        cell.font = Font(bold=True)
    cur.execute('''
        SELECT notice_id, from_status, to_status, reason, actor, transitioned_at
        FROM workflow_transitions
        ORDER BY transitioned_at DESC
    ''')
    for row in cur.fetchall():
        transitions.append(list(row))

    workbook.save(os.path.join(reports_dir, 'Master_Opportunities_Summary.xlsx'))

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
