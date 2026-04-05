from app.pipeline.pipeline_runtime import get_db_conn
from app.pipeline.pipeline_config import HEADERS
from app.integrations.sam_fetcher import fetch_opportunity_details
from app.pipeline.pipeline_text import extract_contact_details, extract_contact_address, extract_contact


def main(limit: int = 500):
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT notice_id, source_record_id
        FROM opportunities
        WHERE go_type = 'GO'
          AND (
                COALESCE(contact_address, '') = ''
             OR COALESCE(poc_name, '') = ''
             OR COALESCE(poc_email, '') = ''
             OR COALESCE(poc_phone, '') = ''
             OR COALESCE(poc2_name, '') = ''
             OR COALESCE(poc2_email, '') = ''
          )
        ORDER BY last_processed_at DESC NULLS LAST, created_at DESC NULLS LAST
        LIMIT %s
        """,
        (limit,),
    )
    rows = cur.fetchall()
    updated = 0
    for notice_id, source_record_id in rows:
        detail = fetch_opportunity_details(HEADERS, source_record_id)
        if not isinstance(detail, dict):
            continue
        name, email = extract_contact(detail)
        contacts = extract_contact_details(detail)
        address = extract_contact_address(detail)
        c1 = contacts[0] if len(contacts) > 0 else {}
        c2 = contacts[1] if len(contacts) > 1 else {}
        cur.execute(
            """
            UPDATE opportunities
            SET contact_address = COALESCE(NULLIF(%s, ''), contact_address),
                poc_name = COALESCE(NULLIF(%s, ''), poc_name),
                poc_email = COALESCE(NULLIF(%s, ''), poc_email),
                poc_phone = COALESCE(NULLIF(%s, ''), poc_phone),
                poc2_name = COALESCE(NULLIF(%s, ''), poc2_name),
                poc2_email = COALESCE(NULLIF(%s, ''), poc2_email),
                poc2_phone = COALESCE(NULLIF(%s, ''), poc2_phone),
                last_seen_at = CURRENT_TIMESTAMP
            WHERE notice_id = %s
            """,
            (
                address,
                name or c1.get('name', ''),
                email or c1.get('email', ''),
                c1.get('phone', ''),
                c2.get('name', ''),
                c2.get('email', ''),
                c2.get('phone', ''),
                notice_id,
            ),
        )
        updated += cur.rowcount
        conn.commit()
    cur.close()
    conn.close()
    print(f'Backfilled GO contact fields for {updated} opportunities (scanned {len(rows)}).')


if __name__ == '__main__':
    main()
