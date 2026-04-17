import argparse
import os
import sys

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.common.runtime_admin import cleanup_runtime_dirs


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean generated runtime artifacts and recreate empty runtime directories.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be cleaned without deleting anything")
    parser.add_argument("--force", action="store_true", help="Actually delete runtime artifacts")
    parser.add_argument(
        "--include-session-writeback",
        action="store_true",
        help="Also remove SESSION_WRITEBACK_DIR contents",
    )
    args = parser.parse_args()
    dry_run = args.dry_run or not args.force

    cleaned = cleanup_runtime_dirs(
        dry_run=dry_run,
        force=args.force,
        include_session_writeback=args.include_session_writeback,
    )
    prefix = "would-clean" if dry_run else "cleaned"
    for path in cleaned:
        print(f"{prefix}: {path}")
    if dry_run and not args.force:
        print("No files were deleted. Re-run with --force to clean runtime artifacts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
