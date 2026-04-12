from app.pipeline import pipeline


class _DummyExecutor:
    def __init__(self, max_workers):
        self.max_workers = max_workers

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def submit(self, fn, arg):
        class _Future:
            def result(self):
                return fn(arg)

        return _Future()


def test_process_daily_builds_fresh_runtime_state_each_call(monkeypatch):
    run_ids = iter(['run-1', 'run-2'])
    stat_ids = iter([{'marker': 'stats-1'}, {'marker': 'stats-2'}])
    ensure_calls = []
    finalize_calls = []

    monkeypatch.setattr(
        pipeline,
        'build_runtime_paths',
        lambda repo_root: {
            'run_id': next(run_ids),
            'downloads_dir': '/tmp/downloads',
            'run_downloads_dir': '/tmp/downloads/run',
            'run_reports_dir': '/tmp/reports/run',
        },
    )
    monkeypatch.setattr(pipeline, 'build_run_stats', lambda: next(stat_ids))
    monkeypatch.setattr(pipeline, 'fetch_query_matrix_results', lambda *args, **kwargs: ([], [], []))
    monkeypatch.setattr(pipeline, 'supplemental_fetch_enabled', lambda: False)
    monkeypatch.setattr(pipeline, 'merge_opportunity_results', lambda results, supplemental, query_stats, supplemental_stats: (results, query_stats, 0))
    monkeypatch.setattr(pipeline, 'ensure_run_record', lambda get_db_conn_fn, run_id, raw_count, unique_count: ensure_calls.append((run_id, raw_count, unique_count)))
    monkeypatch.setattr(pipeline, 'ensure_runtime_dirs', lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline.concurrent.futures, 'ThreadPoolExecutor', _DummyExecutor)
    monkeypatch.setattr(pipeline.concurrent.futures, 'as_completed', lambda futures: futures)
    monkeypatch.setattr(pipeline, 'partition_processing_results', lambda results: ([], []))
    monkeypatch.setattr(pipeline, 'print_processing_summary', lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, 'compute_go_visibility_diagnostics', lambda: {})
    monkeypatch.setattr(pipeline, 'build_summary_email_payload', lambda **kwargs: ('subject', 'body', [], {}))
    monkeypatch.setattr(pipeline, 'send_summary_email', lambda *args, **kwargs: True)
    monkeypatch.setattr(pipeline, 'google_sheets_sync_enabled', lambda: False)
    monkeypatch.setattr(
        pipeline,
        'finalize_run_record',
        lambda get_db_conn_fn, run_id, run_stats, raw_count, unique_count, summary_email_sent=False: finalize_calls.append((run_id, run_stats['marker'], summary_email_sent)),
    )

    pipeline.process_daily()
    pipeline.process_daily()

    assert ensure_calls == [('run-1', 0, 0), ('run-2', 0, 0)]
    assert finalize_calls == [('run-1', 'stats-1', True), ('run-2', 'stats-2', True)]
