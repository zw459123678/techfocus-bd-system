from scripts.workflow._status_updates import _update_statuses, build_status_parser


def main() -> None:
    args = build_status_parser("Mark an opportunity as ready to send").parse_args()
    _update_statuses(
        args.notice_id,
        args.owner,
        args.notes,
        workflow_status="READY_TO_SUBMIT",
        submission_status="ready_to_send",
        proposal_status="package_ready",
        action="mark_ready_to_send",
    )


if __name__ == "__main__":
    main()
