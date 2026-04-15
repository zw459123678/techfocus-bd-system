from app.db.connection import get_db_conn


def upgrade_db():
    conn = get_db_conn(retries=6, retry_delay_seconds=5)
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS opportunities (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255) UNIQUE,
            opportunity_id TEXT,
            source VARCHAR(100) DEFAULT 'sam.gov',
            source_record_id TEXT,
            solicitation_number TEXT,
            title TEXT,
            agency TEXT,
            subagency TEXT,
            office TEXT,
            notice_type VARCHAR(50),
            naics_code VARCHAR(50),
            psc_code TEXT,
            set_aside VARCHAR(255),
            posted_date DATE,
            updated_date DATE,
            deadline DATE,
            description TEXT,
            raw_description TEXT,
            normalized_description TEXT,
            contract_type TEXT,
            place_of_performance TEXT,
            poc_name TEXT,
            poc_email TEXT,
            attachment_url TEXT,
            attachments_json TEXT,
            links_json TEXT,
            parsed_requirements_json TEXT,
            workflow_json TEXT,
            canonical_json TEXT,
            source_status TEXT,
            pipeline_status TEXT,
            assigned_to TEXT,
            url TEXT,
            status VARCHAR(50) DEFAULT 'New',
            go_type VARCHAR(50),
            tier VARCHAR(50),
            effort_level VARCHAR(50),
            workflow_status VARCHAR(50) DEFAULT 'DISCOVERED',
            proposal_status VARCHAR(50) DEFAULT 'not_started',
            submission_status VARCHAR(50) DEFAULT 'not_submitted',
            package_dir TEXT,
            proposal_docx_path TEXT,
            proposal_pdf_path TEXT,
            proposal_metadata_path TEXT,
            proposal_manifest_path TEXT,
            compliance_matrix_path TEXT,
            proposal_storage_provider TEXT,
            proposal_storage_path TEXT,
            proposal_remote_storage_provider TEXT,
            proposal_remote_storage_path TEXT,
            proposal_remote_storage_url TEXT,
            proposal_pdf_storage_path TEXT,
            proposal_pdf_remote_storage_path TEXT,
            proposal_pdf_remote_storage_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    for statement in [
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS opportunity_id TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS source VARCHAR(100) DEFAULT 'sam.gov'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS source_record_id TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS solicitation_number TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS contract_type TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS psc_code TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS place_of_performance TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc_name TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc_email TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc_phone TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc2_name TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc2_email TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc2_phone TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS contact_address TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS attachment_url TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS attachments_json TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS links_json TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS parsed_requirements_json TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS workflow_json TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS canonical_json TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS notice_type VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS go_type VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS tier VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS effort_level VARCHAR(50)",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS workflow_status VARCHAR(50) DEFAULT 'DISCOVERED'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_status VARCHAR(50) DEFAULT 'not_started'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS submission_status VARCHAR(50) DEFAULT 'not_submitted'",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS package_dir TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_docx_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_pdf_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_metadata_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_manifest_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS compliance_matrix_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_storage_provider TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_storage_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_remote_storage_provider TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_remote_storage_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_remote_storage_url TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_pdf_storage_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_pdf_remote_storage_path TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS proposal_pdf_remote_storage_url TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS raw_description TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS normalized_description TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS source_status TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS pipeline_status TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS assigned_to TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_processed_at TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_content_hash TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_rules_hash TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_run_id TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_email_sent_at TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_email_hash TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_email_type TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS last_recommendation TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS go_first_detected_at TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS go_last_changed_at TIMESTAMP",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS inactive_date DATE",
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
            processing_error_count INTEGER DEFAULT 0,
            go_emails_sent INTEGER DEFAULT 0,
            go_emails_skipped INTEGER DEFAULT 0,
            ai_request_count INTEGER DEFAULT 0,
            ai_input_tokens BIGINT DEFAULT 0,
            ai_output_tokens BIGINT DEFAULT 0,
            ai_cache_creation_input_tokens BIGINT DEFAULT 0,
            ai_cache_read_input_tokens BIGINT DEFAULT 0,
            ai_total_tokens BIGINT DEFAULT 0,
            summary_email_sent BOOLEAN DEFAULT FALSE
        )
    ''')

    for statement in [
        "ALTER TABLE pipeline_runs ADD COLUMN IF NOT EXISTS processing_error_count INTEGER DEFAULT 0",
        "ALTER TABLE pipeline_runs ADD COLUMN IF NOT EXISTS ai_request_count INTEGER DEFAULT 0",
        "ALTER TABLE pipeline_runs ADD COLUMN IF NOT EXISTS ai_input_tokens BIGINT DEFAULT 0",
        "ALTER TABLE pipeline_runs ADD COLUMN IF NOT EXISTS ai_output_tokens BIGINT DEFAULT 0",
        "ALTER TABLE pipeline_runs ADD COLUMN IF NOT EXISTS ai_cache_creation_input_tokens BIGINT DEFAULT 0",
        "ALTER TABLE pipeline_runs ADD COLUMN IF NOT EXISTS ai_cache_read_input_tokens BIGINT DEFAULT 0",
        "ALTER TABLE pipeline_runs ADD COLUMN IF NOT EXISTS ai_total_tokens BIGINT DEFAULT 0",
    ]:
        cur.execute(statement)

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
