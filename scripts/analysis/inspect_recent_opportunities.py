from scripts._operator_db import get_db_conn


def main():
    try:
        conn = get_db_conn()
        cur = conn.cursor()
        cur.execute(
            '''
            SELECT o.title, o.url, s.recommendation, s.win_probability, s.reason
            FROM opportunities o
            JOIN opportunity_scores s ON o.notice_id = s.notice_id
            ORDER BY o.id DESC
            LIMIT 5
            '''
        )
        rows = cur.fetchall()
        if not rows:
            print("No opportunities found.")
        else:
            for row in rows:
                print(f"Title: {row[0]}")
                print(f"URL: {row[1]}")
                print(f"Recommendation: {row[2]}")
                print(f"Win Probability: {row[3]}")
                print(f"Reason: {row[4]}")
                print("-" * 40)
    except Exception as exc:
        print(f"Error: {exc}")


if __name__ == "__main__":
    main()
