from scripts.workflow._status_updates import _update_statuses, build_status_parser


def main() -> None:
    args = build_status_parser("Mark an opportunity as submitted").parse_args()
    _update_statuses(
        args.notice_id,
        args.owner,
        args.notes,
        workflow_status="SUBMITTED",
        submission_status="submitted",
        proposal_status="submitted",
        action="mark_submitted",
    )


if __name__ == "__main__":
    main()
