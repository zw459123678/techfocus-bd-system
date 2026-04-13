import json

from app.proposals import session_writeback


def test_load_session_writeback_docs_filters_to_allowed_nonempty_keys(tmp_path, monkeypatch):
    payload_path = tmp_path / "N-1_capture_response.json"
    payload_path.write_text(
        json.dumps(
            {
                "docs": {
                    "submission_email": "Manual email",
                    "interest_notice": "  ",
                    "unknown_key": "ignore me",
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(session_writeback, "SESSION_WRITEBACK_DIR", str(tmp_path))

    docs = session_writeback.load_session_writeback_docs("N-1", "capture_response")

    assert docs == {"submission_email": "Manual email"}


def test_write_session_writeback_template_persists_json(tmp_path, monkeypatch):
    monkeypatch.setattr(session_writeback, "SESSION_WRITEBACK_DIR", str(tmp_path))

    path = session_writeback.write_session_writeback_template(
        "N-1",
        "capture_response",
        {"notice_id": "N-1", "docs": {"submission_email": "Hello"}},
    )

    loaded = json.loads((tmp_path / "N-1_capture_response.json").read_text(encoding="utf-8"))
    assert path.endswith("N-1_capture_response.json")
    assert loaded["docs"]["submission_email"] == "Hello"
