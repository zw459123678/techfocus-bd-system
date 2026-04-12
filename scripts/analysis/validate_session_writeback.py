#!/usr/bin/env python3
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.proposals.session_writeback_flow import validate_writeback_payload


def main() -> int:
    if len(sys.argv) != 2:
        print('Usage: ./venv/bin/python scripts/analysis/validate_session_writeback.py <path/to/writeback.json>')
        return 2

    payload = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    result = validate_writeback_payload(payload)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
