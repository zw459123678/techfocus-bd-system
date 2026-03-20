from typing import Dict


def persist_opportunity(cur, snapshot: Dict, initial_classification: Dict, run_id: str):
    cur.execute(
        '''
        INSERT INTO opportunities 
        (notice_id, source, title, agency, subagency, office, notice_type, naics_code, set_aside, posted_date, updated_date, deadline, description, contract_type, place_of_performance, poc_name, poc_email, url, status, go_type, tier, effort_level, workflow_status, proposal_status, submission_status, first_seen_at, last_seen_at, last_run_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, %s)
        ON CONFLICT (notice_id) DO UPDATE SET
            source = EXCLUDED.source,
            agency = EXCLUDED.agency,
            subagency = EXCLUDED.subagency,
            office = EXCLUDED.office,
            notice_type = EXCLUDED.notice_type,
            naics_code = EXCLUDED.naics_code,
            set_aside = EXCLUDED.set_aside,
            posted_date = EXCLUDED.posted_date,
            updated_date = EXCLUDED.updated_date,
            deadline = EXCLUDED.deadline,
            description = EXCLUDED.description,
            contract_type = EXCLUDED.contract_type,
            place_of_performance = EXCLUDED.place_of_performance,
            poc_name = EXCLUDED.poc_name,
            poc_email = EXCLUDED.poc_email,
            url = EXCLUDED.url,
            status = EXCLUDED.status,
            go_type = EXCLUDED.go_type,
            tier = EXCLUDED.tier,
            effort_level = EXCLUDED.effort_level,
            workflow_status = EXCLUDED.workflow_status,
            last_seen_at = CURRENT_TIMESTAMP,
            last_run_id = EXCLUDED.last_run_id
        ''',
        (
            snapshot['notice_id'],
            snapshot['source'],
            snapshot['title'],
            snapshot['agency'],
            snapshot['subagency'],
            snapshot['office'],
            snapshot['notice_type'],
            snapshot['naics_code'],
            snapshot['set_aside'],
            snapshot['posted_date'],
            snapshot['updated_date'],
            snapshot['deadline'],
            snapshot['description'],
            snapshot['contract_type'],
            snapshot['place_of_performance'],
            snapshot['poc_name'],
            snapshot['poc_email'],
            snapshot['url'],
            snapshot['status'],
            initial_classification.get('go_type', 'WATCH'),
            initial_classification.get('tier', 'OPPORTUNITY'),
            initial_classification.get('effort_level', 'low'),
            initial_classification.get('workflow_status', 'DISCOVERED'),
            'not_started',
            'not_submitted',
            run_id,
        )
    )
