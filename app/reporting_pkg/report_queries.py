def fetch_opportunity_rows(cur):
    cur.execute('''
        SELECT
            o.opportunity_id, o.notice_id, o.solicitation_number,
            o.title, o.agency, o.subagency, o.office, o.notice_type, o.go_type, o.tier, o.workflow_status,
            o.naics_code, o.psc_code, o.set_aside, o.deadline, o.url, o.status, o.source_status, o.pipeline_status,
            o.source_record_id, o.assigned_to,
            o.contract_type, o.place_of_performance,
            o.raw_description, o.normalized_description,
            o.parsed_requirements_json,
            s.total_score, s.rule_score, s.recommendation, s.win_probability, s.win_probability_value,
            s.fit_score, s.access_score, s.agency_fit_score, s.competition_score,
            s.timing_score, s.contract_type_score, s.strategic_score,
            s.reason, s.risks, s.missing_capabilities, s.suggested_next_step
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        ORDER BY COALESCE(s.total_score, s.rule_score, 0) DESC, o.deadline ASC NULLS LAST, o.id DESC
    ''')
    return cur.fetchall()


def count_metric(cur, sql: str):
    cur.execute(sql)
    return cur.fetchone()[0]


def fetch_outcomes(cur):
    cur.execute('''
        SELECT notice_id, outcome_status, submission_type, response_received, shortlisted, estimated_value, failure_reason, agency_feedback, notes, logged_at
        FROM opportunity_outcomes
        ORDER BY logged_at DESC
    ''')
    return cur.fetchall()


def fetch_review_queue(cur):
    cur.execute('''
        SELECT o.title, o.agency, o.go_type, o.tier, o.workflow_status, o.submission_status, o.deadline, o.url, s.recommendation, s.total_score
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        WHERE o.submission_status = 'ready_for_review'
        ORDER BY COALESCE(s.total_score, 0) DESC, o.deadline ASC NULLS LAST
    ''')
    return cur.fetchall()


def fetch_ready_to_send(cur):
    cur.execute('''
        SELECT o.title, o.agency, o.go_type, o.tier, o.workflow_status, o.submission_status, o.deadline, o.url, s.recommendation, s.total_score
        FROM opportunities o
        LEFT JOIN opportunity_scores s ON o.notice_id = s.notice_id
        WHERE o.submission_status = 'ready_to_send'
        ORDER BY COALESCE(s.total_score, 0) DESC, o.deadline ASC NULLS LAST
    ''')
    return cur.fetchall()


def fetch_transitions(cur):
    cur.execute('''
        SELECT notice_id, from_status, to_status, reason, actor, transitioned_at
        FROM workflow_transitions
        ORDER BY transitioned_at DESC
    ''')
    return cur.fetchall()
