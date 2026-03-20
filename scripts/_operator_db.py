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


def add_user_action(cur, notice_id: str, action: str, owner: str, notes: str = ''):
    cur.execute(
        '''
        INSERT INTO user_actions (notice_id, action, owner, notes)
        VALUES (%s, %s, %s, %s)
        ''',
        (notice_id, action, owner, notes)
    )


def add_transition(cur, notice_id: str, from_status: str, to_status: str, reason: str, actor: str = 'operator'):
    cur.execute(
        '''
        INSERT INTO workflow_transitions (notice_id, from_status, to_status, reason, actor)
        VALUES (%s, %s, %s, %s, %s)
        ''',
        (notice_id, from_status, to_status, reason, actor)
    )
