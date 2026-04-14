from app.rules.rule_evaluation_helpers import apply_strategic_rules, collect_keyword_signals, collect_watch_reasons, determine_rule_disposition


def test_collect_keyword_signals_finds_include_and_exclude_matches():
    matched, excluded = collect_keyword_signals(
        "ai cloud support but no furniture work",
        ["ai", "cloud", "cyber"],
        ["furniture", "roofing"],
    )
    assert matched == ["ai", "cloud"]
    assert excluded == ["furniture"]


def test_apply_strategic_rules_returns_reject_reason_when_conditions_match():
    reasons = apply_strategic_rules(
        "multiple award idiq cloud support",
        "541519",
        "",
        {
            "reject_large_vehicle": {
                "enabled": True,
                "naics": ["541519"],
                "keywords_all": ["cloud"],
                "keywords_any": ["idiq", "multiple award"],
                "set_aside_absent": True,
                "reason": "Strategic reject matched",
            }
        },
    )
    assert reasons == ["Strategic reject matched"]


def test_collect_watch_reasons_and_disposition_for_watch_case():
    watch_reasons = collect_watch_reasons(
        "ota cloud support vehicle",
        "541519",
        {
            "watch_vehicle": {
                "enabled": True,
                "naics": ["541519"],
                "keywords_any": ["ota"],
                "reason": "Strategic watch matched",
            }
        },
    )
    disposition = determine_rule_disposition(False, False, watch_reasons, rule_score=2, watch_score_floor=1)
    assert watch_reasons == ["Strategic watch matched"]
    assert disposition == "reject"
