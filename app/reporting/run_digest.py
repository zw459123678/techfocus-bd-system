from app.reporting.digest_builder import append_ranked_items, build_summary_lines
from app.reporting.digest_queries import fetch_notable_no_go_rows, fetch_top_go_rows, fetch_top_rule_watch_rows, fetch_top_watch_rows


def load_classification_counts(get_db_conn_fn, run_id):
    try:
        conn = get_db_conn_fn()
        cur = conn.cursor()
        cur.execute("SELECT go_type, COUNT(*) FROM opportunities WHERE last_run_id = %s GROUP BY go_type", (run_id,))
        counts = {k: v for k, v in cur.fetchall() if k}
        cur.close()
        conn.close()
        return counts
    except Exception as e:
        print(f"Failed to load classification counts for summary email: {e}")
        return {}


def _fetch_rows(get_db_conn_fn, fetcher, label, run_id):
    try:
        conn = get_db_conn_fn()
        cur = conn.cursor()
        rows = fetcher(cur, run_id)
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        print(f"Failed to load {label} for summary email: {e}")
        return []


def build_run_digest(get_db_conn_fn, run_id, run_stats, rule_watches, query_stats, visibility_diagnostics=None):
    classification_counts = load_classification_counts(get_db_conn_fn, run_id)
    top_go_rows = _fetch_rows(get_db_conn_fn, fetch_top_go_rows, 'GO opportunities', run_id)
    top_watch_rows = _fetch_rows(get_db_conn_fn, fetch_top_watch_rows, 'WATCH opportunities', run_id)
    top_rule_watch_rows = _fetch_rows(get_db_conn_fn, fetch_top_rule_watch_rows, 'rule-WATCH opportunities', run_id)
    no_go_rows = _fetch_rows(get_db_conn_fn, fetch_notable_no_go_rows, 'NO-GO opportunities', run_id)

    summary_lines = build_summary_lines(
        run_id,
        run_stats,
        rule_watches,
        query_stats,
        classification_counts=classification_counts,
        model_version='bd_100_v1',
        policy_version='classification_policy_v1',
        visibility_diagnostics=visibility_diagnostics,
    )
    append_ranked_items(summary_lines, 'Top GO candidates this run (sorted by score):', top_go_rows)
    append_ranked_items(summary_lines, 'Top AI WATCH items to monitor (sorted by score):', top_watch_rows)
    append_ranked_items(summary_lines, 'Top Rule-WATCH items to monitor:', top_rule_watch_rows, row_type='rule_watch')
    append_ranked_items(summary_lines, 'Notable NO-GO items:', no_go_rows[:10], row_type='no_go')
    return summary_lines, classification_counts
