import json
from pathlib import Path

from docx import Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity
from scripts.docx.docx_render_from_json import (
    DEFAULT_TEMPLATE_DOCX,
    DEFAULT_TEMPLATE_JSON,
    build_template_docx,
    render,
)


def _all_doc_text(path: Path) -> str:
    document = Document(str(path))
    chunks = []
    for paragraph in document.paragraphs:
        if paragraph.text:
            chunks.append(paragraph.text)
    for section in document.sections:
        if section.header.paragraphs and section.header.paragraphs[0].text:
            chunks.append(section.header.paragraphs[0].text)
        if section.footer.paragraphs and section.footer.paragraphs[0].text:
            chunks.append(section.footer.paragraphs[0].text)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text:
                    chunks.append(cell.text)
    return "\n".join(chunks)


def test_build_template_docx_contains_external_tokens(tmp_path):
    output_path = tmp_path / "template.docx"
    build_template_docx(str(DEFAULT_TEMPLATE_JSON), str(output_path))

    text = _all_doc_text(output_path)
    assert "{{meta.title}}" in text
    assert "{{sections.technical_capability_matrix.table.rows.0.0}}" in text
    assert "{{meta.company_profile.Company}}" in text


def test_render_fills_external_template_without_unresolved_tokens(tmp_path):
    output_path = tmp_path / "rendered.docx"
    render("docs/docx_modular_kmss_filled.json", str(output_path), str(DEFAULT_TEMPLATE_DOCX))

    text = _all_doc_text(output_path)
    assert "HUD PD&R — Knowledge Management System and Services (KMSS)" in text
    assert "Cloud Hosting & Migration" in text
    assert "Lijuan (Ellie) Wang, Ph.D." in text
    assert "{{" not in text


def test_render_preserves_table_headers_and_trims_unused_rows(tmp_path):
    repo_root = Path(__file__).resolve().parents[2]
    opportunity_path = repo_root / "downloads/runs/2026-04-12_145116/GO_Opportunities/9d372e88818f4003868cec5818889602_6525VHA Enterprise Mammography Tracking System VA2/opportunity.json"
    payload_path = tmp_path / "payload.json"
    payload = build_docx_payload_seed_from_opportunity(json.loads(opportunity_path.read_text(encoding="utf-8")))
    payload_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    output_path = tmp_path / "trimmed.docx"
    render(str(payload_path), str(output_path), str(DEFAULT_TEMPLATE_DOCX))

    document = Document(str(output_path))
    table_rows = [[[cell.text.strip() for cell in row.cells] for row in table.rows] for table in document.tables]

    assert ["Project", "Agency", "Scope", "Relevance"] in [rows[0] for rows in table_rows if rows]
    assert ["Partner / Resource", "Capability Gap Addressed", "Role on Team"] in [rows[0] for rows in table_rows if rows]
    assert not any(rows[-1] == ["", "", "", ""] for rows in table_rows if rows and len(rows[-1]) == 4)


def test_render_expands_dynamic_block_sections_beyond_four_items(tmp_path):
    payload = json.loads(Path("docs/docx_modular_kmss_filled.json").read_text(encoding="utf-8"))
    sections = {section["key"]: section for section in payload["sections"]}

    sections["technical_capability_matrix"]["blocks"] = [
        {"type": "subheading", "text": "1.1 Technical Area One"},
        {"type": "paragraph", "text": "Technical body one."},
        {"type": "subheading", "text": "1.2 Technical Area Two"},
        {"type": "paragraph", "text": "Technical body two."},
        {"type": "subheading", "text": "1.3 Technical Area Three"},
        {"type": "paragraph", "text": "Technical body three."},
        {"type": "subheading", "text": "1.4 Technical Area Four"},
        {"type": "paragraph", "text": "Technical body four."},
        {"type": "subheading", "text": "1.5 Technical Area Five"},
        {"type": "paragraph", "text": "Technical body five."},
    ]
    sections["market_capacity_confirmation"]["blocks"] = [
        {"type": "paragraph", "text": "Opening text."},
        {"type": "subheading", "text": "Technical Depth"},
        {"type": "paragraph", "text": "Technical depth detail."},
        {"type": "subheading", "text": "Delivery Controls"},
        {"type": "paragraph", "text": "Delivery controls detail."},
        {"type": "subheading", "text": "Security Posture"},
        {"type": "paragraph", "text": "Security posture detail."},
        {"type": "subheading", "text": "Analytics Readiness"},
        {"type": "paragraph", "text": "Analytics readiness detail."},
        {"type": "subheading", "text": "Infrastructure Readiness"},
        {"type": "bullet", "text": "Bullet one."},
        {"type": "bullet", "text": "Bullet two."},
        {"type": "bullet", "text": "Bullet three."},
        {"type": "bullet", "text": "Bullet four."},
        {"type": "bullet", "text": "Bullet five."},
    ]

    payload_path = tmp_path / "payload.json"
    payload_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    output_path = tmp_path / "dynamic.docx"
    render(str(payload_path), str(output_path), str(DEFAULT_TEMPLATE_DOCX))

    text = _all_doc_text(output_path)
    assert "1.5 Technical Area Five" in text
    assert "Technical body five." in text
    assert "Analytics Readiness" in text
    assert "Bullet five." in text


