import os
import sys

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.common.runtime_admin import bootstrap_runtime_dirs


def main() -> int:
    created = bootstrap_runtime_dirs()
    for path in created:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
