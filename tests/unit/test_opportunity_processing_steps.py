from app.pipeline.opportunity_processing_steps import build_score_context, load_existing_state


class _Cursor:
    def __init__(self, row):
        self.row = row
        self.calls = []

    def execute(self, query, params):
        self.calls.append((query, params))

    def fetchone(self):
        return self.row


def test_load_existing_state_reads_expected_notice_id_query():
    cur = _Cursor(("content", "email", "GO", "QUALIFIED"))

    state = load_existing_state(cur, "notice-1")

    assert cur.calls[0][1] == ("notice-1",)
    assert state["content_hash"] == "content"
    assert state["email_hash"] == "email"
    assert state["recommendation"] == "GO"
    assert state["workflow_status"] == "QUALIFIED"


def test_build_score_context_includes_rule_and_hard_eval_fields():
    payload = build_score_context(
        {"rule_score": 3, "score_breakdown": {"fit": 1}, "notice_type": "sources_sought", "deadline_date": "2026-04-30", "is_past_due": False, "reasons": ["fit"]},
        {"hard_disposition": "WATCH", "hard_reasons": ["platform"]},
        {"response_type": "white paper"},
    )

    assert payload["rule_score"] == 3
    assert payload["hard_disposition"] == "WATCH"
    assert payload["requirements"]["response_type"] == "white paper"
