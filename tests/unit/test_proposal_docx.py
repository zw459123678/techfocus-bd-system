from pathlib import Path

import pytest
from docx import Document

from app.proposals.notice_id import canonical_notice_id_for_path
from app.proposals.proposal_docx import _expand_text_blocks, build_proposal_docx


@pytest.fixture(autouse=True)
def _disable_ai_template_calls(monkeypatch):
    monkeypatch.setattr("app.proposals.template_ai_sections.generate_field_json", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("disabled in unit test")))


def test_expand_text_blocks_cleans_markdown_and_bullets():
    blocks = _expand_text_blocks("# Heading\n\n- first item\n* second item\nplain **bold** text")
    assert blocks == ["Heading", "", "• first item", "• second item", "plain bold text"]


def test_canonical_notice_id_prefers_solicitation_number_before_folder_prefix():
    assert canonical_notice_id_for_path(
        {
            "solicitation_number": "36C10B26Q0339",
            "opportunity_id": "sam:9d372e88818f4003868cec5818889602",
        },
        "9d372e88818f4003868cec5818889602_folder",
    ) == "36C10B26Q0339"


def test_build_fast_bid_docx_writes_quick_proposal_content(tmp_path: Path):
    docx_path = build_proposal_docx(
        str(tmp_path),
        {
            "notice_id": "notice-123",
            "title": "Zero Trust Support",
            "url": "https://sam.gov/opp/123/view",
            "agency": "Air Force",
            "office": "AFLCMC",
            "set_aside": "WOSB",
            "naics_code": "541519",
        },
        {
            "capability_summary": "# Summary\n- Fast response\n* AI engineering support",
            "submission_email": "**Reach back anytime**",
        },
        "notice-123_folder",
        package_type="fast_bid",
    )

    document = Document(docx_path)
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
    flattened = " | ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)

    assert "FAST BID RESPONSE DRAFT" in text
    assert "Executive Summary" in text
    assert "1. Technical Capability" in text
    assert "7. Points of Contact and Closing" in text
    assert "Company" in flattened
    assert "Primary Contact" in flattened


def test_build_full_proposal_docx_writes_formal_content(tmp_path: Path):
    docx_path = build_proposal_docx(
        str(tmp_path),
        {
            "notice_id": "notice-456",
            "title": "Enterprise Platform Modernization",
            "url": "https://sam.gov/opp/456/view",
            "agency": "Navy",
            "office": "NAVWAR",
            "set_aside": "8(a)",
            "naics_code": "541511",
        },
        {
            "executive_summary": "Formal summary paragraph",
            "technical_approach": "Technical approach details",
            "management_approach": "Management approach details",
            "staffing_plan": "Staffing details",
            "past_performance": "Past performance details",
            "pricing_assumptions": "Pricing assumptions",
            "submission_email": "Submission note",
        },
        "notice-456_folder",
        package_type="full_proposal",
    )

    document = Document(docx_path)
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
    flattened = " | ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)

    assert "FORMAL PROPOSAL DRAFT" in text
    assert "Executive Summary" in text
    assert "1. Technical Capability" in text
    assert "3. Past Performance and Relevant Experience" in text
    assert "Submitted to" in text
    assert "Company" in flattened


