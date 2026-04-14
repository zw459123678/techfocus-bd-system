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
        "Demonstrated alignment to secure software delivery" in str(block.get("text", ""))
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


def test_build_template_payload_with_docs_does_not_require_template_ai_second_pass(monkeypatch):
    opportunity = {
        "title": "Example opportunity",
        "solicitation_number": "ABC-123",
        "agency": "Example Agency",
        "notice_type": "sources_sought",
        "contacts": {"primary_name": "Alex", "primary_email": "alex@example.gov"},
        "parsed_requirements": {"capability_keywords": ["cybersecurity"]},
        "classification": {"go_type": "GO_CAPTURE", "classification_basis": {"notice_type": "sources_sought"}},
        "scoring": {},
        "links": {"sam": "https://sam.gov/opp/example/view"},
    }

    monkeypatch.setattr(
        "app.proposals.template_ai_sections.generate_template_section_fields",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("template AI second pass should not run")),
    )

    payload = build_template_payload(
        opportunity,
        package_type="capture_response",
        docs={
            "capability_summary": "Capability summary for the opportunity.",
            "technical_response": "Technical response aligned to the requirement.",
            "submission_email": "Submission email draft.",
            "relevant_experience": "Relevant experience summary.",
        },
    )

    sections = {section["key"]: section for section in payload["sections"]}
    assert sections["executive_summary"]["blocks"][0]["text"]
    assert sections["technical_capability_matrix"]["table"]["rows"]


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
    technical_blocks = [block for block in sections["technical_capability_matrix"]["blocks"] if isinstance(block, dict)]
    differentiator_blocks = [block for block in sections["key_differentiators"]["blocks"] if isinstance(block, dict)]
    personnel_blocks = [block for block in sections["key_personnel"]["blocks"] if isinstance(block, dict)]
    teaming_blocks = [block for block in sections["teaming_strategy"]["blocks"] if isinstance(block, dict)]

    assert len(personnel_rows) >= 3
    assert all("Editorial" not in " | ".join(row) for row in teaming_rows)
    assert "{'code': 'r'" not in market_text
    assert "credible federal response" in market_text
    assert len(technical_blocks) >= 10
    assert len(differentiator_blocks) >= 7
    assert len(personnel_blocks) >= 6
    assert len(teaming_blocks) >= 7
    assert any(
        block.get("text") == "Core Qualifications"
        for block in sections["executive_summary"]["blocks"]
        if isinstance(block, dict)
    )


