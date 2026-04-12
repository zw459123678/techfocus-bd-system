from app.proposals.proposal_input import (
    build_proposal_opportunity,
    build_proposal_opportunity_from_exported_json,
    build_proposal_score_payload,
)


def test_build_proposal_opportunity_enriches_shared_header_fields():
    payload = build_proposal_opportunity(
        {
            "title": "AI Platform Support",
            "notice_id": "SOL-1",
            "agency": "",
            "naics_code": "",
            "set_aside": "",
            "description": "WOSB support for platform engineering services",
        },
        {
            "response_type": "capability statement",
            "contract_type": "IDIQ support services",
        },
        notice_type="sources_sought",
    )

    assert payload.payload["notice_type"] == "sources_sought"
    assert payload.payload["agency"] == "N/A"
    assert payload.payload["naics_code"] == "See notice / attachment"
    assert payload.payload["set_aside"] == "WOSB"
    assert payload.payload["response_type"] == "capability statement"


def test_build_proposal_opportunity_from_exported_json_normalizes_external_shape():
    payload = build_proposal_opportunity_from_exported_json(
        {
            "solicitation_number": "ABC-123",
            "title": "Sample Opportunity",
            "agency": "Air Force",
            "sub_agency": "AFLCMC",
            "office": "Hanscom",
            "notice_type": "sources_sought",
            "normalized_description": "Sample description",
            "links": {"sam": "https://sam.gov/opp/abc/view"},
            "naics": ["541519"],
            "set_aside": ["8(a)"],
            "due_date": "2026-04-30",
            "parsed_requirements": {"response_type": "white paper"},
        }
    )

    assert payload.payload["notice_id"] == "ABC-123"
    assert payload.payload["subagency"] == "AFLCMC"
    assert payload.payload["naics_code"] == "541519"
    assert payload.payload["set_aside"] == "8(a)"
    assert payload.payload["response_type"] == "white paper"


def test_build_proposal_score_payload_preserves_defaults_for_missing_lists():
    score_payload = build_proposal_score_payload(
        recommendation="WATCH",
        score={"win_probability": "Medium"},
        ai_reason="Worth tracking",
        classification={"go_type": "WATCH"},
        requirements={"response_type": "capability statement"},
    )

    assert score_payload.payload["recommendation"] == "WATCH"
    assert score_payload.payload["win_probability"] == "Medium"
    assert score_payload.payload["risks"] == []
    assert score_payload.payload["missing_capabilities"] == []
    assert score_payload.payload["classification"]["go_type"] == "WATCH"
