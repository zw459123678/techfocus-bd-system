from pathlib import Path

from docx import Document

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
