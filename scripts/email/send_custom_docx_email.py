import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.integrations.emailing import send_summary_email


def main(docx_path: str, subject: str, body: str):
    path = Path(docx_path)
    if not path.exists():
        raise FileNotFoundError(docx_path)
    ok = send_summary_email(subject, body, [str(path)])
    print('sent' if ok else 'failed')
    return ok


if __name__ == '__main__':
    if len(sys.argv) < 4:
        print('Usage: python scripts/email/send_custom_docx_email.py <docx_path> <subject> <body>')
        raise SystemExit(1)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
