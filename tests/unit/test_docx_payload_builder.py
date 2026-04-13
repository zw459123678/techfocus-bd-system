from pathlib import Path

from docx import Document

from app.proposals.docx_payload_builder import (
    build_docx_payload_from_opportunity,
    build_docx_payload_seed_from_opportunity,
)
from app.proposals.template_payload_builder import build_template_payload
from scripts.docx.docx_render_from_json import render


def test_build_docx_payload_from_real_opportunity_snapshot():
    opportunity_path = Path(
        "downloads/runs/2026-04-12_145116/GO_Opportunities/"
        "9d372e88818f4003868cec5818889602_6525VHA Enterprise Mammography Tracking System VA2/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)

    assert payload["meta"]["notice_id"] == "36C10B26Q0339"
    assert payload["meta"]["agency"] == "VETERANS AFFAIRS, DEPARTMENT OF"
    assert payload["contacts"]["submitted_to"]["name"] == "Terricia S Lloyd"
    assert any(
        str(block.get("text", "")).startswith("Classification: GO_CAPTURE")
        for block in payload["sections"][0]["blocks"]
        if isinstance(block, dict)
    )
    assert "selected_company_context" in payload["meta"]
    assert payload["meta"]["selected_company_context"].get("selected_personnel")
    assert payload["meta"]["selected_company_context"].get("selected_past_performance")
    assert payload["meta"]["selected_company_context"].get("selected_technical_capabilities")


def test_build_docx_payload_seed_function_matches_compat_entrypoint():
    opportunity = {
        "title": "Example opportunity",
        "solicitation_number": "ABC-123",
        "agency": "Example Agency",
        "contacts": {"primary_name": "Alex", "primary_email": "alex@example.gov"},
        "parsed_requirements": {"capability_keywords": ["cybersecurity"]},
    }

    seed_payload = build_docx_payload_seed_from_opportunity(opportunity)
    canonical_payload = build_docx_payload_from_opportunity(opportunity)

    assert seed_payload["meta"]["notice_id"] == canonical_payload["meta"]["notice_id"]
    assert seed_payload["sections"][0]["key"] == canonical_payload["sections"][0]["key"]
    assert canonical_payload["meta"]["title"] == "CAPABILITY STATEMENT"


def test_build_docx_payload_entrypoint_matches_canonical_template_builder():
    opportunity = {
        "title": "Example opportunity",
        "solicitation_number": "ABC-123",
        "agency": "Example Agency",
        "contacts": {"primary_name": "Alex", "primary_email": "alex@example.gov"},
        "parsed_requirements": {"capability_keywords": ["cybersecurity"]},
    }

    assert build_docx_payload_from_opportunity(opportunity) == build_template_payload(
        opportunity,
        package_type="capability_statement",
        docs=None,
    )


def test_build_docx_payload_and_render_docx_from_real_opportunity(tmp_path):
    opportunity_path = Path(
        "downloads/runs/2026-04-12_145116/GO_Opportunities/"
        "9d372e88818f4003868cec5818889602_6525VHA Enterprise Mammography Tracking System VA2/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    payload_path = tmp_path / "payload.json"
    payload_path.write_text(__import__("json").dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    docx_path = tmp_path / "payload.docx"
    render(str(payload_path), str(docx_path))

    document = Document(str(docx_path))
    text = "\n".join(p.text for p in document.paragraphs if p.text)

    assert docx_path.exists()
    assert "36C10B26Q0339" in text
    assert "VETERANS AFFAIRS, DEPARTMENT OF" in text
    assert "Terricia S Lloyd" in text


def test_build_docx_payload_polishes_real_cmats_snapshot():
    opportunity_path = Path(
        "downloads/runs/2026-04-12_145116/GO_Opportunities/"
        "c5a037227d104e43957c7e44eca4407c_Continuous Monitoring Analytical Tool Set CMATS De/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}

    personnel_rows = sections["key_personnel"]["table"]["rows"]
    teaming_rows = sections["teaming_strategy"]["table"]["rows"]
    market_text = "\n".join(
        str(block.get("text", ""))
        for block in sections["market_capacity_confirmation"]["blocks"]
        if isinstance(block, dict)
    )

    assert len(personnel_rows) >= 3
    assert all("Editorial" not in " | ".join(row) for row in teaming_rows)
    assert "{'code': 'r'" not in market_text
    assert "Sources Sought" in market_text
