import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.integrations.emailing import send_summary_email


def main():
    attachments = [
        os.path.join(REPO_ROOT, 'outputs', 'reports', 'Master_Opportunities_Summary.xlsx'),
        os.path.join(REPO_ROOT, 'outputs', 'reports', 'Daily_SAM_Opportunities_Report.md'),
    ]

    subject = 'Updated Daily SAM Report – refilled fields and regenerated outreach tables'
    body = '''Hi,

Attached is the updated Daily SAM report package after reprocessing today's opportunities and regenerating the outreach/report tables.

What was updated:
- Rechecked fixed capture fields
- Applied NAICS fallback extraction where reliable
- Regenerated the XLSX and markdown reports

Note:
Some fields may still remain blank where the source SAM lightweight search payload did not include reliable values and detail re-fetching was blocked by SAM rate limiting / endpoint restrictions.

Best,
TechFocus BD System
'''

    ok = send_summary_email(subject, body, attachments)
    if ok:
        print('UPDATED_REPORT_EMAIL_SENT')
        sys.exit(0)
    print('UPDATED_REPORT_EMAIL_FAILED')
    sys.exit(2)


if __name__ == '__main__':
    main()
