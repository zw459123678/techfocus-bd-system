"""Manual/debug-only helper for one-off attachment download inspection.

Prefer the maintained pipeline flow for production ingestion.
"""

import requests
import fitz
import os

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': '*/*'
}

opp_id = "250caaafafff4bc78a6a70ff39eeee39"
files = [
    {"name": "CORHQ-26-Q-0073-P0001.pdf", "resource_id": "9379e5b8365a4373ae767716722fc61b"},
    {"name": "CORHQ-26-Q-0073 Updated.pdf", "resource_id": "27dfda36ffa342fbbe934ded0fa8e99f"},
    {"name": "CORHQ-26-Q-0073.pdf", "resource_id": "9a19c38d0a2b4a79b169e3b18033ac84"}
]

os.makedirs("downloads", exist_ok=True)

for f in files:
    # SAM's standard v3 download endpoint
    download_url = f"https://sam.gov/api/prod/opps/v3/opportunities/resources/files/{f['resource_id']}/download"
    filepath = os.path.join("downloads", f["name"])
    
    print(f"\n📥 Downloading: {f['name']}")
    res = requests.get(download_url, headers=HEADERS)
    
    if res.status_code == 200:
        with open(filepath, 'wb') as pdf_file:
            pdf_file.write(res.content)
        print(f"✅ Saved to {filepath} ({len(res.content)} bytes)")
        
        # Analyze with PyMuPDF
        try:
            doc = fitz.open(filepath)
            print(f"📄 Pages: {doc.page_count}")
            # Extract text from the first two pages to get the gist
            text = ""
            for i in range(min(2, doc.page_count)):
                text += doc.load_page(i).get_text()
            
            # Clean up newlines and print a snippet
            snippet = " ".join(text.split())[:800]
            print(f"📝 Text Snippet (First 800 chars):\n{snippet}...")
            doc.close()
        except Exception as e:
            print(f"❌ Error analyzing PDF: {e}")
    else:
        print(f"❌ Failed to download. Status: {res.status_code}")
