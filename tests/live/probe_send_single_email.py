import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.integrations.emailing import DOWNLOADS_DIR, send_opportunity_email


def probe_send():
    go_dir = os.path.join(DOWNLOADS_DIR, "GO_Opportunities")
    if not os.path.exists(go_dir):
        print(f"Directory not found: {go_dir}")
        return
        
    for item in os.listdir(go_dir):
        item_path = os.path.join(go_dir, item)
        if os.path.isdir(item_path):
            print(f"\nSending test email for: {item}")
            send_opportunity_email(item, item_path)
            print("Stopping after one test.")
            break

if __name__ == "__main__":
    probe_send()
