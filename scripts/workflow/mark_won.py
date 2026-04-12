import argparse
from scripts.workflow._status_updates import log_outcome


def main() -> None:
    parser = argparse.ArgumentParser(description="Mark an opportunity as won")
    parser.add_argument("notice_id", help="Opportunity notice_id to update")
    parser.add_argument("--owner", default="operator", help="Operator name recorded in user_actions")
    parser.add_argument("--notes", default="", help="Optional operator notes")
    parser.add_argument("--submission-type", default="", help="Optional submission type label")
    parser.add_argument("--estimated-value", default="", help="Optional estimated value text")
    parser.add_argument("--response-received", action="store_true", help="Flag whether agency responded")
    parser.add_argument("--shortlisted", action="store_true", help="Flag whether opportunity was shortlisted")
    args = parser.parse_args()
    args.outcome = "WON"
    args.failure_reason = ""
    args.agency_feedback = ""
    log_outcome(args)


if __name__ == "__main__":
    main()
