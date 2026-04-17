from app.reporting import digest_queries


class _Cursor:
    def __init__(self):
        self.calls = []

    def execute(self, query, params=None):
        self.calls.append((query, params))

    def fetchall(self):
        return []


def test_digest_queries_are_scoped_to_current_run_id():
    for fetcher in [
        digest_queries.fetch_top_go_rows,
        digest_queries.fetch_top_watch_rows,
        digest_queries.fetch_top_rule_watch_rows,
        digest_queries.fetch_notable_no_go_rows,
    ]:
        cur = _Cursor()

        fetcher(cur, "run-1")

        query, params = cur.calls[0]
        assert "last_run_id" in query
        assert params == ("run-1",)
