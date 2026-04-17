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
            def result(self_nonlocal):
                return fn(arg)

        return _Future()


def test_process_daily_smoke_path_runs_end_to_end_with_mocked_dependencies(monkeypatch):
    calls = {
        "ensure_run_record": [],
        "ensure_runtime_dirs": [],
        "summary_email": [],
        "finalize_run_record": [],
        "sync": [],
    }

    monkeypatch.setattr(
        pipeline,
        "build_runtime_paths",
        lambda repo_root: {
            "run_id": "run-1",
            "downloads_dir": "/tmp/downloads",
            "run_downloads_dir": "/tmp/downloads/runs/run-1",
            "run_reports_dir": "/tmp/outputs/reports/runs/run-1",
        },
    )
    monkeypatch.setattr(
        pipeline,
        "build_run_stats",
        lambda: {
            "go_emails_sent": 0,
            "go_emails_skipped": 0,
            "go_candidates": 1,
            "new_goes": 1,
            "updated_goes": 0,
            "unchanged_goes": 0,
            "watches": 0,
            "no_gos": 0,
            "processing_errors": 0,
        },
    )
    monkeypatch.setattr(
        pipeline,
        "fetch_query_matrix_results",
        lambda *args, **kwargs: ([{"_id": "opp-1"}], [{"_id": "opp-1"}], [("primary", "all", 1, 1)]),
    )
    monkeypatch.setattr(pipeline, "supplemental_fetch_enabled", lambda: False)
    monkeypatch.setattr(
        pipeline,
        "merge_opportunity_results",
        lambda results, supplemental, query_stats, supplemental_stats: (results, query_stats, 0),
    )
    monkeypatch.setattr(
        pipeline,
        "ensure_run_record",
        lambda get_db_conn_fn, run_id, raw_count, unique_count: calls["ensure_run_record"].append(
            (run_id, raw_count, unique_count)
        ),
    )
    monkeypatch.setattr(
        pipeline,
        "ensure_runtime_dirs",
        lambda downloads_dir, run_downloads_dir, run_reports_dir: calls["ensure_runtime_dirs"].append(
            (downloads_dir, run_downloads_dir, run_reports_dir)
        ),
    )
    monkeypatch.setattr(
        pipeline,
        "process_single_opportunity",
        lambda record, runtime: ("Cloud Support", "Worth bidding", "https://sam.gov/opp/opp-1/view"),
    )
    monkeypatch.setattr(pipeline.concurrent.futures, "ThreadPoolExecutor", _DummyExecutor)
    monkeypatch.setattr(pipeline.concurrent.futures, "as_completed", lambda futures: futures)
    monkeypatch.setattr(pipeline, "print_processing_summary", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        pipeline,
        "generate_reports",
        lambda reports_dir: {
            "workbook_path": f"{reports_dir}/Master_Opportunities_Summary.xlsx",
            "markdown_path": f"{reports_dir}/Daily_SAM_Opportunities_Report.md",
        },
    )
    monkeypatch.setattr(pipeline, "compute_go_visibility_diagnostics", lambda: {"daily_visible_go_total": 1})
    monkeypatch.setattr(
        pipeline,
        "build_summary_email_payload",
        lambda **kwargs: (
            "Digest subject",
            "Digest body",
            ["/tmp/outputs/reports/runs/run-1/Master_Opportunities_Summary.xlsx"],
            {"GO_BID": 1},
        ),
    )
    monkeypatch.setattr(
        pipeline,
        "write_run_summary_artifact",
        lambda **kwargs: calls.setdefault("run_summary", []).append(kwargs["run_id"]) or "/tmp/outputs/reports/runs/run-1/run_summary.json",
    )
    monkeypatch.setattr(
        pipeline,
        "send_summary_email",
        lambda subject, body, attachments: calls["summary_email"].append((subject, body, attachments)) or True,
    )
    monkeypatch.setattr(pipeline, "google_sheets_sync_enabled", lambda: True)
    monkeypatch.setattr(
        pipeline,
        "sync_opportunities",
        lambda: calls["sync"].append("synced") or 7,
    )
    monkeypatch.setattr(
        pipeline,
        "finalize_run_record",
        lambda get_db_conn_fn, run_id, run_stats, raw_count, unique_count, summary_email_sent=False: calls[
            "finalize_run_record"
        ].append((run_id, run_stats["new_goes"], raw_count, unique_count, summary_email_sent)),
    )

    pipeline.process_daily()

    assert calls["ensure_run_record"] == [("run-1", 1, 1)]
    assert calls["ensure_runtime_dirs"] == [
        ("/tmp/downloads", "/tmp/downloads/runs/run-1", "/tmp/outputs/reports/runs/run-1")
    ]
    assert calls["run_summary"] == ["run-1"]
    assert calls["summary_email"][0][0] == "Digest subject"
    assert calls["sync"] == ["synced"]
    assert calls["finalize_run_record"] == [("run-1", 1, 1, 1, True)]
