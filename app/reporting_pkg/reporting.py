import json
import os

import psycopg2
from openpyxl import Workbook
from openpyxl.styles import Font

from app.reporting_pkg.report_queries import count_metric, fetch_opportunity_rows, fetch_outcomes, fetch_ready_to_send, fetch_review_queue, fetch_transitions


def display_go_type(value):
    mapping = {
        'GO_BID': 'GO-BID',
        'GO_CAPTURE': 'GO-CAPTURE',
        'GO_INTEL': 'GO-INTEL',
        'NO_GO': 'NO-GO',
    }
    return mapping.get(value, value or '')


def display_tier(value):
    return value or ''


def parse_jsonish(value):
    try:
        loaded = json.loads(value) if isinstance(value, str) else value
        if isinstance(loaded, list):
            return ", ".join(str(x) for x in loaded)
        if isinstance(loaded, dict):
            return json.dumps(loaded, ensure_ascii=False)
        return str(loaded or "")
    except Exception:
        return str(value or "")


def parse_requirements(value):
    try:
        loaded = json.loads(value) if isinstance(value, str) else (value or {})
    except Exception:
        loaded = {}
    return {
        'clearance_required': loaded.get('clearance_required', ''),
        'response_type': loaded.get('response_type', ''),
        'incumbent_risk': loaded.get('incumbent_risk', ''),
        'capability_keywords': ', '.join(loaded.get('capability_keywords', []) or []),
    }


def format_win_probability(label, value):
    if value is None or value == '':
        return label or ''
    try:
        return f"{float(value):.2f} ({label or 'N/A'})"
    except Exception:
        return str(label or value or '')


