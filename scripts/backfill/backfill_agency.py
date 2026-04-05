import os
import sys
import time
import json
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import psycopg2
from app.opportunity.opportunity_model import build_snapshot_from_model
from app.common.value_normalizer import normalize_scalar


def fetch_details(source_record_id):
    url = f"https://sam.gov/api/prod/opps/v3/opportunities/{source_record_id}?limit=1&offset=0"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        res = urllib.request.urlopen(req, timeout=10).read()
        return json.loads(res)
    except Exception as e:
        print(f"Error fetching {source_record_id}: {e}")
        return None


def main():
    conn = psycopg2.connect(dbname='sam_opportunities', user='techfocus', password='techfocus_pass', host='localhost', port='5432')
    cur = conn.cursor()
    
    cur.execute("""
        SELECT id, notice_id, source_record_id, canonical_json
        FROM opportunities
        WHERE coalesce(trim(agency), '') = ''
        ORDER BY id DESC LIMIT 50
    """)
    rows = cur.fetchall()

    for row_id, notice_id, source_record_id, canonical_json in rows:
        print(f"Fixing {notice_id} ...")
        details = fetch_details(source_record_id)
        if not details:
            time.sleep(1)
            continue
        
        try:
            canonical = json.loads(canonical_json) if isinstance(canonical_json, str) else (canonical_json or {})
        except Exception:
            canonical = {}
        
        # update canonical
        orgs = details.get('organizationHierarchy') or []
        agency = next((o.get('name') for o in orgs if o.get('level') == 1), None)
        sub_agency = next((o.get('name') for o in orgs if o.get('level') == 2), None)
        office = next((o.get('name') for o in orgs if o.get('level') in (3, 4, 5, 6)), None)
        
        canonical['agency'] = normalize_scalar(agency or details.get('department', {}).get('name') or canonical.get('agency'))
        canonical['sub_agency'] = normalize_scalar(sub_agency or canonical.get('sub_agency'))
        canonical['office'] = normalize_scalar(office or details.get('office', {}).get('name') or canonical.get('office'))
        
        canonical['psc'] = [details.get('classificationCode')] if details.get('classificationCode') else []
        canonical['set_aside'] = [details.get('typeOfSetAsideDescription')] if details.get('typeOfSetAsideDescription') else []
        
        solicitation = details.get('solicitation') or {}
        deadlines = solicitation.get('deadlines') or {}
        due = deadlines.get('response') or deadlines.get('offerReceipt') or deadlines.get('archiveDate')
        if due:
            canonical['due_date'] = normalize_scalar(due)

        snapshot = build_snapshot_from_model(canonical)
        
        cur.execute(
            """
            UPDATE opportunities 
            SET canonical_json = %s,
                agency = %s,
                subagency = %s,
                office = %s,
                psc_code = %s,
                set_aside = %s,
                deadline = %s
            WHERE id = %s
            """,
            (
                json.dumps(canonical),
                snapshot.get('agency'),
                snapshot.get('subagency'),
                snapshot.get('office'),
                snapshot.get('psc_code'),
                snapshot.get('set_aside'),
                snapshot.get('deadline'),
                row_id
            )
        )
        conn.commit()
        time.sleep(1.5)

    cur.close()
    conn.close()
    print("Done fixing top 50 missing agency fields.")


if __name__ == "__main__":
    main()
