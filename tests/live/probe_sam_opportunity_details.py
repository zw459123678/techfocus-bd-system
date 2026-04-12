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
data = res.json()
print(json.dumps(data, indent=2))
