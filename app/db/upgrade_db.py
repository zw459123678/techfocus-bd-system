import psycopg2


def upgrade_db():
    conn = psycopg2.connect(
        dbname="sam_opportunities", user="techfocus", password="techfocus_pass",
        host="localhost", port="5432"
    )
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS opportunities (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255) UNIQUE,
            source VARCHAR(100) DEFAULT 'sam.gov',
            title TEXT,
            agency TEXT,
            subagency TEXT,
            office TEXT,
            notice_type VARCHAR(50),
            naics_code VARCHAR(50),
            set_aside VARCHAR(255),
            posted_date DATE,
            updated_date DATE,
            deadline DATE,
            description TEXT,
            contract_type TEXT,
            place_of_performance TEXT,
            poc_name TEXT,
            poc_email TEXT,
            attachment_url TEXT,
            url TEXT,
            status VARCHAR(50) DEFAULT 'New',
            go_type VARCHAR(50),
            tier VARCHAR(50),
            effort_level VARCHAR(50),
            workflow_status VARCHAR(50) DEFAULT 'DISCOVERED',
            proposal_status VARCHAR(50) DEFAULT 'not_started',
            submission_status VARCHAR(50) DEFAULT 'not_submitted',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    for statement in [
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS source VARCHAR(100) DEFAULT 'sam.gov'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS contract_type TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS place_of_performance TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc_name TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc_email TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS attachment_url TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS notice_type VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS go_type VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS tier VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS effort_level VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS workflow_status VARCHAR(50) DEFAULT 'DISCOVERED'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_status VARCHAR(50) DEFAULT 'not_started'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS submission_status VARCHAR(50) DEFAULT 'not_submitted'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_processed_at TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_content_hash TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_run_id TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_email_sent_at TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_email_hash TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_email_type TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_recommendation TEXT",
    ]:
        cur.execute(statement)

    cur.execute('''
        CREATE TABLE IF NOT EXISTS opportunity_scores (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255) UNIQUE,
            fit_score INTEGER DEFAULT 0,
            access_score INTEGER DEFAULT 0,
            agency_fit_score INTEGER DEFAULT 0,
            timing_score INTEGER DEFAULT 0,
            competition_score INTEGER DEFAULT 0,
            contract_type_score INTEGER DEFAULT 0,
            strategic_score INTEGER DEFAULT 0,
            total_score INTEGER DEFAULT 0,
            rule_score INTEGER DEFAULT 0,
            ai_score TEXT,
            recommendation VARCHAR(50),
            win_probability VARCHAR(50),
            win_probability_value NUMERIC(5,4),
            reason TEXT,
            risks TEXT,
            missing_capabilities TEXT,
            suggested_next_step TEXT,
            scored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    for statement in [
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS fit_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS access_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS agency_fit_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS timing_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS competition_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS contract_type_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS strategic_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS total_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS rule_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS ai_score TEXT",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS win_probability_value NUMERIC(5,4)",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS suggested_next_step TEXT",
    ]:
        cur.execute(statement)

    cur.execute('''
        CREATE TABLE IF NOT EXISTS generated_docs (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255),
            doc_type VARCHAR(100),
            version INTEGER DEFAULT 1,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS user_actions (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255),
            action VARCHAR(100),
            owner VARCHAR(255),
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            id SERIAL PRIMARY KEY,
            run_id TEXT UNIQUE,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            finished_at TIMESTAMP,
            raw_hits INTEGER DEFAULT 0,
            unique_hits INTEGER DEFAULT 0,
            go_count INTEGER DEFAULT 0,
            watch_count INTEGER DEFAULT 0,
            no_go_count INTEGER DEFAULT 0,
            go_emails_sent INTEGER DEFAULT 0,
            go_emails_skipped INTEGER DEFAULT 0,
            summary_email_sent BOOLEAN DEFAULT FALSE
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS opportunity_run_history (
            id SERIAL PRIMARY KEY,
            run_id TEXT,
            notice_id VARCHAR(255),
            recommendation VARCHAR(50),
            content_hash TEXT,
            was_emailed BOOLEAN DEFAULT FALSE,
            email_reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS workflow_transitions (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255),
            from_status VARCHAR(50),
            to_status VARCHAR(50),
            reason TEXT,
            actor VARCHAR(100) DEFAULT 'system',
            transitioned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS opportunity_outcomes (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255),
            outcome_status VARCHAR(50),
            submission_type VARCHAR(100),
            response_received BOOLEAN DEFAULT FALSE,
            shortlisted BOOLEAN DEFAULT FALSE,
            estimated_value TEXT,
            failure_reason VARCHAR(100),
            agency_feedback TEXT,
            notes TEXT,
            logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    for statement in [
        "ALTER TABLE opportunities ALTER COLUMN naics_code TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN set_aside TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN notice_type TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN status TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN go_type TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN tier TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN effort_level TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN workflow_status TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN proposal_status TYPE TEXT",
        "ALTER TABLE opportunities ALTER COLUMN submission_status TYPE TEXT",
        "ALTER TABLE opportunity_scores ALTER COLUMN ai_score TYPE TEXT",
        "ALTER TABLE opportunity_scores ALTER COLUMN recommendation TYPE TEXT",
        "ALTER TABLE opportunity_scores ALTER COLUMN win_probability TYPE TEXT",
        "ALTER TABLE opportunity_run_history ALTER COLUMN recommendation TYPE TEXT",
        "ALTER TABLE workflow_transitions ALTER COLUMN from_status TYPE TEXT",
        "ALTER TABLE workflow_transitions ALTER COLUMN to_status TYPE TEXT",
        "ALTER TABLE opportunity_outcomes ALTER COLUMN outcome_status TYPE TEXT",
    ]:
        try:
            cur.execute(statement)
        except Exception:
            conn.rollback()
            cur = conn.cursor()

    conn.commit()
    cur.close()
    conn.close()
    print("Database upgraded successfully.")


if __name__ == "__main__":
    upgrade_db()
