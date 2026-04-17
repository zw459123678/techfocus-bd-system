from app.common.type_models.rules import HardRuleEvaluationResult, RuleEvaluationResult
from app.common.type_models.pipeline import ExistingOpportunityStateResult
from app.pipeline.opportunity_processing_steps import build_score_context, load_existing_state, should_skip_reevaluation


class _Cursor:
    def __init__(self, row):
        self.row = row
        self.calls = []

    def execute(self, query, params):
        self.calls.append((query, params))

    def fetchone(self):
        return self.row


def test_load_existing_state_reads_expected_notice_id_query():
    cur = _Cursor(("content", "rules", "email", "GO", "QUALIFIED", "package_ready", "not_submitted"))

    state = load_existing_state(cur, "notice-1")

    assert cur.calls[0][1] == ("notice-1",)
    assert state.content_hash == "content"
    assert state.rules_hash == "rules"
    assert state.email_hash == "email"
    assert state.recommendation == "GO"
    assert state.workflow_status == "QUALIFIED"
    assert state.proposal_status == "package_ready"
    assert state.submission_status == "not_submitted"


def test_should_not_reuse_go_evaluation_when_artifacts_are_missing():
    state = ExistingOpportunityStateResult(
        content_hash="content",
        rules_hash="rules",
        email_hash=None,
        recommendation="GO",
        workflow_status="DRAFTING",
        proposal_status="not_started",
        submission_status="draft_only",
    )

    assert should_skip_reevaluation(state, "content", "rules") is False


def test_should_reuse_existing_evaluation_even_when_hashes_change():
    state = ExistingOpportunityStateResult(
        content_hash="content",
        rules_hash="rules",
        email_hash=None,
        recommendation="GO",
        workflow_status="UNDER_REVIEW",
        proposal_status="package_ready",
        submission_status="ready_for_review",
    )

    assert should_skip_reevaluation(state, "new-content", "new-rules") is True


def test_should_reuse_existing_no_go_evaluation_even_when_hashes_change():
    state = ExistingOpportunityStateResult(
        content_hash="content",
        rules_hash="rules",
        email_hash=None,
        recommendation="NO-GO",
        workflow_status="ARCHIVED",
        proposal_status="not_started",
        submission_status="not_submitted",
    )

    assert should_skip_reevaluation(state, "new-content", "new-rules") is True


def test_build_score_context_includes_rule_and_hard_eval_fields():
    payload = build_score_context(
        RuleEvaluationResult(
            passes=True,
            rule_score=3,
            score_breakdown={"fit": 1},
            naics_code="541519",
            set_aside="",
            agency="",
            naics_match=True,
            preferred_set_aside=False,
            preferred_agency=False,
            matched_keywords=[],
            excluded_keywords=[],
            reasons=["fit"],
            watch_reasons=[],
            rule_disposition="GO",
            notice_type="sources_sought",
            deadline_date="2026-04-30",
            is_past_due=False,
            high_fit_capture_signal=False,
        ),
        HardRuleEvaluationResult(
            hard_disposition="WATCH",
            hard_reasons=["platform"],
            watch_reasons=[],
            hard_flags={},
        ),
        {"response_type": "white paper"},
    )

    assert payload.rule_score == 3
    assert payload.hard_disposition == "WATCH"
    assert payload.requirements["response_type"] == "white paper"
