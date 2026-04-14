import pytest

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity
from app.proposals.proposal_quality import ProposalQualityError, assert_template_payload_quality
from app.proposals.template_schema import (
    TemplatePayloadContractError,
    assert_template_payload_contract,
    normalize_template_fields,
    template_fields_prompt_fragment,
)


def test_normalize_template_fields_enforces_expected_lengths():
    normalized = normalize_template_fields(
        {
            "executive_summary": {"paragraphs": ["one"], "bullets": ["a", "b"]},
            "technical_capability_matrix": {"rows": [["x", "y"]]},
            "key_differentiators": {"items": [{"title": "t1", "detail": "d1"}]},
        }
    )

    assert normalized["executive_summary"]["paragraphs"] == ["one", "", ""]
    assert normalized["executive_summary"]["bullets"] == ["a", "b", "", "", "", ""]
    assert normalized["technical_capability_matrix"]["rows"] == [["x", "y", ""]]
    assert len(normalized["key_differentiators"]["items"]) == 1
    assert normalized["key_differentiators"]["items"][0]["title"] == "t1"


def test_template_fields_prompt_fragment_includes_canonical_keys():
    fragment = template_fields_prompt_fragment()
    assert "executive_summary" in fragment
    assert "technical_capability_matrix" in fragment
    assert "points_of_contact_and_closing" in fragment


def test_assert_template_payload_contract_accepts_seed_payload():
    payload = build_docx_payload_seed_from_opportunity(
        {
            "source_record_id": "sam:test-1",
            "solicitation_number": "TEST-1",
            "title": "Test Opportunity",
            "agency": "Test Agency",
            "office": "Test Office",
            "notice_type": "sources_sought",
            "links": {"sam": "https://sam.gov/opp/test-1/view"},
            "classification": {"go_type": "GO_CAPTURE", "classification_basis": {"notice_type": "sources_sought"}},
            "parsed_requirements": {},
            "scoring": {},
        }
    )

    assert_template_payload_contract(payload)


def test_assert_template_payload_contract_rejects_missing_required_section():
    payload = {
        "meta": {"title": "Example"},
        "sections": [{"key": "executive_summary", "blocks": []}],
    }

    with pytest.raises(TemplatePayloadContractError):
        assert_template_payload_contract(payload)


def test_assert_template_payload_quality_rejects_duplicate_rows_and_markdown():
    payload = build_docx_payload_seed_from_opportunity(
        {
            "source_record_id": "sam:test-2",
            "solicitation_number": "TEST-2",
            "title": "Test Opportunity",
            "agency": "Test Agency",
            "notice_type": "sources_sought",
            "links": {"sam": "https://sam.gov/opp/test-2/view"},
            "classification": {"go_type": "GO_CAPTURE", "classification_basis": {"notice_type": "sources_sought"}},
            "parsed_requirements": {},
            "scoring": {},
        }
    )
    sections = {section["key"]: section for section in payload["sections"]}
    sections["technical_capability_matrix"]["table"]["rows"] = [["same", "same", "same"], ["same", "same", "same"]]
    sections["executive_summary"]["blocks"][0]["text"] = "**bad markdown**"

    with pytest.raises(ProposalQualityError):
        assert_template_payload_quality(payload)
