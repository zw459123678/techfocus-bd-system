from app.go_visibility_policy import can_surface_go_today
from app.pipeline.pipeline_runtime import get_db_conn


def compute_go_visibility_diagnostics():
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            notice_id,
            COALESCE(notice_type, ''),
            COALESCE(deadline::text, ''),
            COALESCE(inactive_date::text, ''),
            COALESCE(last_recommendation, '')
        FROM opportunities
        WHERE go_first_detected_at >= CURRENT_DATE
        """
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    summary = {
        'first_detected_go_total': 0,
        'daily_visible_go_total': 0,
        'blocked_deadline_past': 0,
        'blocked_inactive_date_past': 0,
        'blocked_not_go': 0,
        'blocked_excluded_notice_type': 0,
        'blocked_other': 0,
    }

    for _notice_id, notice_type, deadline_text, inactive_date_text, recommendation in rows:
        summary['first_detected_go_total'] += 1
        allowed, reason = can_surface_go_today(
            notice_type=notice_type,
            deadline_text=deadline_text,
            inactive_date_text=inactive_date_text,
            first_detected_today=True,
            recommendation=recommendation,
        )
        if allowed:
            summary['daily_visible_go_total'] += 1
            continue
        if reason == 'deadline-past':
            summary['blocked_deadline_past'] += 1
        elif reason == 'inactive-date-past':
            summary['blocked_inactive_date_past'] += 1
        elif reason == 'not-go':
            summary['blocked_not_go'] += 1
        elif reason == 'excluded-notice-type':
            summary['blocked_excluded_notice_type'] += 1
        else:
            summary['blocked_other'] += 1

    return summary
