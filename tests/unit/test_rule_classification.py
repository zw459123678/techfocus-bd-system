from app.common.type_models.rules import RuleEvaluationResult
from app.rules.rule_classification import determine_go_type, determine_tier_and_effort, workflow_status_for_go_type
from app.rules.rule_engine import load_rules


def test_determine_go_type_for_live_solicitation_go():
    policy = load_rules()["classification_policy"]
    go_type = determine_go_type(
        policy,
        RuleEvaluationResult.from_dict({"notice_type": "solicitation", "is_past_due": False, "passes": True, "rule_disposition": "pass"}),
        "GO",
        80,
        7,
    )
    assert go_type == "GO_BID"


def test_determine_go_type_for_past_due_sources_sought_can_be_intel():
    policy = load_rules()["classification_policy"]
    go_type = determine_go_type(
        policy,
        RuleEvaluationResult.from_dict({"notice_type": "sources_sought", "is_past_due": True, "passes": True, "rule_disposition": "pass"}),
        "WATCH",
        65,
        0,
    )
    assert go_type == "GO_INTEL"


def test_determine_tier_and_effort_for_must_bid():
    policy = load_rules()["classification_policy"]
    tier, effort = determine_tier_and_effort(policy, "GO_BID", 90, "high", 7, 8, 4)
    assert tier == "MUST_BID"
    assert effort == "high"


def test_workflow_status_for_no_go_archives():
    assert workflow_status_for_go_type("NO_GO") == "ARCHIVED"