def test_build_docx_payload_uses_specific_differentiator_titles_for_real_targeting_snapshot():
    opportunity_path = Path(
        "downloads/runs/2026-04-14_150004/GO_Opportunities/"
        "c3a2190d772e42acb289e15dd2acb608_Targeting Operations and Analytics Development/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}
    framed_items = [
        block["text"][0]
        for block in sections["key_differentiators"]["blocks"]
        if isinstance(block, dict) and block.get("type") == "framed_item"
    ]

    assert "Additional Advantage" not in framed_items
    assert "Small-Business Eligibility" in framed_items
    assert "Federal Contract Vehicle Access" in framed_items


def test_build_docx_payload_uses_formal_closing_language():
    opportunity_path = Path(
        "downloads/runs/2026-04-14_150004/GO_Opportunities/"
        "c3a2190d772e42acb289e15dd2acb608_Targeting Operations and Analytics Development/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}
    closing_text = "\n".join(
        str(block.get("text", ""))
        for block in sections["points_of_contact_and_closing"]["blocks"]
        if isinstance(block, dict)
    )

    assert "identified in the opportunity record" in closing_text
    assert "stands ready to discuss technical approach" in closing_text


def test_build_docx_payload_uses_more_formal_executive_summary_language():
    opportunity_path = Path(
        "downloads/runs/2026-04-14_150004/GO_Opportunities/"
        "c3a2190d772e42acb289e15dd2acb608_Targeting Operations and Analytics Development/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}
    paragraphs = [
        str(block.get("text", ""))
        for block in sections["executive_summary"]["blocks"]
        if isinstance(block, dict) and block.get("type") == "paragraph"
    ]

    assert paragraphs
    assert "submits this capability statement" in paragraphs[0]
    assert "offers prime-contractor agility" in paragraphs[1]
    assert "disciplined program controls" in paragraphs[2]


def test_build_docx_payload_uses_more_formal_core_qualification_bullets():
    opportunity_path = Path(
        "downloads/runs/2026-04-14_150004/GO_Opportunities/"
        "c3a2190d772e42acb289e15dd2acb608_Targeting Operations and Analytics Development/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}
    bullets = [
        str(block.get("text", ""))
        for block in sections["executive_summary"]["blocks"]
        if isinstance(block, dict) and block.get("type") == "bullet"
    ]

    assert any("Relevant federal customer alignment with" in bullet for bullet in bullets)
    assert any("Demonstrated alignment to secure software delivery" in bullet for bullet in bullets)
    assert any("Corporate point of contact:" in bullet for bullet in bullets)


def test_build_docx_payload_uses_richer_past_performance_records_for_real_targeting_snapshot():
    opportunity_path = Path(
        "downloads/runs/2026-04-14_150004/GO_Opportunities/"
        "c3a2190d772e42acb289e15dd2acb608_Targeting Operations and Analytics Development/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}
    selected = payload["meta"]["selected_company_context"]["selected_past_performance"]
    rows = sections["past_performance"]["table"]["rows"]
    blocks = sections["past_performance"]["blocks"]

    assert any(item.get("scope") for item in selected if isinstance(item, dict))
    assert any(item.get("highlight_detail") for item in selected if isinstance(item, dict))
    assert any("CDRL management" in row[2] for row in rows)
    assert any(
        isinstance(block, dict)
        and block.get("type") == "paragraph"
        and "structured CDRL deliverables" in str(block.get("text", ""))
        for block in blocks
    )


def test_build_docx_payload_selects_more_targeted_personnel_and_past_performance():
    opportunity_path = Path(
        "downloads/runs/2026-04-14_150004/GO_Opportunities/"
        "c3a2190d772e42acb289e15dd2acb608_Targeting Operations and Analytics Development/"
        "opportunity.json"
    )
    opportunity = __import__("json").loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}
    personnel_names = [row[0] for row in sections["key_personnel"]["table"]["rows"]]
    past_projects = [row[0] for row in sections["past_performance"]["table"]["rows"]]
    past_agencies = [row[1] for row in sections["past_performance"]["table"]["rows"]]

    assert "Lijuan (Ellie) Wang, Ph.D." in personnel_names
    assert "James Yang, Ph.D." in personnel_names
    assert "Zhen Qi, Ph.D." in personnel_names
    assert "Hongyi Liu, Ph.D." in personnel_names
    assert "Patrice Cuccia" not in personnel_names
    assert len(past_projects) >= 3
    assert not ("SHIELD IDIQ" in past_projects and "MDA SHIELD IDIQ" in past_projects)
    assert all(not agency.startswith("$") for agency in past_agencies)
    expertise_cells = [row[2] for row in sections["key_personnel"]["table"]["rows"]]
    scope_cells = [row[2] for row in sections["past_performance"]["table"]["rows"]]
    relevance_cells = [row[3] for row in sections["past_performance"]["table"]["rows"]]
    assert all("| Match:" not in cell for cell in expertise_cells)
    assert any("Relevant match areas include" in cell for cell in expertise_cells)
    assert all("— $" not in cell for cell in scope_cells)
    assert all(cell.endswith(".") for cell in scope_cells + relevance_cells)


def test_sources_sought_payload_prefers_role_based_personnel_labels():
    opportunity = {
        "title": "Example Sources Sought",
        "solicitation_number": "ABC-123",
        "agency": "Example Agency",
        "notice_type": "sources_sought",
        "classification": {"go_type": "GO_CAPTURE", "classification_basis": {"notice_type": "sources_sought"}},
        "parsed_requirements": {"capability_keywords": ["analytics"]},
        "contacts": {"primary_name": "Alex", "primary_email": "alex@example.gov"},
    }

    payload = build_docx_payload_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}
    personnel_rows = sections["key_personnel"]["table"]["rows"]

    assert personnel_rows
    assert all(row[0] == row[1] for row in personnel_rows[:3] if len(row) >= 2)
