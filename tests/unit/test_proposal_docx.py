from pathlib import Path

from docx import Document

from app.proposal_docx import _expand_text_blocks, build_proposal_docx


def test_expand_text_blocks_cleans_markdown_and_bullets():
    blocks = _expand_text_blocks("# Heading\n\n- first item\n* second item\nplain **bold** text")

    assert blocks == ["Heading", "", "• first item", "• second item", "plain bold text"]


def test_build_proposal_docx_writes_styled_docx_content(tmp_path: Path):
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

    assert docx_path.endswith("notice-123_fast_bid.docx")
    document = Document(docx_path)
    text = "\n".join(p.text for p in document.paragraphs if p.text.strip())

    assert "Outreach Draft" not in text
    assert "Proposal Draft" in text
    assert "Opportunity Overview" in text
    assert "Capability Summary" in text
    assert "Fast response" in text
    assert "AI engineering support" in text
    assert "**" not in text

    first_table = document.tables[0]
    flattened = " | ".join(cell.text for row in first_table.rows for cell in row.cells)
    assert "Agency" in flattened
    assert "Air Force" in flattened
    assert "Package Type" in flattened
    assert "fast_bid" in flattened
