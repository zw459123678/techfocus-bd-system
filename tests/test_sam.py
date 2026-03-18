import requests

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36',
    'Accept': 'application/json'
}

url = 'https://sam.gov/api/prod/sgs/v1/search/?index=opp&page=0&sort=-modifiedDate&size=5&mode=search&responseType=json&is_active=true'

print(f"Testing {url}")
response = requests.get(url, headers=headers)
print(f"Status: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    try:
        results = data.get('_embedded', {}).get('results', [])
        print(f"Found {len(results)} results.")
        for r in results:
            print(f"- {r.get('_id')} | {r.get('title')}")
    except Exception as e:
        print(f"Error parsing JSON: {e}")
        print(data.keys())
else:
    print(response.text[:500])
