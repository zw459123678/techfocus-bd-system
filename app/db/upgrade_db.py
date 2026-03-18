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
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    for statement in [
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS contract_type TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS place_of_performance TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc_name TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS poc_email TEXT",
        "ALTER TABLE opportunities ADD COLUMN IF NOT EXISTS attachment_url TEXT",
    ]:
        cur.execute(statement)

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

    for statement in [
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS rule_score INTEGER DEFAULT 0",
        "ALTER TABLE opportunity_scores ADD COLUMN IF NOT EXISTS ai_score VARCHAR(50)",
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

    conn.commit()
    cur.close()
    conn.close()
    print("Database upgraded successfully.")


if __name__ == "__main__":
    upgrade_db()
