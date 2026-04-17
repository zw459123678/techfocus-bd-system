def fetch_top_go_rows(cur, run_id):
    cur.execute('''
        SELECT
            o.title, o.url, COALESCE(s.reason, ''), COALESCE(s.total_score, 0), COALESCE(s.win_probability, ''), COALESCE(s.win_probability_value, 0), COALESCE(o.deadline::text, ''),
            COALESCE(s.fit_score, 0), COALESCE(s.access_score, 0), COALESCE(s.agency_fit_score, 0), COALESCE(s.competition_score, 0),
            COALESCE(s.timing_score, 0), COALESCE(s.contract_type_score, 0), COALESCE(s.strategic_score, 0),
            COALESCE(o.solicitation_number, ''), COALESCE(o.psc_code, ''), COALESCE(o.parsed_requirements_json, ''), COALESCE(o.source_status, ''), COALESCE(o.pipeline_status, ''),
            COALESCE(o.go_type, ''), COALESCE(o.tier, '')
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        WHERE s.recommendation = 'GO'
          AND o.last_run_id = %s
        ORDER BY COALESCE(s.total_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC
        LIMIT 10
    ''', (run_id,))
    return cur.fetchall()


def fetch_top_watch_rows(cur, run_id):
    cur.execute('''
        SELECT
            o.title, o.url, COALESCE(s.reason, ''), COALESCE(s.total_score, 0), COALESCE(s.win_probability, ''), COALESCE(s.win_probability_value, 0), COALESCE(o.deadline::text, ''),
            COALESCE(s.fit_score, 0), COALESCE(s.access_score, 0), COALESCE(s.agency_fit_score, 0), COALESCE(s.competition_score, 0),
            COALESCE(s.timing_score, 0), COALESCE(s.contract_type_score, 0), COALESCE(s.strategic_score, 0),
            COALESCE(o.solicitation_number, ''), COALESCE(o.psc_code, ''), COALESCE(o.parsed_requirements_json, ''), COALESCE(o.source_status, ''), COALESCE(o.pipeline_status, ''),
            COALESCE(o.go_type, ''), COALESCE(o.tier, '')
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        WHERE s.recommendation = 'WATCH'
          AND o.last_run_id = %s
        ORDER BY COALESCE(s.total_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC
        LIMIT 10
    ''', (run_id,))
    return cur.fetchall()


def fetch_top_rule_watch_rows(cur, run_id):
    cur.execute('''
        SELECT o.title, o.url, COALESCE(o.deadline::text, ''), o.notice_id
        FROM opportunities o
        WHERE o.status = 'Rule-Watch'
          AND o.last_run_id = %s
        ORDER BY o.deadline ASC NULLS LAST, o.id DESC
        LIMIT 10
    ''', (run_id,))
    return cur.fetchall()


def fetch_notable_no_go_rows(cur, run_id):
    cur.execute('''
        SELECT o.title, o.url, COALESCE(s.reason, ''), COALESCE(s.total_score, 0), COALESCE(o.deadline::text, '')
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        WHERE s.recommendation = 'NO-GO'
          AND o.last_run_id = %s
        ORDER BY COALESCE(s.total_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC
        LIMIT 25
    ''', (run_id,))
    return cur.fetchall()