def main():
    conn = psycopg2.connect(dbname='sam_opportunities', user='techfocus', password='techfocus_pass', host='localhost', port='5432')
    cur = conn.cursor()
    rows = fetch_opportunity_rows(cur)

    repo_root = os.path.dirname(os.path.dirname(__file__))
    reports_dir = os.environ.get('REPORTS_DIR') or os.path.join(repo_root, 'outputs', 'reports')
    os.makedirs(reports_dir, exist_ok=True)

    with open(os.path.join(reports_dir, 'Daily_SAM_Opportunities_Report.md'), 'w', encoding='utf-8') as f:
        f.write('# Daily SAM.gov Opportunities Report\n\n')

        goes, watches, no_goes, rule_watches, pending = [], [], [], [], []
        for r in rows:
            rec = r[28]
            status = r[16]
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
                req = parse_requirements(r[25])
                f.write(f'### [{r[3]}]({r[15]})\n')
                f.write(f'- **Opportunity ID:** {r[0] or ""}\n')
                f.write(f'- **Notice ID:** {r[1] or ""}\n')
                f.write(f'- **Solicitation Number:** {r[2] or ""}\n')
                f.write(f'- **Agency:** {r[4] or ""}\n')
                f.write(f'- **Sub-Agency:** {r[5] or ""}\n')
                f.write(f'- **Office:** {r[6] or ""}\n')
                f.write(f'- **Notice Type:** {r[7] or ""}\n')
                f.write(f'- **Classification:** {display_go_type(r[8])} | {display_tier(r[9])}\n')
                f.write(f'- **GO Type:** {display_go_type(r[8])}\n')
                f.write(f'- **Tier:** {display_tier(r[9])}\n')
                f.write(f'- **Workflow Status:** {r[10] or ""}\n')
                f.write(f'- **Source Status:** {r[17] or ""}\n')
                f.write(f'- **Pipeline Status:** {r[18] or ""}\n')
                f.write(f'- **NAICS:** {r[11] or ""}\n')
                f.write(f'- **PSC:** {r[12] or ""}\n')
                f.write(f'- **Set-Aside:** {r[13] or ""}\n')
                f.write(f'- **Deadline:** {r[14] or ""}\n')
                f.write(f'- **Contract Type:** {r[21] or ""}\n')
                f.write(f'- **Place of Performance:** {r[22] or ""}\n')
                f.write(f'- **Assigned To:** {r[20] or ""}\n')
                f.write(f'- **Clearance Required:** {req["clearance_required"]}\n')
                f.write(f'- **Response Type:** {req["response_type"]}\n')
                f.write(f'- **Incumbent Risk:** {req["incumbent_risk"]}\n')
                f.write(f'- **Capability Keywords:** {req["capability_keywords"]}\n')
                f.write(f'- **Total Score:** {r[26] if r[26] is not None else ""}\n')
                f.write(f'- **Rule Score:** {r[27] if r[27] is not None else ""}\n')
                f.write(f'- **Recommendation:** {r[28] or "Pending"}\n')
                f.write(f'- **Win Probability:** {format_win_probability(r[29], r[30])}\n')
                f.write(f'- **Capability Fit:** {r[31] if r[31] is not None else ""}/25\n')
                f.write(f'- **Accessibility:** {r[32] if r[32] is not None else ""}/20\n')
                f.write(f'- **Agency Fit:** {r[33] if r[33] is not None else ""}/15\n')
                f.write(f'- **Competition Risk:** {r[34] if r[34] is not None else ""}/10\n')
                f.write(f'- **Timing / Actionability:** {r[35] if r[35] is not None else ""}/10\n')
                f.write(f'- **Contract Type Fit:** {r[36] if r[36] is not None else ""}/10\n')
                f.write(f'- **Strategic Value:** {r[37] if r[37] is not None else ""}/10\n')
                f.write(f'- **Reasoning:** {r[38] or ""}\n')
                f.write(f'- **Next Step:** {r[41] or ""}\n\n')

        write_section('🎯 GO Opportunities', goes)
        write_section('👀 AI WATCH Opportunities', watches)
        write_section('🟡 Rule WATCH Opportunities', rule_watches)
        write_section('⏳ Pending / Rule-Rejected', pending)

        f.write(f'## ❌ NO-GO Opportunities ({len(no_goes)})\n\n')
        for r in no_goes:
            f.write(f'- [{r[3]}]({r[15]}) - Score: {r[26] if r[26] is not None else ""} - {r[38] or ""}\n')

    headers = [
        'Opportunity ID', 'Notice ID', 'Solicitation Number', 'Title', 'Agency', 'Sub-Agency', 'Office', 'Notice Type', 'GO Type', 'Tier', 'Workflow Status',
        'NAICS', 'PSC', 'Set-Aside', 'Deadline', 'URL', 'Status', 'Source Status', 'Pipeline Status', 'Source Record ID', 'Assigned To',
        'Contract Type', 'Place of Performance', 'Raw Description', 'Normalized Description', 'Parsed Requirements',
        'Total Score', 'Rule Score', 'Recommendation', 'Win Probability Band', 'Win Probability Value', 'Capability Fit', 'Accessibility', 'Agency Fit', 'Competition Risk', 'Timing / Actionability', 'Contract Type Fit', 'Strategic Value', 'Reasoning', 'Risks', 'Missing Capabilities', 'Suggested Next Step'
    ]
    data_rows = []
    for r in rows:
        data_rows.append([
            r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], display_go_type(r[8]), display_tier(r[9]), r[10],
            r[11], r[12], r[13], r[14], r[15], r[16], r[17], r[18], r[19], r[20],
            r[21], r[22], r[23], r[24], parse_jsonish(r[25]),
            r[26], r[27], r[28] or 'Pending', r[29] or '', r[30] or '', r[31] or '', r[32] or '', r[33] or '', r[34] or '', r[35] or '', r[36] or '', r[37] or '',
            r[38] or '', parse_jsonish(r[39]), parse_jsonish(r[40]), r[41] or ''
        ])

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Opportunities'
    sheet.append(headers)
    for row in data_rows:
        sheet.append(row)
    for cell in sheet[1]:
        cell.font = Font(bold=True)

    review_queue = workbook.create_sheet('Review_Queue')
    review_headers = ['Title', 'Agency', 'GO Type', 'Tier', 'Workflow Status', 'Submission Status', 'Deadline', 'URL', 'Recommendation', 'Total Score']
    review_queue.append(review_headers)
    for cell in review_queue[1]:
        cell.font = Font(bold=True)
    review_rows = list(fetch_review_queue(cur))
    if review_rows:
        for row in review_rows:
            review_queue.append(list(row))
    else:
        review_queue.append(['No rows currently in ready_for_review state. This queue is for opportunities that should be reviewed by a human before sending or further pursuit.'] + [''] * (len(review_headers) - 1))

    dashboard = workbook.create_sheet('Dashboard')
    dashboard.append(['Metric', 'Value'])
    for cell in dashboard[1]:
        cell.font = Font(bold=True)

    total_opps = count_metric(cur, "SELECT COUNT(*) FROM opportunities")
    go_bid_count = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE go_type = 'GO_BID'")
    go_capture_count = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE go_type = 'GO_CAPTURE'")
    must_bid_count = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE tier = 'MUST_BID'")
    fast_bid_count = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE tier = 'FAST_BID'")
    due_next_7 = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE deadline IS NOT NULL AND deadline <= CURRENT_DATE + INTERVAL '7 days'")
    docs_today = count_metric(cur, "SELECT COUNT(*) FROM generated_docs WHERE created_at::date = CURRENT_DATE")
    submitted_count = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE submission_status = 'submitted'")
    review_queue_count = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE submission_status = 'ready_for_review'")
    ready_to_send_count = count_metric(cur, "SELECT COUNT(*) FROM opportunities WHERE submission_status = 'ready_to_send'")
    won_count = count_metric(cur, "SELECT COUNT(*) FROM opportunity_outcomes WHERE outcome_status = 'WON'")
    lost_count = count_metric(cur, "SELECT COUNT(*) FROM opportunity_outcomes WHERE outcome_status = 'LOST'")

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
    outcome_rows = list(fetch_outcomes(cur))
    if outcome_rows:
        for row in outcome_rows:
            outcomes.append(list(row))
    else:
        outcomes.append(['No outcomes logged yet. This sheet will populate when wins/losses or post-submission outcomes are recorded.'] + [''] * (len(outcomes_headers) - 1))

    ready_to_send = workbook.create_sheet('Ready_To_Send')
    send_headers = ['Title', 'Agency', 'GO Type', 'Tier', 'Workflow Status', 'Submission Status', 'Deadline', 'URL', 'Recommendation', 'Total Score']
    ready_to_send.append(send_headers)
    for cell in ready_to_send[1]:
        cell.font = Font(bold=True)
    ready_rows = list(fetch_ready_to_send(cur))
    if ready_rows:
        for row in ready_rows:
            ready_to_send.append(list(row))
    else:
        ready_to_send.append(['No rows currently in ready_to_send state. This sheet is for opportunities cleared for outbound submission or send-ready action.'] + [''] * (len(send_headers) - 1))

    transitions = workbook.create_sheet('Workflow_Transitions')
    transition_headers = ['Notice ID', 'From Status', 'To Status', 'Reason', 'Actor', 'Transitioned At']
    transitions.append(transition_headers)
    for cell in transitions[1]:
        cell.font = Font(bold=True)
    transition_rows = list(fetch_transitions(cur))
    if transition_rows:
        for row in transition_rows:
            transitions.append(list(row))
    else:
        transitions.append(['No workflow transitions logged yet. This sheet records status changes over time.'] + [''] * (len(transition_headers) - 1))

    canonical = workbook.create_sheet('Canonical_View')
    canonical_headers = ['Opportunity ID', 'Title', 'Agency', 'Solicitation Number', 'GO Type', 'Tier', 'PSC', 'Source Status', 'Pipeline Status', 'Assigned To', 'Clearance Required', 'Response Type', 'Incumbent Risk', 'Capability Keywords', 'Total Score', 'Recommendation', 'URL']
    canonical.append(canonical_headers)
    for cell in canonical[1]:
        cell.font = Font(bold=True)
    for r in rows:
        req = parse_requirements(r[25])
        canonical.append([
            r[0], r[3], r[4], r[2], display_go_type(r[8]), display_tier(r[9]), r[12], r[17], r[18], r[20], req['clearance_required'], req['response_type'], req['incumbent_risk'], req['capability_keywords'], r[26], r[28], r[15]
        ])

    workbook.save(os.path.join(reports_dir, 'Master_Opportunities_Summary.xlsx'))

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
