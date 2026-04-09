from app.pipeline.pipeline_runtime import get_db_conn


def main():
    conn = get_db_conn()
    cur = conn.cursor()

    cur.execute(
        """
        WITH first_go AS (
            SELECT notice_id, MIN(created_at) AS first_go_at
            FROM opportunity_run_history
            WHERE recommendation = 'GO'
            GROUP BY notice_id
        )
        UPDATE opportunities o
        SET go_first_detected_at = fg.first_go_at
        FROM first_go fg
        WHERE o.notice_id = fg.notice_id
          AND (
                o.go_first_detected_at IS NULL
                OR o.go_first_detected_at <> fg.first_go_at
              )
        """
    )
    updated = cur.rowcount
    conn.commit()

    cur.execute(
        """
        SELECT notice_id, go_first_detected_at::text
        FROM opportunities
        WHERE go_first_detected_at IS NOT NULL
        ORDER BY go_first_detected_at DESC
        LIMIT 10
        """
    )
    rows = cur.fetchall()
    print(f'Updated go_first_detected_at rows: {updated}')
    for row in rows:
        print('\t'.join('' if v is None else str(v) for v in row))

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
