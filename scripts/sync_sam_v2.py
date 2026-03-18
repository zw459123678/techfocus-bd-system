import requests
import json
import psycopg2

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36',
    'Accept': 'application/hal+json'
}

# Your exact NAICS targets
TARGET_NAICS = ['541511', '541512', '541513', '541519', '541330', '541715', '518210']

def get_db_conn():
    return psycopg2.connect(
        dbname="sam_opportunities", user="techfocus", password="techfocus_pass",
        host="localhost", port="5432"
    )

def fetch_latest_opportunities(page=0, size=200):
    # Pass your NAICS explicitly to the SAM API to filter at the source
    naics_query = ','.join(TARGET_NAICS)
    
    url = f"https://sam.gov/api/prod/sgs/v1/search/?index=opp&page={page}&sort=-modifiedDate&size={size}&mode=search&responseType=json&is_active=true&naics={naics_query}"
    
    print(f"Fetching from SAM API: {url}")
    response = requests.get(url, headers=HEADERS)
    
    if response.status_code != 200:
        print(f"Failed: {response.status_code}")
        return []

    data = response.json()
    results = data.get('_embedded', {}).get('results', [])
    print(f"Found {len(results)} IT/Engineering opportunities (matching your NAICS codes) in this batch.")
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
        
        # Determine Agency and Office
        agency = None
        office = None
        org_hierarchy = r.get('organizationHierarchy', [])
        for level in org_hierarchy:
            if level.get('type') == 'AGENCY':
                agency = level.get('name')
            elif level.get('type') == 'OFFICE':
                office = level.get('name')
        
        # Details lookup for NAICS, Set-Aside, Description
        details = fetch_details(opp_id)
        if not details:
            continue
            
        data = details.get('data', {})
        solicitation = data.get('solicitation', {})
        
        naics = None
        naics_list = data.get('naics', [])
        if naics_list and isinstance(naics_list, list) and len(naics_list) > 0:
            codes = naics_list[0].get('code', [])
            if codes:
                naics = str(codes[0])
                
        set_aside = solicitation.get('setAside')
        description = data.get('description', '')
        
        url = f"https://sam.gov/opp/{opp_id}/view"
        
        try:
            cur.execute('''
                INSERT INTO opportunities 
                (notice_id, title, agency, office, naics_code, set_aside, description, url, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (notice_id) DO NOTHING
            ''', (notice_id, title, agency, office, naics, set_aside, description, url, 'New'))
            if cur.rowcount > 0:
                print(f"✅ Saved IT/Eng Opportunity (NAICS {naics}): {title}")
                saved += 1
        except Exception as e:
            print(f"Error saving {notice_id}: {e}")
            conn.rollback()
        else:
            conn.commit()
            
    cur.close()
    conn.close()
    print(f"\nProcessing complete. Inserted {saved} new opportunities into the database.")

if __name__ == "__main__":
    # Let's run a batch
    results = fetch_latest_opportunities(0, 10)
    process_and_save(results)
