import requests
import json

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/hal+json'
}

opp_id = "250caaafafff4bc78a6a70ff39eeee39"

# The attachments endpoint might be separate in v2 API.
url = f"https://sam.gov/api/prod/opps/v3/opportunities/{opp_id}/resources"
print(f"Fetching resources for {opp_id}...")
res = requests.get(url, headers=HEADERS)
print(res.status_code)
if res.status_code == 200:
    print(json.dumps(res.json(), indent=2))
else:
    print(res.text)
