from pathlib import Path

from docx import Document

from app.proposal_docx import _expand_text_blocks, build_proposal_docx


def test_expand_text_blocks_cleans_markdown_and_bullets():
    blocks = _expand_text_blocks("# Heading\n\n- first item\n* second item\nplain **bold** text")
    assert blocks == ["Heading", "", "• first item", "• second item", "plain bold text"]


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
    flattened = " | ".join(cell.text for row in document.tables[0].rows for cell in row.cells)
    header_text = "\n".join(p.text for p in document.sections[0].header.paragraphs)

    assert "Quick Proposal Draft" in text
    assert "Fast-turn Response Package" in text
    assert "Bid Snapshot" in text
    assert "Rapid Response Intent" in text
    assert "Fast response" in text
    assert "Quick-turn proposal for actionable GO stage" in flattened
    assert "Quick Proposal" in header_text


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
    flattened = " | ".join(cell.text for row in document.tables[0].rows for cell in row.cells)
    header_text = "\n".join(p.text for p in document.sections[0].header.paragraphs)

    assert "Formal Proposal Draft" in text
    assert "Formal Response Package" in text
    assert "Proposal Overview" in text
    assert "Proposal Readiness" in text
    assert "Technical Approach" in text
    assert "Formal bid-ready proposal draft" in flattened
    assert "Formal Proposal" in header_text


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
            "capability_summary": "Capture positioning summary",
            "sources_sought_draft": "Response body",
            "relevant_experience": "Relevant experience",
            "compliance_bullets": "- compliant",
            "submission_email": "Response email",
        },
        "notice-789_folder",
        package_type="capture_response",
    )

    document = Document(docx_path)
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
    flattened = " | ".join(cell.text for row in document.tables[0].rows for cell in row.cells)

    assert "Capture Response Draft" in text
    assert "Capture / Sources Sought Package" in text
    assert "Capture Overview" in text
    assert "Capture Positioning Intent" in text
    assert "Capture Positioning Summary" in text
    assert "Capture-stage response / positioning draft" in flattened
