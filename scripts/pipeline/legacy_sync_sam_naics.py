"""Legacy NAICS-filtered SAM sync helper.

Prefer scripts.pipeline.run_daily_capture for the maintained workflow.
"""

import psycopg2
import requests

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36',
    'Accept': 'application/hal+json',
}

TARGET_NAICS = ['541511', '541512', '541513', '541519', '541330', '541715', '518210']


def get_db_conn():
    return psycopg2.connect(
        dbname="sam_opportunities", user="techfocus", password="techfocus_pass",
        host="localhost", port="5432"
    )


def fetch_latest_opportunities(page=0, size=200):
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
    response = requests.get(url, headers=HEADERS)
    if response.status_code == 200:
        return response.json()
    return None


def process_and_save(results):
    conn = get_db_conn()
    cur = conn.cursor()
    saved = 0

    for row in results:
        opp_id = row.get('_id')
        notice_id = row.get('solicitationNumber') or opp_id
        title = row.get('title')

        agency = None
        office = None
        for level in row.get('organizationHierarchy', []):
            if level.get('type') == 'AGENCY':
                agency = level.get('name')
            elif level.get('type') == 'OFFICE':
                office = level.get('name')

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
            cur.execute(
                '''
                INSERT INTO opportunities
                (notice_id, title, agency, office, naics_code, set_aside, description, url, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (notice_id) DO NOTHING
                ''',
                (notice_id, title, agency, office, naics, set_aside, description, url, 'New')
            )
            if cur.rowcount > 0:
                print(f"Saved IT/Eng opportunity (NAICS {naics}): {title}")
                saved += 1
        except Exception as exc:
            print(f"Error saving {notice_id}: {exc}")
            conn.rollback()
        else:
            conn.commit()

    cur.close()
    conn.close()
    print(f"\nProcessing complete. Inserted {saved} new opportunities into the database.")


if __name__ == "__main__":
    process_and_save(fetch_latest_opportunities(0, 10))
