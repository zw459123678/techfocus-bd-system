from datetime import datetime, timedelta, timezone

from app.rules.rule_engine import evaluate_record
from app.rules.rule_parsing import extract_notice_type


def _iso_date(days_from_now: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days_from_now)).date().isoformat()


def test_extract_notice_type_distinguishes_sources_sought_from_solicitation():
    assert extract_notice_type({"title": "Sources Sought for Cloud Engineering Support"}) == "sources_sought"
    assert extract_notice_type({"title": "Request for Proposal - Zero Trust Support"}) == "solicitation"


def test_extract_notice_type_detects_rfi_and_industry_day_from_body_text():
    record = {
        "title": "DNFSB IT Support Services",
        "description": "INDUSTRY DAY NOTICE IT Operations support services. Full & Open competition - Market Research.",
        "descriptions": [
            {"content": "Request for Information notice for DNFSB IT Support Services. Industry Day will be held in Washington DC."}
        ],
    }
    assert extract_notice_type(record) == "industry_day"


def test_extract_notice_type_prefers_explicit_notice_type_field():
    assert extract_notice_type({"notice_type": "RFI"}) == "rfi"
    assert extract_notice_type({"notice_type": "solicitation"}) == "solicitation"


def test_extract_notice_type_detects_baa_and_ara_from_explicit_or_body_text():
    assert extract_notice_type({"notice_type": "BAA"}) == "baa"
    assert extract_notice_type({"description": "This Broad Agency Announcement seeks AI and analytics concepts."}) == "baa"
    assert extract_notice_type({"description": "ARA announcement type: Initial announcement for resilient analytic platforms."}) == "ara"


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

    assert result.notice_type == "solicitation"
    assert result.is_past_due is True
    assert result.passes is False
    assert result.rule_disposition == "reject"
    assert result.score_breakdown["time_filter"] < 0
    assert any("past due" in reason.lower() for reason in result.reasons)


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

    assert result.notice_type == "sources_sought"
    assert result.is_past_due is True
    assert result.passes is True
    assert result.rule_disposition == "pass"
    assert result.score_breakdown["notice_type_adjustment"] > 0
    assert result.score_breakdown["time_filter"] < 0
    assert any("still reviewable" in reason.lower() for reason in result.reasons)


def test_evaluate_record_allows_high_fit_capture_signal_to_bypass_early_watch_filter():
    record = {
        "title": "HUD Technology Transformation Next Generation Program",
        "description": "Sources sought for enterprise IT digital transformation and platform modernization support.",
        "naicsCode": "541512",
        "department": "HOUSING AND URBAN DEVELOPMENT, DEPARTMENT OF",
        "office": "CPO : CHICAGO OPERATIONS BRANCH",
        "noticeType": "Sources Sought",
        "responseDeadLine": _iso_date(20),
    }

    result = evaluate_record(record)

    assert result.notice_type == "sources_sought"
    assert result.passes is True
    assert result.high_fit_capture_signal is True
    assert result.rule_disposition == "pass"
    assert any("strategic watch" in reason.lower() for reason in result.reasons)
