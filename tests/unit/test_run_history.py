from datetime import datetime

from app.reporting.run_history import format_recent_pipeline_runs


def test_format_recent_pipeline_runs_renders_headers_and_rows():
    rendered = format_recent_pipeline_runs(
        [
            (
                "run-1",
                datetime(2026, 4, 12, 9, 0, 0),
                datetime(2026, 4, 12, 9, 5, 0),
                20,
                10,
                2,
                3,
                5,
                1,
                2,
                True,
            )
        ]
    )

    assert "run_id" in rendered
    assert "processing_error_count" in rendered
    assert "run-1" in rendered
    assert "2026-04-12 09:05:00" in rendered
    assert "yes" in rendered


def test_format_recent_pipeline_runs_handles_empty_results():
    assert format_recent_pipeline_runs([]) == "No pipeline runs found."
