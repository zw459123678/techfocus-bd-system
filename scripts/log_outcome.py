import argparse
import os
import sys

import psycopg2

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def get_db_conn():
    return psycopg2.connect(
        dbname='sam_opportunities', user='techfocus', password='techfocus_pass', host='localhost', port='5432'
    )


VALID_OUTCOMES = {
    'NO_RESPONSE', 'ELIMINATED_NON_COMPLIANT', 'ELIMINATED_TECHNICAL', 'ELIMINATED_PRICE',
    'SHORTLISTED', 'INVITED_TO_NEXT_STEP', 'WON', 'LOST', 'LOST_TO_INCUMBENT', 'LOST_UNKNOWN'
}


def main():
    parser = argparse.ArgumentParser(description='Log an opportunity outcome into the BD system.')
    parser.add_argument('notice_id')
    parser.add_argument('outcome_status')
    parser.add_argument('--submission-type', default='manual')
    parser.add_argument('--response-received', action='store_true')
    parser.add_argument('--shortlisted', action='store_true')
    parser.add_argument('--estimated-value', default='')
    parser.add_argument('--failure-reason', default='')
    parser.add_argument('--agency-feedback', default='')
    parser.add_argument('--notes', default='')
    args = parser.parse_args()

    outcome = args.outcome_status.upper().strip()
    if outcome not in VALID_OUTCOMES:
        raise SystemExit(f'Invalid outcome_status: {outcome}. Valid: {sorted(VALID_OUTCOMES)}')

    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO opportunity_outcomes
        (notice_id, outcome_status, submission_type, response_received, shortlisted, estimated_value, failure_reason, agency_feedback, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''',
        (
            args.notice_id,
            outcome,
            args.submission_type,
            args.response_received,
            args.shortlisted,
            args.estimated_value,
            args.failure_reason,
            args.agency_feedback,
            args.notes,
        )
    )

    workflow_status = 'PENDING'
    if outcome == 'WON':
        workflow_status = 'WON'
    elif outcome in {'LOST', 'LOST_TO_INCUMBENT', 'LOST_UNKNOWN', 'ELIMINATED_NON_COMPLIANT', 'ELIMINATED_TECHNICAL', 'ELIMINATED_PRICE'}:
        workflow_status = 'LOST'
    elif outcome in {'SHORTLISTED', 'INVITED_TO_NEXT_STEP'}:
        workflow_status = 'PENDING'

    cur.execute(
        "UPDATE opportunities SET workflow_status = %s, submission_status = 'submitted' WHERE notice_id = %s",
        (workflow_status, args.notice_id)
    )
    cur.execute(
        '''
        INSERT INTO workflow_transitions (notice_id, from_status, to_status, reason, actor)
        VALUES (%s, %s, %s, %s, %s)
        ''',
        (args.notice_id, 'SUBMITTED', workflow_status, f'outcome:{outcome}', 'operator')
    )

    conn.commit()
    cur.close()
    conn.close()
    print(f'Logged outcome {outcome} for {args.notice_id}')


if __name__ == '__main__':
    main()
