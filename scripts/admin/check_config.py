import os
import sys

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.common.runtime_admin import summarize_check_results, validate_runtime_configuration


def main() -> int:
    checks = validate_runtime_configuration()
    for check in checks:
        print(f"[{check['level'].upper()}] {check['message']}")

    summary = summarize_check_results(checks)
    print(
        "Summary: "
        f"{summary['ok']} ok, "
        f"{summary['warning']} warning, "
        f"{summary['error']} error"
    )
    return 1 if summary["error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
