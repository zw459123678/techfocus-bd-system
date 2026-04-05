import os
import sys
import time
import json
import urllib.request
import urllib.parse

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import psycopg2

def main():
    conn = psycopg2.connect(dbname='sam_opportunities', user='techfocus', password='techfocus_pass', host='localhost', port='5432')
    cur = conn.cursor()
    cur.execute("SELECT notice_id, source_record_id FROM opportunities WHERE coalesce(trim(agency), '') = '' LIMIT 200")
    rows = cur.fetchall()

    for notice_id, source_record_id in rows:
        print(f"Refreshing {notice_id} via search...")
        url = f"https://sam.gov/api/prod/sgs/v1/search/?index=opp&page=0&size=1&mode=search&is_active=true&q={urllib.parse.quote_plus(notice_id)}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            res = urllib.request.urlopen(req, timeout=10).read()
            data = json.loads(res)
            results = data.get('_embedded', {}).get('results', [])
            if not results:
                continue
            
            record = results[0]
            orgs = record.get('organizationHierarchy') or []
            agency = next((o.get('name') for o in orgs if o.get('level') == 1), record.get('department'))
            sub_agency = next((o.get('name') for o in orgs if o.get('level') == 2), None)
            office = next((o.get('name') for o in orgs if o.get('level') in (3, 4, 5, 6)), record.get('office'))
            psc = record.get('classificationCode')
            set_aside = record.get('typeOfSetAsideDescription') or record.get('setAside')
            
            if agency:
                cur.execute(
                    "UPDATE opportunities SET agency = %s, subagency = %s, office = %s, psc_code = %s, set_aside = %s WHERE notice_id = %s",
                    (agency, sub_agency, office, psc, set_aside, notice_id)
                )
                conn.commit()
                print(f" -> Updated agency: {agency}")
        except Exception as e:
            print("Error", e)
        time.sleep(0.5)

    cur.close()
    conn.close()

if __name__ == "__main__":
    main()
