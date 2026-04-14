from app.common.type_models.rules import HardRuleEvaluationResult, RuleEvaluationResult
from app.rules.classification_policy import classify_with_policy


def test_classify_with_policy_promotes_live_solicitation_go_to_go_bid():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "solicitation", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 88,
            "win_probability_value": 0.72,
            "reference_alignment_score": 10,
            "preferred_set_aside_signal": True,
            "staffing_feasible": True,
            "past_performance_signal": True,
        },
        "GO",
    )

    assert result.go_type == "GO_BID"
    assert result.tier == "MUST_BID"
    assert result.workflow_status == "QUALIFIED"


def test_classify_with_policy_routes_capture_notice_to_go_capture():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "sources_sought", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 70,
            "win_probability_value": 0.5,
            "timing_actionability": 6,
            "reference_alignment_score": 9,
            "preferred_set_aside_signal": True,
            "staffing_feasible": True,
        },
        "GO",
    )

    assert result.go_type == "GO_CAPTURE"
    assert result.tier == "OPPORTUNITY"


def test_classify_with_policy_rejects_low_probability_capture():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "sources_sought", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 88,
            "win_probability_value": 0.25,
            "timing_actionability": 7,
            "reference_alignment_score": 9,
            "preferred_set_aside_signal": True,
            "staffing_feasible": True,
        },
        "GO",
    )

    assert result.go_type == "NO_GO"


def test_classify_with_policy_archives_hard_no_go():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "solicitation", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "NO_GO"}),
        {"total_score": 95, "win_probability_value": 0.9},
        "GO",
    )

    assert result.go_type == "NO_GO"
    assert result.tier == "ARCHIVE"
    assert result.workflow_status == "ARCHIVED"


def test_classify_with_policy_promotes_high_fit_capture_signal_even_with_medium_low_win_prob():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({
            "notice_type": "sources_sought",
            "is_past_due": False,
            "title": "HUD Technology Transformation Next Generation Program",
            "description": "Technology transformation and enterprise IT modernization support services",
        }),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 54,
            "win_probability_value": 0.25,
            "timing_actionability": 5,
            "reason": "Strong fit for digital transformation and enterprise IT",
            "reference_alignment_score": 8,
            "past_performance_signal": True,
            "staffing_feasible": True,
        },
        "GO",
    )

    assert result.go_type == "GO_CAPTURE"
    assert result.classification_basis["high_fit_capture_signal"] is True


def test_classify_with_policy_returns_classification_basis_payload():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "solicitation", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {"total_score": 80, "win_probability_value": 0.61, "reference_alignment_score": 9, "preferred_set_aside_signal": True, "staffing_feasible": True, "past_performance_signal": True},
        "GO",
    )
    assert result.classification_basis["notice_type"] == "solicitation"


def test_classify_with_policy_rejects_capture_without_reference_alignment():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "sources_sought", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {"total_score": 88, "win_probability_value": 0.62, "timing_actionability": 7, "reference_alignment_score": 4},
        "GO",
    )

    assert result.go_type == "NO_GO"


def test_classify_with_policy_rejects_conditional_capture_without_wedge():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "sources_sought", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 76,
            "win_probability_value": 0.52,
            "timing_actionability": 6,
            "reference_alignment_score": 7,
            "reference_conditional_flags": ["conditional_large_prime_over_50m"],
            "staffing_feasible": True,
        },
        "GO",
    )

    assert result.go_type == "NO_GO"


def test_classify_with_policy_promotes_strong_market_research_to_go_capture():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "market_research", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 72,
            "win_probability_value": 0.48,
            "timing_actionability": 6,
            "reference_alignment_score": 9,
            "preferred_set_aside_signal": True,
            "staffing_feasible": True,
        },
        "GO",
    )

    assert result.go_type == "GO_CAPTURE"


def test_classify_with_policy_promotes_ai_data_rfi_with_slightly_lower_win_probability():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "rfi", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 52,
            "win_probability_value": 0.3893,
            "timing_actionability": 9,
            "reference_alignment_score": 8,
            "staffing_feasible": True,
            "ai_data_priority_signal": True,
            "high_fit_capture_signal": True,
        },
        "GO",
    )

    assert result.go_type == "GO_CAPTURE"


def test_classify_with_policy_promotes_white_paper_intelligence_solicitation_without_ai_go():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "solicitation", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 49,
            "win_probability_value": 0.46,
            "timing_actionability": 7,
            "reference_alignment_score": 9,
            "staffing_feasible": True,
            "white_paper_signal": True,
            "ai_data_priority_signal": True,
        },
        "NO-GO",
    )

    assert result.go_type == "GO_CAPTURE"


def test_classify_with_policy_promotes_white_paper_intelligence_solicitation_at_48_total_score():
    result = classify_with_policy(
        RuleEvaluationResult.from_dict({"notice_type": "solicitation", "is_past_due": False}),
        HardRuleEvaluationResult.from_dict({"hard_disposition": "PASS"}),
        {
            "total_score": 48,
            "win_probability_value": 0.46,
            "timing_actionability": 7,
            "reference_alignment_score": 9,
            "staffing_feasible": True,
            "white_paper_signal": True,
            "ai_data_priority_signal": True,
        },
        "GO",
    )

    assert result.go_type == "GO_CAPTURE"
