import time

import psycopg2


def init_db():
    for i in range(5):
        try:
            conn = psycopg2.connect(
                dbname="sam_opportunities",
                user="techfocus",
                password="techfocus_pass",
                host="localhost",
                port="5432"
            )
            break
        except Exception as e:
            print(f"Waiting for DB... {e}")
            time.sleep(2)
    else:
        print("Failed to connect to database.")
        return

    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS opportunities (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255) UNIQUE,
            title TEXT,
            agency TEXT,
            subagency TEXT,
            office TEXT,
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
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_processed_at TIMESTAMP,
            last_content_hash TEXT,
            last_run_id TEXT,
            last_email_sent_at TIMESTAMP,
            last_email_hash TEXT,
            last_email_type TEXT,
            last_recommendation TEXT
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS opportunity_scores (
            id SERIAL PRIMARY KEY,
            notice_id VARCHAR(255) UNIQUE,
            rule_score INTEGER DEFAULT 0,
            ai_score VARCHAR(50),
            recommendation VARCHAR(50),
            win_probability VARCHAR(50),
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

    conn.commit()
    cur.close()
    conn.close()
    print("Database schema initialized successfully.")


if __name__ == "__main__":
    init_db()
