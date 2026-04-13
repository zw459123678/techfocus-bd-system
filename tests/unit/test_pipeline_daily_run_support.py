import json

from app.pipeline.daily_run_support import (
    build_summary_email_payload,
    merge_opportunity_results,
    partition_processing_results,
    write_run_summary_artifact,
)


def test_merge_opportunity_results_merges_query_metadata_and_fills_missing_fields():
    primary = [
        {
            "_id": "opp-1",
            "_query_bundle": ["ai"],
            "_query_set_aside_variant": ["wosb"],
            "description": "",
        }
    ]
    supplemental = [
        {
            "_id": "opp-1",
            "_query_bundle": ["cloud"],
            "_query_set_aside_variant": ["8a"],
            "description": "supplemental description",
            "noticeType": "Sources Sought",
        },
        {
            "_id": "opp-2",
            "_query_bundle": ["cyber"],
            "_query_set_aside_variant": [],
            "description": "new supplemental record",
        },
    ]

    results, query_stats, supplemental_new = merge_opportunity_results(
        primary,
        supplemental,
        [("primary", "all", 1, 1)],
        [("supplemental_api", "all", 2, 1)],
    )

    assert supplemental_new == 1
    assert len(results) == 2
    merged = next(item for item in results if item["_id"] == "opp-1")
    assert merged["_query_bundle"] == ["ai", "cloud"]
    assert merged["_query_set_aside_variant"] == ["wosb", "8a"]
    assert merged["description"] == "supplemental description"
    assert merged["noticeType"] == "Sources Sought"
    assert ("supplemental_total", "all", 2, 1) in query_stats


def test_partition_processing_results_splits_rule_watch_and_go_like_results():
    new_goes, rule_watches = partition_processing_results(
        [
            ("Cloud Support", "Worth bidding", "https://sam.gov/opp/1/view"),
            ("RULE_WATCH", "Edge case", "Rule reason", "https://sam.gov/opp/2/view"),
            None,
        ]
    )

    assert new_goes == [("Cloud Support", "Worth bidding", "https://sam.gov/opp/1/view")]
    assert rule_watches == [("Edge case", "Rule reason", "https://sam.gov/opp/2/view")]


def test_build_summary_email_payload_appends_artifact_locations():
    subject, body, attachments, classification_counts = build_summary_email_payload(
        get_db_conn_fn=lambda *args, **kwargs: None,
        run_id="run-1",
        run_stats={"new_goes": 2, "updated_goes": 1, "processing_errors": 0},
        rule_watches=[],
        query_stats=[("primary", "all", 10, 8)],
        visibility_diagnostics={"daily_visible_go_total": 2},
        run_reports_dir="/tmp/reports",
        run_downloads_dir="/tmp/downloads",
        build_run_digest_fn=lambda *args, **kwargs: (["Digest header"], {"GO_BID": 3, "GO_CAPTURE": 1, "GO_INTEL": 0}),
    )

    assert "New GO: 2" in subject
    assert "GO-BID: 3" in subject
    assert "Artifact locations:" in body
    assert "- Reports: /tmp/reports" in body
    assert "Missing expected artifacts:" in body
    assert attachments == []
    assert classification_counts["GO_CAPTURE"] == 1


def test_write_run_summary_artifact_writes_machine_readable_payload(tmp_path):
    summary_path = write_run_summary_artifact(
        run_id="run-1",
        run_stats={
            "go_candidates": 1,
            "processing_errors": 0,
            "ai_request_count": 8,
            "ai_input_tokens": 1000,
            "ai_output_tokens": 200,
            "ai_cache_creation_input_tokens": 300,
            "ai_cache_read_input_tokens": 400,
            "ai_total_tokens": 1900,
            "_lock": object(),
        },
        query_stats=[("primary", "all", 10, 8)],
        visibility_diagnostics={"daily_visible_go_total": 1},
        classification_counts={"GO_BID": 1},
        summary_subject="Digest subject",
        summary_attachments=["/tmp/report.md"],
        run_reports_dir=str(tmp_path),
    )

    payload = json.loads((tmp_path / "run_summary.json").read_text(encoding="utf-8"))
    assert summary_path == str(tmp_path / "run_summary.json")
    assert payload["run_id"] == "run-1"
    assert payload["summary_subject"] == "Digest subject"
    assert payload["run_stats"]["go_candidates"] == 1
    assert "_lock" not in payload["run_stats"]
    assert payload["ai_usage"]["request_count"] == 8
    assert payload["ai_usage"]["total_tokens"] == 1900
    assert payload["query_stats"][0]["bundle_name"] == "primary"
