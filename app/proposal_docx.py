import os
from typing import Dict, List, Tuple

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUTPUT_DIR_NAME = os.path.join('outputs', 'proposals')


def _clean_inline_markdown(text: str) -> str:
    text = (text or '').replace('**', '').replace('__', '').replace('`', '')
    if text.startswith('* '):
        text = '• ' + text[2:]
    return text.replace('\t', ' ').strip()


def _expand_text_blocks(text: str) -> List[str]:
    raw = (text or '').replace('\r\n', '\n').replace('\r', '\n')
    blocks: List[str] = []
    for chunk in raw.split('\n'):
        line = _clean_inline_markdown(chunk)
        if not line:
            if blocks and blocks[-1] != '':
                blocks.append('')
            continue
        if line.startswith('#'):
            line = line.lstrip('#').strip()
        if '* ' in line and not line.startswith('• '):
            parts = [p.strip() for p in line.split('* ') if p.strip()]
            if len(parts) > 1:
                for part in parts:
                    blocks.append('• ' + part)
                continue
        if line.startswith('- '):
            line = '• ' + line[2:]
        blocks.append(line)
    while blocks and blocks[-1] == '':
        blocks.pop()
    return blocks


def _build_section_plan(package_type: str, docs: Dict[str, str]) -> List[Tuple[str, str]]:
    if package_type == 'full_proposal':
        return [
            ('Executive Summary', docs.get('executive_summary', docs.get('capability_summary', ''))),
            ('Technical Approach', docs.get('technical_approach', '')),
            ('Management Approach', docs.get('management_approach', '')),
            ('Staffing / Key Personnel', docs.get('staffing_plan', '')),
            ('Past Performance', docs.get('past_performance', docs.get('relevant_experience', ''))),
            ('Pricing Assumptions', docs.get('pricing_assumptions', '')),
            ('Submission Email', docs.get('submission_email', '')),
        ]
    if package_type == 'fast_bid':
        return [
            ('Capability Summary', docs.get('capability_summary', '')),
            ('Concise Technical Response', docs.get('technical_response', docs.get('technical_approach', ''))),
            ('Relevant Experience', docs.get('relevant_experience', '')),
            ('Compliance Bullets', docs.get('compliance_bullets', '')),
            ('Submission Email', docs.get('submission_email', '')),
        ]
    if package_type == 'capture_response':
        return [
            ('Sources Sought / RFI Response', docs.get('sources_sought_draft', '')),
            ('Capability Summary', docs.get('capability_summary', '')),
            ('Relevant Experience', docs.get('relevant_experience', '')),
            ('Compliance Bullets', docs.get('compliance_bullets', '')),
            ('Submission Email', docs.get('submission_email', '')),
        ]
    if package_type == 'opportunity_light':
        return [
            ('Capability Statement Email', docs.get('capability_statement_email', '')),
            ('Interest Notice', docs.get('interest_notice', '')),
        ]
    if package_type == 'intel_only':
        return [
            ('Internal Capture Summary', docs.get('internal_capture_summary', '')),
            ('Interest Notice', docs.get('interest_notice', '')),
        ]
    return [('Archive Note', docs.get('internal_capture_summary', ''))]


def _set_cell_text(cell, text: str, bold: bool = False):
    cell.text = ''
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(10.5)


def _set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement('w:tblHeader')
    tbl_header.set(qn('w:val'), 'true')
    tr_pr.append(tbl_header)


def _configure_document_styles(document: Document):
    normal = document.styles['Normal']
    normal.font.name = 'Aptos'
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), '等线')
    normal.font.size = Pt(10.5)

    for style_name, size, color in [('Title', 20, RGBColor(31, 78, 121)), ('Heading 1', 14, RGBColor(31, 78, 121)), ('Heading 2', 12, RGBColor(47, 84, 150))]:
        style = document.styles[style_name]
        style.font.name = 'Aptos'
        style._element.rPr.rFonts.set(qn('w:eastAsia'), '等线')
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color


def _set_page_layout(document: Document):
    section = document.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)
    section.start_type = WD_SECTION_START.NEW_PAGE


def _add_cover(document: Document, opportunity: Dict, package_type: str, title_prefix: str):
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(title_prefix)
    run.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = RGBColor(31, 78, 121)

    p2 = document.add_paragraph(style='Title')
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.add_run(opportunity.get('title', 'Untitled Opportunity'))

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle.add_run(f"Prepared by OpenClaw • Package: {package_type.replace('_', ' ').title()}")
    subtitle_run.italic = True
    subtitle_run.font.size = Pt(10.5)


def _add_metadata_table(document: Document, opportunity: Dict, package_type: str):
    document.add_paragraph('Opportunity Overview', style='Heading 1')
    table = document.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'
    table.autofit = True
    _set_repeat_table_header(table.rows[0])
    _set_cell_text(table.rows[0].cells[0], 'Field', bold=True)
    _set_cell_text(table.rows[0].cells[1], 'Value', bold=True)

    fields = [
        ('Title', opportunity.get('title', 'N/A')),
        ('Agency', opportunity.get('agency', 'N/A') or 'N/A'),
        ('Office', opportunity.get('office', 'N/A') or 'N/A'),
        ('Set-Aside', opportunity.get('set_aside', 'N/A') or 'N/A'),
        ('NAICS', opportunity.get('naics_code', 'N/A') or 'N/A'),
        ('Package Type', package_type),
        ('SAM.gov URL', opportunity.get('url', 'N/A') or 'N/A'),
    ]
    for label, value in fields:
        row = table.add_row().cells
        _set_cell_text(row[0], label, bold=True)
        _set_cell_text(row[1], str(value))


def _add_section_body(document: Document, heading: str, body: str):
    document.add_paragraph(heading, style='Heading 1')
    for block in _expand_text_blocks(body):
        if not block:
            document.add_paragraph('')
            continue
        if block.startswith('• '):
            p = document.add_paragraph(style='List Bullet')
            p.add_run(block[2:])
        else:
            p = document.add_paragraph(style='Normal')
            p.add_run(block)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15


def _add_footer(section, opportunity: Dict):
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer.add_run(f"{opportunity.get('title', 'Proposal Draft')} • OpenClaw generated draft")
    footer_run.font.size = Pt(8)
    footer_run.italic = True


def build_proposal_docx(repo_root: str, opportunity: Dict, docs: Dict[str, str], folder_name: str, package_type: str = 'full_proposal') -> str:
    out_dir = os.path.join(repo_root, OUTPUT_DIR_NAME)
    os.makedirs(out_dir, exist_ok=True)

    opp_id = opportunity.get('notice_id') or opportunity.get('opp_id') or folder_name.split('_')[0]
    filename = f"{opp_id}_{package_type}.docx"
    docx_path = os.path.join(out_dir, filename)

    title_prefix = 'Proposal Draft'
    if package_type == 'opportunity_light':
        title_prefix = 'Outreach Draft'
    elif package_type == 'capture_response':
        title_prefix = 'Capture Response Draft'

    document = Document()
    _configure_document_styles(document)
    _set_page_layout(document)
    _add_cover(document, opportunity, package_type, title_prefix)
    document.add_page_break()
    _add_metadata_table(document, opportunity, package_type)

    for heading, body in _build_section_plan(package_type, docs):
        if body:
            _add_section_body(document, heading, body)

    _add_footer(document.sections[0], opportunity)
    document.core_properties.title = f"{title_prefix} - {opportunity.get('title', '')}"
    document.core_properties.author = 'OpenClaw'
    document.core_properties.subject = package_type
    document.save(docx_path)
    return docx_path
