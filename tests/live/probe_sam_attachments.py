import requests
import json

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/hal+json'
}

opp_id = "250caaafafff4bc78a6a70ff39eeee39" # FDIC tool
url = f"https://sam.gov/api/prod/opps/v2/opportunities/{opp_id}"

print(f"Fetching details for {opp_id}...")
res = requests.get(url, headers=HEADERS)
if res.status_code == 200:
    data = res.json()
    # Let's see if there are attachments
    attachments = data.get('data', {}).get('attachments', [])
    print(f"Found {len(attachments)} attachments.")
    if attachments:
        print(json.dumps(attachments, indent=2))
    
    links = data.get('data', {}).get('links', [])
    print(f"Found {len(links)} links.")
    if links:
        print(json.dumps(links, indent=2))
        
    # Sometimes it's inside 'document' or 'solicitation'
    print("\nLooking for 'document' keys:")
    print("Keys in data:", data.get('data', {}).keys())
    
else:
    print("Failed")
