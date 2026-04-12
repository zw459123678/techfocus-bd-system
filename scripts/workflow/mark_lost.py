import argparse

from scripts.workflow._status_updates import log_outcome


def main() -> None:
    parser = argparse.ArgumentParser(description="Mark an opportunity as lost")
    parser.add_argument("notice_id", help="Opportunity notice_id to update")
    parser.add_argument(
        "--outcome",
        default="LOST",
        choices=["LOST", "LOST_TO_INCUMBENT", "LOST_UNKNOWN", "ELIMINATED_NON_COMPLIANT", "ELIMINATED_TECHNICAL", "ELIMINATED_PRICE"],
        help="Specific loss outcome to log",
    )
    parser.add_argument("--owner", default="operator", help="Operator name recorded in user_actions")
    parser.add_argument("--notes", default="", help="Optional operator notes")
    parser.add_argument("--submission-type", default="", help="Optional submission type label")
    parser.add_argument("--failure-reason", default="", help="Optional failure reason label")
    parser.add_argument("--agency-feedback", default="", help="Optional agency feedback text")
    parser.add_argument("--estimated-value", default="", help="Optional estimated value text")
    parser.add_argument("--response-received", action="store_true", help="Flag whether agency responded")
    parser.add_argument("--shortlisted", action="store_true", help="Flag whether opportunity was shortlisted")
    log_outcome(parser.parse_args())


if __name__ == "__main__":
    main()
