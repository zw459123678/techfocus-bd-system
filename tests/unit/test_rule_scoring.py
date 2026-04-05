from datetime import date

from app.rules.rule_scoring import apply_base_signals, apply_exclusion_and_timing


SCORING = {
    "naics_match": 3,
    "preferred_set_aside": 2,
    "preferred_agency": 1,
    "include_keyword_cap": 4,
    "exclude_penalty": 5,
    "sources_sought_bonus": 1,
    "past_due_solicitation_penalty": 100,
    "past_due_sources_sought_penalty": 1,
    "past_due_other_penalty": 2,
}


def test_apply_base_signals_accumulates_expected_score_breakdown():
    breakdown = {"naics_match": 0, "preferred_set_aside": 0, "preferred_agency": 0, "include_keywords": 0, "exclude_penalty": 0, "time_filter": 0, "notice_type_adjustment": 0}
    reasons = []

    score = apply_base_signals(
        SCORING,
        naics_match=True,
        strict_required=False,
        preferred_set_aside=True,
        preferred_agency=True,
        matched_keywords=["ai", "cloud", "cyber", "data analytics", "hpc"],
        notice_type="sources_sought",
        naics="541519",
        set_aside="WOSB",
        agency="Air Force",
        score_breakdown=breakdown,
        reasons=reasons,
        rule_score=0,
    )

    assert score == 11
    assert breakdown["include_keywords"] == 4
    assert breakdown["notice_type_adjustment"] == 1
    assert any("NAICS match" in reason for reason in reasons)


def test_apply_exclusion_and_timing_hard_rejects_past_due_solicitation():
    breakdown = {"naics_match": 0, "preferred_set_aside": 0, "preferred_agency": 0, "include_keywords": 0, "exclude_penalty": 0, "time_filter": 0, "notice_type_adjustment": 0}
    reasons = []

    score, hard_reject = apply_exclusion_and_timing(
        SCORING,
        excluded_keywords=["construction"],
        is_past_due=True,
        notice_type="solicitation",
        deadline_date=date(2026, 3, 1),
        score_breakdown=breakdown,
        reasons=reasons,
        rule_score=10,
    )

    assert hard_reject is True
    assert score == -95
    assert breakdown["exclude_penalty"] == -5
    assert breakdown["time_filter"] == -100
    assert any("past due" in reason.lower() for reason in reasons)
