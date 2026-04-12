#!/usr/bin/env python3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.proposals.session_writeback_flow import create_writeback_template_from_opportunity_json


def main() -> int:
    if len(sys.argv) != 2:
        print('Usage: ./venv/bin/python scripts/analysis/create_session_writeback_template.py <path/to/opportunity.json>')
        return 2

    opportunity_path = Path(sys.argv[1]).resolve()
    if not opportunity_path.exists():
        print(f'Not found: {opportunity_path}')
        return 2

    path, _payload = create_writeback_template_from_opportunity_json(str(opportunity_path))
    print(path)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
