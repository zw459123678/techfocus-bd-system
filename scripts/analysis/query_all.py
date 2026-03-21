import psycopg2
import json

def get_db_conn():
    return psycopg2.connect(
        dbname="sam_opportunities", user="techfocus", password="techfocus_pass",
        host="localhost", port="5432"
    )

try:
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute('''
        SELECT o.title, o.url, s.recommendation, s.win_probability, s.reason 
        FROM opportunities o
        JOIN opportunity_scores s ON o.notice_id = s.notice_id
        ORDER BY o.id DESC
        LIMIT 5;
    ''')
    rows = cur.fetchall()
    if not rows:
        print("No opportunities found.")
    else:
        for r in rows:
            print(f"Title: {r[0]}")
            print(f"URL: {r[1]}")
            print(f"Recommendation: {r[2]}")
            print(f"Win Probability: {r[3]}")
            print(f"Reason: {r[4]}")
            print("-" * 40)
except Exception as e:
    print(f"Error: {e}")

