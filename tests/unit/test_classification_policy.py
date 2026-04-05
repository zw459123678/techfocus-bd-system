from app.rules.classification_policy import classify_with_policy


def test_classify_with_policy_promotes_live_solicitation_go_to_go_bid():
    result = classify_with_policy(
        {"notice_type": "solicitation", "is_past_due": False},
        {"hard_disposition": "PASS"},
        {"total_score": 88, "win_probability_value": 0.72},
        "GO",
    )

    assert result["go_type"] == "GO_BID"
    assert result["tier"] == "MUST_BID"
    assert result["workflow_status"] == "QUALIFIED"


def test_classify_with_policy_routes_capture_notice_to_go_capture():
    result = classify_with_policy(
        {"notice_type": "sources_sought", "is_past_due": False},
        {"hard_disposition": "PASS"},
        {"total_score": 70, "win_probability_value": 0.5, "timing_actionability": 6},
        "GO",
    )

    assert result["go_type"] == "GO_CAPTURE"
    assert result["tier"] == "OPPORTUNITY"


def test_classify_with_policy_keeps_low_probability_capture_at_watch():
    result = classify_with_policy(
        {"notice_type": "sources_sought", "is_past_due": False},
        {"hard_disposition": "PASS"},
        {"total_score": 88, "win_probability_value": 0.25, "timing_actionability": 7},
        "GO",
    )

    assert result["go_type"] == "WATCH"


def test_classify_with_policy_archives_hard_no_go():
    result = classify_with_policy(
        {"notice_type": "solicitation", "is_past_due": False},
        {"hard_disposition": "NO_GO"},
        {"total_score": 95, "win_probability_value": 0.9},
        "GO",
    )

    assert result["go_type"] == "NO_GO"
    assert result["tier"] == "ARCHIVE"
    assert result["workflow_status"] == "ARCHIVED"


def test_classify_with_policy_returns_classification_basis_payload():
    result = classify_with_policy(
        {"notice_type": "solicitation", "is_past_due": False},
        {"hard_disposition": "PASS"},
        {"total_score": 80, "win_probability_value": 0.61},
        "GO",
    )
    assert result["classification_basis"]["notice_type"] == "solicitation"
