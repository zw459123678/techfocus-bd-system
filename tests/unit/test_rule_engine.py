from datetime import datetime, timedelta, timezone

from app.rule_engine import evaluate_record
from app.rule_parsing import extract_notice_type


def _iso_date(days_from_now: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days_from_now)).date().isoformat()


def test_extract_notice_type_distinguishes_sources_sought_from_solicitation():
    assert extract_notice_type({"title": "Sources Sought for Cloud Engineering Support"}) == "sources_sought"
    assert extract_notice_type({"title": "Request for Proposal - Zero Trust Support"}) == "solicitation"


def test_evaluate_record_hard_rejects_past_due_solicitation():
    record = {
        "title": "Request for Proposal - Cyber Operations Support",
        "description": "Cloud cyber operations support with software development services.",
        "naicsCode": "541519",
        "responseDeadLine": _iso_date(-3),
        "department": "Department of Defense",
        "subTier": "Air Force",
        "office": "ACC",
        "setAside": "Total Small Business Set-Aside",
    }

    result = evaluate_record(record)

    assert result["notice_type"] == "solicitation"
    assert result["is_past_due"] is True
    assert result["passes"] is False
    assert result["rule_disposition"] == "reject"
    assert result["score_breakdown"]["time_filter"] < 0
    assert any("past due" in reason.lower() for reason in result["reasons"])


def test_evaluate_record_keeps_past_due_sources_sought_reviewable_when_signal_is_strong():
    record = {
        "title": "Sources Sought - AI and Cloud Mission Support",
        "description": "Seeking small business capabilities in AI, cloud, cyber, and software development.",
        "naicsCode": "541519",
        "responseDeadLine": _iso_date(-2),
        "department": "Department of Defense",
        "subTier": "Air Force",
        "office": "AFLCMC",
        "setAside": "WOSB",
    }

    result = evaluate_record(record)

    assert result["notice_type"] == "sources_sought"
    assert result["is_past_due"] is True
    assert result["passes"] is True
    assert result["rule_disposition"] == "pass"
    assert result["score_breakdown"]["notice_type_adjustment"] > 0
    assert result["score_breakdown"]["time_filter"] < 0
    assert any("still reviewable" in reason.lower() for reason in result["reasons"])
