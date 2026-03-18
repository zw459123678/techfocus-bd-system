import os
import requests
import base64
import re
import html
from dotenv import load_dotenv

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
DOWNLOADS_DIR = os.path.join(REPO_ROOT, "downloads")

load_dotenv(os.path.join(REPO_ROOT, '.env'))

RESEND_API_KEY = os.getenv("RESEND_API_KEY", "").strip('"')
TO_EMAIL = "maidong1024@gmail.com"
# Resend requires sending from onboarding@resend.dev unless you verify a custom domain
FROM_EMAIL = "SAM.gov Capture <onboarding@resend.dev>"


def clean_description_text(raw_desc):
    """Convert noisy HTML-ish SAM.gov descriptions into readable plain text."""
    if not raw_desc:
        return ""

    text = raw_desc

    # Decode HTML entities first so escaped tags like &lt;p&gt; can be cleaned too.
    text = html.unescape(text)

    # Normalize common structural tags into line breaks before stripping tags.
    text = re.sub(r'(?i)<\s*br\s*/?\s*>', '\n', text)
    text = re.sub(r'(?i)<\s*/\s*p\s*>', '\n\n', text)
    text = re.sub(r'(?i)<\s*p\b[^>]*>', '', text)
    text = re.sub(r'(?i)<\s*/\s*(div|li|tr|h[1-6])\s*>', '\n', text)
    text = re.sub(r'(?i)<\s*(div|li|tr|h[1-6])\b[^>]*>', '', text)

    # Strip normal complete tags.
    text = re.sub(r'<[^>]+>', '', text)

    # Remove malformed/incomplete tag fragments that sometimes appear in source files.
    text = re.sub(r'<[^\n>]*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'</[^\n>]*$', '', text, flags=re.MULTILINE)

    # Normalize whitespace while preserving readable paragraph breaks.
    text = text.replace('\xa0', ' ')
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n[ \t]+', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)

    return text.strip()


def send_opportunity_email(opp_name, opp_folder_path):
    if not RESEND_API_KEY:
        print("Error: RESEND_API_KEY not found in .env")
        return False

    desc_path = os.path.join(opp_folder_path, "opportunity_description.txt")
    
    # Extract opp_id from the folder name
    opp_id = opp_name.split('_')[0]
    sam_url = f"https://sam.gov/opp/{opp_id}/view"
    
    body = f"Here are the details and attachments for the SAM.gov opportunity.\n\n"
    body += f"SAM.gov Link: {sam_url}\n\n"

    if os.path.exists(desc_path):
        with open(desc_path, 'r', encoding='utf-8', errors='ignore') as f:
            raw_desc = f.read()
            clean_desc = clean_description_text(raw_desc)
            if clean_desc:
                body += clean_desc
    
    attachments = []
    total_size = 0
    
    for filename in os.listdir(opp_folder_path):
        if filename.endswith(".pdf"):
            filepath = os.path.join(opp_folder_path, filename)
            size = os.path.getsize(filepath)
            
            # Resend API attachment limit is 40MB total, let's keep it safe at 25MB max
            if total_size + size > 25000000:
                print(f"Skipping {filename} to avoid exceeding API limits.")
                body += f"\nNote: {filename} was omitted because it was too large."
                continue
                
            with open(filepath, 'rb') as f:
                encoded_content = base64.b64encode(f.read()).decode('utf-8')
                
            # Remove the opp_id_ prefix for the email attachment
            display_filename = filename.split('_', 1)[-1] if '_' in filename else filename
            attachments.append({
                "filename": display_filename,
                "content": encoded_content
            })
            print(f"Prepared attachment: {filename}")
            total_size += size

    payload = {
        "from": FROM_EMAIL,
        "to": [TO_EMAIL],
        "subject": f"🎯 SAM.gov GO Opportunity: {opp_name}",
        "text": body,
        "attachments": attachments
    }
    
    headers = {
        "Authorization": f"Bearer {RESEND_API_KEY}",
        "Content-Type": "application/json"
    }

    print("Sending via Resend HTTP API...")
    try:
        response = requests.post("https://api.resend.com/emails", json=payload, headers=headers)
        if response.status_code in [200, 201]:
            print(f"Successfully sent email for: {opp_name}")
            return True
        else:
            print(f"Failed to send email. Status: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        print(f"Exception sending via API: {e}")
        return False

if __name__ == "__main__":
    go_dir = os.path.join(DOWNLOADS_DIR, "GO_Opportunities")
    if not os.path.exists(go_dir):
        print(f"Directory not found: {go_dir}")
        exit()
        
    for item in os.listdir(go_dir):
        item_path = os.path.join(go_dir, item)
        if os.path.isdir(item_path):
            print(f"\nProcessing {item}...")
            send_opportunity_email(item, item_path)