def test_render_expands_dynamic_past_performance_and_differentiator_blocks(tmp_path):
    payload = json.loads(Path("docs/docx_modular_kmss_filled.json").read_text(encoding="utf-8"))
    sections = {section["key"]: section for section in payload["sections"]}

    sections["past_performance"]["blocks"] = [
        {"type": "subheading", "text": "Performance Highlights"},
        {"type": "highlight", "text": "Highlight One"},
        {"type": "paragraph", "text": "Detail one."},
        {"type": "highlight", "text": "Highlight Two"},
        {"type": "paragraph", "text": "Detail two."},
        {"type": "highlight", "text": "Highlight Three"},
        {"type": "paragraph", "text": "Detail three."},
        {"type": "highlight", "text": "Highlight Four"},
        {"type": "paragraph", "text": "Detail four."},
    ]
    sections["key_differentiators"]["blocks"] = [
        {"type": "paragraph", "text": "Differentiators intro."},
        {"type": "framed_item", "text": ["Item One", "Detail one."]},
        {"type": "framed_item", "text": ["Item Two", "Detail two."]},
        {"type": "framed_item", "text": ["Item Three", "Detail three."]},
        {"type": "framed_item", "text": ["Item Four", "Detail four."]},
        {"type": "framed_item", "text": ["Item Five", "Detail five."]},
        {"type": "framed_item", "text": ["Item Six", "Detail six."]},
    ]

    payload_path = tmp_path / "payload.json"
    payload_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    output_path = tmp_path / "dynamic-extra.docx"
    render(str(payload_path), str(output_path), str(DEFAULT_TEMPLATE_DOCX))

    text = _all_doc_text(output_path)
    assert "Highlight Four" in text
    assert "Detail four." in text
    assert "Item Six" in text
    assert "Detail six." in text


def test_render_expands_dynamic_key_personnel_and_teaming_blocks(tmp_path):
    payload = json.loads(Path("docs/docx_modular_kmss_filled.json").read_text(encoding="utf-8"))
    sections = {section["key"]: section for section in payload["sections"]}

    sections["key_personnel"]["blocks"] = [
        {"type": "subheading", "text": "2.1 Leadership Designations"},
        {"type": "paragraph", "text": "Leadership detail one."},
        {"type": "subheading", "text": "2.2 Staffing Alignment"},
        {"type": "paragraph", "text": "Staffing detail two."},
        {"type": "subheading", "text": "2.3 Surge Roles"},
        {"type": "paragraph", "text": "Surge detail three."},
        {"type": "subheading", "text": "2.4 Coverage"},
        {"type": "paragraph", "text": "Coverage detail four."},
    ]
    sections["teaming_strategy"]["blocks"] = [
        {"type": "subheading", "text": "4.1 Prime/Sub Accountability"},
        {"type": "paragraph", "text": "Accountability detail."},
        {"type": "subheading", "text": "4.2 Transition Readiness"},
        {"type": "paragraph", "text": "Transition detail."},
        {"type": "bullet", "text": "Bullet one."},
        {"type": "bullet", "text": "Bullet two."},
        {"type": "bullet", "text": "Bullet three."},
        {"type": "bullet", "text": "Bullet four."},
    ]

    payload_path = tmp_path / "payload.json"
    payload_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    output_path = tmp_path / "dynamic-personnel-teaming.docx"
    render(str(payload_path), str(output_path), str(DEFAULT_TEMPLATE_DOCX))

    text = _all_doc_text(output_path)
    assert "2.4 Coverage" in text
    assert "Coverage detail four." in text
    assert "Bullet four." in text


def test_render_removes_extra_blank_paragraphs_before_framed_tables(tmp_path):
    payload = json.loads(Path("docs/docx_modular_kmss_filled.json").read_text(encoding="utf-8"))
    sections = {section["key"]: section for section in payload["sections"]}
    sections["key_differentiators"]["blocks"] = [
        {"type": "paragraph", "text": "Differentiators intro."},
        {"type": "framed_item", "text": ["Item One", "Detail one."]},
        {"type": "framed_item", "text": ["Item Two", "Detail two."]},
        {"type": "framed_item", "text": ["Item Three", "Detail three."]},
        {"type": "framed_item", "text": ["Item Four", "Detail four."]},
        {"type": "framed_item", "text": ["Item Five", "Detail five."]},
        {"type": "framed_item", "text": ["Item Six", "Detail six."]},
    ]

    payload_path = tmp_path / "payload.json"
    payload_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    output_path = tmp_path / "no-blank-gap.docx"
    render(str(payload_path), str(output_path), str(DEFAULT_TEMPLATE_DOCX))

    document = Document(str(output_path))
    body = document.element.body
    found_framed_table = False
    for child in body.iterchildren():
        if isinstance(child, CT_Tbl):
            text = "".join(node.text or "" for node in child.iter() if getattr(node, "tag", "").endswith("}t"))
            if "Item One" in text:
                found_framed_table = True
                prev = child.getprevious()
                assert not (isinstance(prev, CT_P) and not "".join(node.text or "" for node in prev.iter() if getattr(node, "tag", "").endswith("}t")).strip())
                break
    assert found_framed_table