def test_build_capture_response_docx_writes_capture_content(tmp_path: Path):
    docx_path = build_proposal_docx(
        str(tmp_path),
        {
            "notice_id": "notice-789",
            "title": "AI Sources Sought",
            "url": "https://sam.gov/opp/789/view",
            "agency": "DOE",
            "office": "Energy Office",
            "set_aside": "WOSB",
            "naics_code": "541715",
        },
        {
            "capture_response_package": "Integrated capture package",
            "capability_summary": "Capture positioning summary",
            "sources_sought_draft": "Response body",
            "relevant_experience": "Relevant experience",
            "compliance_bullets": "- compliant",
            "capability_statement_email": "Capability email",
            "teaming_outreach": "Teaming outreach",
            "submission_email": "Response email",
        },
        "notice-789_folder",
        package_type="capture_response",
    )

    document = Document(docx_path)
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
    flattened_tables = " | ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    table_rows = [[[cell.text for cell in row.cells] for row in table.rows] for table in document.tables]

    def _find_rows(header):
        for rows in table_rows:
            if rows and rows[0] == header:
                return rows
        return []

    technical_rows = _find_rows(["Requirement Area", "TechFocus Capability", "Reference"])
    personnel_rows = _find_rows(["Name", "Role", "Relevant Expertise"])
    performance_rows = _find_rows(["Project / Agency", "Scope Fit", "Capability Area", "Notes"])

    assert "CAPTURE RESPONSE DRAFT" in text
    assert "AI Sources Sought" in text
    assert len(document.tables) >= 6
    assert "Requirement Area" in flattened_tables
    assert "Technical Lead" in flattened_tables or "Program Manager" in flattened_tables or "Program Lead" in flattened_tables
    assert "Submitted to" in text
    assert "Primary Contact" in flattened_tables
    assert "**" not in text
    assert len(technical_rows) >= 1
    assert len(personnel_rows) >= 1
    assert all(any(cell.strip() for cell in row) for row in technical_rows)
    assert all(any(cell.strip() for cell in row) for row in personnel_rows)
    assert len({tuple(row) for row in technical_rows[1:]}) == len(technical_rows[1:])
    assert len({tuple(row) for row in personnel_rows[1:]}) == len(personnel_rows[1:])
    if performance_rows:
        assert all(any(cell.strip() for cell in row) for row in performance_rows)
        assert len({tuple(row) for row in performance_rows[1:]}) == len(performance_rows[1:])


def test_build_capture_response_docx_uses_solicitation_number_for_filename(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        "app.proposals.proposal_docx.build_template_payload",
        lambda opportunity, package_type="capability_statement", docs=None: {"meta": {"notice_id": "36C10B26Q0339"}},
    )
    monkeypatch.setattr(
        "app.proposals.proposal_docx.render_payload_using_template",
        lambda payload, docx_path, template_path: docx_path,
    )

    docx_path = build_proposal_docx(
        str(tmp_path),
        {
            "solicitation_number": "36C10B26Q0339",
            "title": "AI Sources Sought",
            "url": "https://sam.gov/opp/789/view",
            "agency": "DOE",
            "office": "Energy Office",
        },
        {
            "capture_response_package": "Integrated capture package",
            "capability_summary": "Capture positioning summary",
        },
        "9d372e88818f4003868cec5818889602_folder",
        package_type="capture_response",
    )

    assert Path(docx_path).name == "36C10B26Q0339_capture_response.docx"


def test_build_opportunity_light_docx_keeps_fixed_section_skeleton(tmp_path: Path):
    docx_path = build_proposal_docx(
        str(tmp_path),
        {
            "notice_id": "notice-watch-1",
            "title": "Watch Opportunity",
            "url": "https://sam.gov/opp/watch/view",
            "agency": "FAA",
            "office": "AIO",
            "notice_type": "sources_sought",
            "deadline": "2026-04-01",
        },
        {
            "capability_statement_email": "Short outreach note",
        },
        "notice-watch-1_folder",
        package_type="opportunity_light",
    )

    document = Document(docx_path)
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
    flattened = " | ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)

    assert "OPPORTUNITY BRIEF" in text
    assert "Executive Summary" in text
    assert "4. Teaming Strategy" in text
    assert "Submitted to" in text
    assert "Primary Contact" in flattened


def test_build_intel_only_docx_writes_intel_metadata_and_placeholders(tmp_path: Path):
    docx_path = build_proposal_docx(
        str(tmp_path),
        {
            "notice_id": "notice-intel-1",
            "title": "Intel Opportunity",
            "url": "https://sam.gov/opp/intel/view",
            "agency": "DHS",
            "office": "CISA",
            "notice_type": "market_research",
        },
        {
            "internal_capture_summary": "Internal only summary",
        },
        "notice-intel-1_folder",
        package_type="intel_only",
    )

    document = Document(docx_path)
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
    flattened = " | ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)

    assert "INTEL BRIEF DRAFT" in text
    assert "Executive Summary" in text
    assert "6. Market Capacity Confirmation" in text
    assert "Submitted to" in text
    assert "Company" in flattened
