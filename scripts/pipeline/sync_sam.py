import requests
import json
import psycopg2
from datetime import datetime

# DB Connection
def get_db_conn():
    return psycopg2.connect(
        dbname="sam_opportunities", user="techfocus", password="techfocus_pass",
        host="localhost", port="5432"
    )

# Hard Filter Rules
TARGET_NAICS = ['541511', '541512', '541513', '541519', '541330', '541715', '518210']

# The headers from the 2022 script + the fix for the 406 error
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/hal+json'
}

def fetch_latest_opportunities(size=50):
    url = f"https://sam.gov/api/prod/sgs/v1/search/?index=opp&page=0&sort=-modifiedDate&size={size}&mode=search&is_active=true"
    print(f"Fetching from SAM API: {url}")
    response = requests.get(url, headers=HEADERS)
    
    if response.status_code != 200:
        print(f"Failed: {response.status_code}")
        print(response.text)
        return []

    data = response.json()
    results = data.get('_embedded', {}).get('results', [])
    print(f"Found {len(results)} recent opportunities.")
    return results

def fetch_details(opp_id):
    url = f"https://sam.gov/api/prod/opps/v2/opportunities/{opp_id}"
    res = requests.get(url, headers=HEADERS)
    if res.status_code == 200:
        return res.json()
    return None

def process_and_save(results):
    conn = get_db_conn()
    cur = conn.cursor()
    saved = 0
    
    for r in results:
        opp_id = r.get('_id')
        notice_id = r.get('solicitationNumber') or opp_id
        title = r.get('title')
        updated_date_str = r.get('modifiedDate')
        
        # Details lookup (to get NAICS, Set-Aside, Description)
        details = fetch_details(opp_id)
        if not details:
            continue
            
        data = details.get('data', {})
        solicitation = data.get('solicitation', {})
        
        # Extract NAICS
        naics = None
        naics_list = data.get('naics', [])
        if naics_list and isinstance(naics_list, list) and len(naics_list) > 0:
            codes = naics_list[0].get('code', [])
            if codes:
                naics = str(codes[0])
                
        # Hard Filter Rule 1: NAICS
        if naics not in TARGET_NAICS:
            continue
            
        set_aside = solicitation.get('setAside')
        description = data.get('description', '')
        agency = r.get('department')
        office = r.get('office')
        
        deadline_str = None
        try:
            deadline_str = solicitation.get('deadlines', {}).get('response')
        except:
            pass

        url = f"https://sam.gov/opp/{opp_id}/view"
        
        try:
            cur.execute('''
                INSERT INTO opportunities 
                (notice_id, title, agency, office, naics_code, set_aside, description, url, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (notice_id) DO NOTHING
            ''', (notice_id, title, agency, office, naics, set_aside, description, url, 'New'))
            if cur.rowcount > 0:
                print(f"✅ Saved (Match NAICS {naics}): {title}")
                saved += 1
        except Exception as e:
            print(f"Error saving {notice_id}: {e}")
            conn.rollback()
        else:
            conn.commit()
            
    cur.close()
    conn.close()
    print(f"\nProcessing complete. Found and saved {saved} matching opportunities.")

if __name__ == "__main__":
    results = fetch_latest_opportunities(50)
    process_and_save(results)
