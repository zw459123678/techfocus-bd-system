from scripts.workflow._status_updates import build_outcome_parser, log_outcome


def main() -> None:
    log_outcome(build_outcome_parser().parse_args())


if __name__ == "__main__":
    main()
