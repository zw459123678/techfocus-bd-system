import argparse

from _operator_db import add_transition, add_user_action, get_db_conn


def main():
    parser = argparse.ArgumentParser(description='Mark an opportunity as ready to send.')
    parser.add_argument('notice_id')
    parser.add_argument('--owner', default='operator')
    parser.add_argument('--notes', default='')
    args = parser.parse_args()

    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("SELECT workflow_status FROM opportunities WHERE notice_id = %s", (args.notice_id,))
    row = cur.fetchone()
    current = row[0] if row else 'UNDER_REVIEW'

    cur.execute(
        "UPDATE opportunities SET workflow_status = 'READY_TO_SUBMIT', submission_status = 'ready_to_send' WHERE notice_id = %s",
        (args.notice_id,)
    )
    add_user_action(cur, args.notice_id, 'ready_to_send', args.owner, args.notes)
    add_transition(cur, args.notice_id, current, 'READY_TO_SUBMIT', 'manual-ready-to-send')

    conn.commit()
    cur.close()
    conn.close()
    print(f'Marked {args.notice_id} as ready to send')


if __name__ == '__main__':
    main()
