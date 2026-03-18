import requests
import json
import psycopg2

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36',
    'Accept': 'application/hal+json'
}

def fetch_latest_opportunities(size=5):
    # Testing search without any complex parameters first
    url = f"https://sam.gov/api/prod/sgs/v1/search/?index=opp&page=0&sort=-modifiedDate&size={size}&mode=search&responseType=json&is_active=true"
    print(f"Fetching from SAM API: {url}")
    response = requests.get(url, headers=HEADERS)
    
    if response.status_code != 200:
        print(f"Failed: {response.status_code}")
        print(response.text[:500])
        return []

    data = response.json()
    results = data.get('_embedded', {}).get('results', [])
    print(f"Total results in this page: {len(results)}")
    
    # Let's inspect the first result's raw data
    if results:
        print("First result raw output:")
        print(json.dumps(results[0], indent=2))
        
    return results

if __name__ == "__main__":
    fetch_latest_opportunities()
