from app.db.connection import get_db_conn


def init_db():
    try:
        conn = get_db_conn(retries=5, retry_delay_seconds=2)
    except Exception as e:
        print(f"Failed to connect to database: {e}")
        return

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
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_processed_at TIMESTAMP,
            last_content_hash TEXT,
            last_rules_hash TEXT,
            last_run_id TEXT,
            last_email_sent_at TIMESTAMP,
            last_email_hash TEXT,
            last_email_type TEXT,
            last_recommendation TEXT,
            go_first_detected_at TIMESTAMP,
            go_last_changed_at TIMESTAMP
        )
    ''')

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

    conn.commit()
    cur.close()
    conn.close()
    print("Database schema initialized successfully.")


if __name__ == "__main__":
    init_db()
