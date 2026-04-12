from scripts.workflow._status_updates import _update_statuses, build_status_parser


def main() -> None:
    args = build_status_parser("Mark an opportunity as ready for human review").parse_args()
    _update_statuses(
        args.notice_id,
        args.owner,
        args.notes,
        workflow_status="UNDER_REVIEW",
        submission_status="ready_for_review",
        proposal_status="draft_generated",
        action="mark_reviewed",
    )


if __name__ == "__main__":
    main()
