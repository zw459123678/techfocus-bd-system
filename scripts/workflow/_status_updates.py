import argparse
import os
import sys
from typing import Optional

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts._operator_db import add_transition, add_user_action, get_db_conn
from app.workflow.outcome_helpers import VALID_OUTCOMES, outcome_to_workflow_status


def _fetch_current_workflow_status(cur, notice_id: str) -> str:
    cur.execute(
        "SELECT COALESCE(workflow_status, 'DISCOVERED') FROM opportunities WHERE notice_id = %s",
        (notice_id,),
    )
    row = cur.fetchone()
    return row[0] if row else "DISCOVERED"


def _update_statuses(
    notice_id: str,
    owner: str,
    notes: str,
    *,
    workflow_status: str,
    submission_status: Optional[str] = None,
    proposal_status: Optional[str] = None,
    action: str,
) -> None:
    conn = get_db_conn()
    cur = conn.cursor()
    try:
        from_status = _fetch_current_workflow_status(cur, notice_id)
        assignments = ["workflow_status = %s"]
        params = [workflow_status]
        if submission_status is not None:
            assignments.append("submission_status = %s")
            params.append(submission_status)
        if proposal_status is not None:
            assignments.append("proposal_status = %s")
            params.append(proposal_status)
        params.append(notice_id)
        cur.execute(
            f"UPDATE opportunities SET {', '.join(assignments)} WHERE notice_id = %s",
            tuple(params),
        )
        add_user_action(cur, notice_id, action, owner, notes)
        add_transition(cur, notice_id, from_status, workflow_status, action, owner or "operator")
        conn.commit()
    finally:
        cur.close()
        conn.close()


def build_status_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("notice_id", help="Opportunity notice_id to update")
    parser.add_argument("--owner", default="operator", help="Operator name recorded in user_actions")
    parser.add_argument("--notes", default="", help="Optional operator notes")
    return parser


def build_outcome_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Log a workflow outcome for an opportunity")
    parser.add_argument("notice_id", help="Opportunity notice_id to update")
    parser.add_argument("outcome", choices=sorted(VALID_OUTCOMES), help="Outcome status to log")
    parser.add_argument("--owner", default="operator", help="Operator name recorded in user_actions")
    parser.add_argument("--notes", default="", help="Optional operator notes")
    parser.add_argument("--submission-type", default="", help="Optional submission type label")
    parser.add_argument("--failure-reason", default="", help="Optional failure reason label")
    parser.add_argument("--agency-feedback", default="", help="Optional agency feedback text")
    parser.add_argument("--estimated-value", default="", help="Optional estimated value text")
    parser.add_argument("--response-received", action="store_true", help="Flag whether agency responded")
    parser.add_argument("--shortlisted", action="store_true", help="Flag whether opportunity was shortlisted")
    return parser


def log_outcome(args: argparse.Namespace) -> None:
    conn = get_db_conn()
    cur = conn.cursor()
    try:
        from_status = _fetch_current_workflow_status(cur, args.notice_id)
        workflow_status = outcome_to_workflow_status(args.outcome)
        cur.execute(
            """
            INSERT INTO opportunity_outcomes (
                notice_id,
                outcome_status,
                submission_type,
                response_received,
                shortlisted,
                estimated_value,
                failure_reason,
                agency_feedback,
                notes
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                args.notice_id,
                args.outcome,
                args.submission_type or None,
                args.response_received,
                args.shortlisted,
                args.estimated_value or None,
                args.failure_reason or None,
                args.agency_feedback or None,
                args.notes or None,
            ),
        )
        cur.execute(
            "UPDATE opportunities SET workflow_status = %s WHERE notice_id = %s",
            (workflow_status, args.notice_id),
        )
        add_user_action(cur, args.notice_id, f"log_outcome:{args.outcome}", args.owner, args.notes)
        add_transition(cur, args.notice_id, from_status, workflow_status, f"log_outcome:{args.outcome}", args.owner or "operator")
        conn.commit()
    finally:
        cur.close()
        conn.close()
