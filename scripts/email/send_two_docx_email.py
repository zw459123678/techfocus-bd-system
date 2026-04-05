import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.integrations.emailing import send_summary_email


if __name__ == '__main__':
    if len(sys.argv) < 5:
        print('Usage: python scripts/send_two_docx_email.py <docx1> <docx2> <subject> <body>')
        raise SystemExit(1)
    docx1, docx2, subject, body = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    for p in [docx1, docx2]:
        if not Path(p).exists():
            raise FileNotFoundError(p)
    ok = send_summary_email(subject, body, [docx1, docx2])
    print('sent' if ok else 'failed')
