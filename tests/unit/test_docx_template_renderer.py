import json
from pathlib import Path

from docx import Document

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
