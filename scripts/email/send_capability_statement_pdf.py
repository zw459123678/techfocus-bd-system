import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.integrations.emailing import send_summary_email


def main():
    pdf_path = "/Users/zengle/.openclaw/workspace/pdf_out/TechFocusLLC_Capability_Statement_SourcesSought.pdf"
    if not os.path.exists(pdf_path):
        print(f"PDF not found: {pdf_path}")
        sys.exit(1)

    subject = "Capability Statement Submission – TechFocus LLC – Sources Sought"
    body = """Dear Sir/Madam,

Attached is TechFocus LLC's Capability Statement for your review.

Please let us know if any additional information is needed.

Respectfully,
Dr. Lijuan Wang
President, TechFocus LLC
lwang@techfocususa.com
304-906-8124
techfocususa.com
"""

    ok = send_summary_email(subject, body, [pdf_path])
    if ok:
        print("EMAIL_SENT")
        sys.exit(0)
    print("EMAIL_FAILED")
    sys.exit(2)


if __name__ == "__main__":
    main()
