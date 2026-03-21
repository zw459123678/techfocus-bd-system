import zipfile
from pathlib import Path

from app.proposal_docx import _expand_text_blocks, build_proposal_docx


def test_expand_text_blocks_cleans_markdown_and_bullets():
    blocks = _expand_text_blocks("# Heading\n\n- first item\n* second item\nplain **bold** text")

    assert blocks == ["Heading", "", "• first item", "• second item", "plain bold text"]


def test_build_proposal_docx_writes_clean_docx_content(tmp_path: Path):
    docx_path = build_proposal_docx(
        str(tmp_path),
        {
            "notice_id": "notice-123",
            "title": "Zero Trust Support",
            "url": "https://sam.gov/opp/123/view",
            "agency": "Air Force",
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
    assert Path(docx_path).exists()

    with zipfile.ZipFile(docx_path) as zf:
        document_xml = zf.read("word/document.xml").decode("utf-8")

    assert "Capability Summary" in document_xml
    assert "• Fast response" in document_xml
    assert "AI engineering support" in document_xml
    assert "**" not in document_xml
