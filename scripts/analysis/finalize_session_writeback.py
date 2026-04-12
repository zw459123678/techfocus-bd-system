#!/usr/bin/env python3
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.proposals.session_writeback_flow import finalize_from_writeback


def main() -> int:
    if len(sys.argv) != 2:
        print('Usage: ./venv/bin/python scripts/analysis/finalize_session_writeback.py <path/to/opportunity.json>')
        return 2

    result = finalize_from_writeback(sys.argv[1], str(REPO_ROOT))
    print(json.dumps({
        'notice_id': result['notice_id'],
        'proposal_docx_path': result['proposal_docx_path'],
        'submission_package': result['submission_package'],
        'validation': result['validation'],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
