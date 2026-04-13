from app.pipeline.pipeline_runtime import finalize_run_record


class _DummyCursor:
    def __init__(self):
        self.calls = []
        self.closed = False

    def execute(self, query, params):
        self.calls.append((query, params))

    def close(self):
        self.closed = True


class _DummyConn:
    def __init__(self):
        self.cursor_obj = _DummyCursor()
        self.committed = False
        self.closed = False

    def cursor(self):
        return self.cursor_obj

    def commit(self):
        self.committed = True

    def close(self):
        self.closed = True


def test_finalize_run_record_persists_total_go_count_and_email_flag():
    conn = _DummyConn()

    finalize_run_record(
        get_db_conn_fn=lambda **kwargs: conn,
        run_id='run-1',
        run_stats={
            'go_candidates': 5,
            'new_goes': 2,
            'watches': 3,
            'no_gos': 4,
            'go_emails_sent': 1,
            'go_emails_skipped': 2,
            'processing_errors': 0,
            'ai_request_count': 8,
            'ai_input_tokens': 1000,
            'ai_output_tokens': 200,
            'ai_cache_creation_input_tokens': 300,
            'ai_cache_read_input_tokens': 400,
            'ai_total_tokens': 1900,
        },
        raw_hits=20,
        unique_hits=10,
        summary_email_sent=False,
    )

    params = conn.cursor_obj.calls[0][1]
    assert params == (20, 10, 5, 3, 4, 0, 1, 2, 8, 1000, 200, 300, 400, 1900, False, 'run-1')
    assert conn.committed is True
    assert conn.cursor_obj.closed is True
    assert conn.closed is True
