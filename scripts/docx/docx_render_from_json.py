import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from scripts.docx.template_engine import render_using_template

ACCENT_BLUE = RGBColor(31, 77, 120)
SUBTLE_BLUE = RGBColor(46, 116, 181)
MUTED_GRAY = RGBColor(96, 96, 96)
LIGHT_BLUE_FILL = 'D9EAF7'
ALT_FILL = 'F7FBFE'

DEFAULT_TEMPLATE_DOCX = REPO_ROOT / 'knowledge_base' / 'templates' / 'docx' / 'capability_statement_template.docx'
DEFAULT_TEMPLATE_JSON = REPO_ROOT / 'knowledge_base' / 'templates' / 'docx' / 'capability_statement_template.json'


def configure_document_styles(document: Document):
    normal = document.styles['Normal']
    normal.font.name = 'Arial'
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), 'Arial')
    normal.font.size = Pt(10)

    for style_name, size, color in [('Title', 28, ACCENT_BLUE), ('Heading 1', 16, SUBTLE_BLUE), ('Heading 2', 13, SUBTLE_BLUE)]:
        style = document.styles[style_name]
        style.font.name = 'Arial'
        style._element.rPr.rFonts.set(qn('w:eastAsia'), 'Arial')
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color


def set_page_layout(document: Document):
    section = document.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)
    section.start_type = WD_SECTION_START.NEW_PAGE


def _company_profile(meta: dict) -> dict:
    return meta.get('company_profile', {}) or {}


def _submitted_to(meta: dict, contacts: dict) -> dict:
    return meta.get('submitted_to', {}) or contacts.get('submitted_to', {}) or {}


def add_header_footer(document: Document, meta: dict, contacts: dict = None):
    contacts = contacts or {}
    profile = _company_profile(meta)
    submitted_to = _submitted_to(meta, contacts)
    header_parts = [
        compact(profile.get('Company')),
        f"CAGE {compact(profile.get('CAGE'))}" if profile.get('CAGE') else '',
        f"UEI {compact(profile.get('UEI'))}" if profile.get('UEI') else '',
        compact(profile.get('GSA MAS')),
        compact(profile.get('Status')),
    ]
    footer_parts = [
        compact(meta.get('opportunity_name') or meta.get('subtitle') or meta.get('title')),
        compact(profile.get('Company')),
        compact(submitted_to.get('email') or profile.get('Email')),
        compact(profile.get('Phone')),
    ]
    for section in document.sections:
        header = section.header.paragraphs[0]
        header.alignment = WD_ALIGN_PARAGRAPH.CENTER
        hr = header.add_run('  |  '.join(part for part in header_parts if part and part != 'N/A'))
        hr.font.name = 'Arial'
        hr.font.size = Pt(8)
        hr.font.color.rgb = MUTED_GRAY

        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = footer.add_run('  |  '.join(part for part in footer_parts if part and part != 'N/A') + '    Page PAGE of NUMPAGES')
        fr.font.name = 'Arial'
        fr.font.size = Pt(8)
        fr.font.color.rgb = MUTED_GRAY


def add_module7_contact_tables(document: Document, meta: dict, contacts: dict = None):
    contacts = contacts or {}
    profile = _company_profile(meta)
    primary = contacts.get('primary_poc', {}) or {}
    technical = contacts.get('technical_poc', {}) or {}
    submitted_to = _submitted_to(meta, contacts)

    table = document.add_table(rows=2, cols=2)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ['Primary POC & Authority', 'Technical Verification POC']
    for idx, text in enumerate(headers):
        shade_cell(table.rows[0].cells[idx], '1F3864')
        set_cell_text(table.rows[0].cells[idx], text, bold=True, color=RGBColor(255, 255, 255))

    left_lines = [
        compact(primary.get('name') or profile.get('POC')),
        compact(primary.get('title')),
        f"CAGE: {compact(profile.get('CAGE'))}" if profile.get('CAGE') else '',
        f"DUNS: {compact(profile.get('DUNS'))}" if profile.get('DUNS') else '',
        f"UEI: {compact(profile.get('UEI'))}" if profile.get('UEI') else '',
        compact(profile.get('GSA MAS')),
        f"P: {compact(primary.get('phone') or profile.get('Phone'))}" if (primary.get('phone') or profile.get('Phone')) else '',
        f"E: {compact(primary.get('email') or profile.get('Email'))}" if (primary.get('email') or profile.get('Email')) else '',
        f"W: {compact(profile.get('Web'))}" if profile.get('Web') else '',
        compact(profile.get('Address')),
    ]
    right_lines = [
        compact(technical.get('name')),
        compact(technical.get('title')),
        f"E: {compact(technical.get('email'))}" if technical.get('email') else '',
        f"P: {compact(technical.get('phone'))}" if technical.get('phone') else '',
    ]
    for cell, lines in [(table.rows[1].cells[0], left_lines), (table.rows[1].cells[1], right_lines)]:
        cell.text = ''
        for idx, line in enumerate(line for line in lines if line and line != 'N/A'):
            p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(line)
            r.font.name = 'Arial'
            r.font.size = Pt(9.5)

    document.add_paragraph('')
    h = document.add_paragraph('Submitted to', style='Heading 2')
    h.paragraph_format.space_before = Pt(12)

    table2 = document.add_table(rows=1, cols=2)
    table2.style = 'Table Grid'
    table2.alignment = WD_TABLE_ALIGNMENT.CENTER
    left = table2.rows[0].cells[0]
    right = table2.rows[0].cells[1]
    shade_cell(left, 'D6E4F0')
    left.text = ''
    for idx, line in enumerate([
        'Primary Contact',
        compact(submitted_to.get('name')),
        compact(submitted_to.get('email')),
    ]):
        p = left.paragraphs[0] if idx == 0 else left.add_paragraph()
        r = p.add_run(line)
        r.font.name = 'Arial'
        r.font.size = Pt(9.5)
        if idx == 0:
            r.bold = True
    right.text = ''
    for idx, line in enumerate([
        'Organization',
        compact(submitted_to.get('organization') or meta.get('agency')),
        compact(meta.get('office')),
    ]):
        p = right.paragraphs[0] if idx == 0 else right.add_paragraph()
        r = p.add_run(line)
        r.font.name = 'Arial'
        r.font.size = Pt(9.5)
        if idx == 0:
            r.bold = True

    spacer = document.add_paragraph('')
    spacer.paragraph_format.space_before = Pt(10)
    spacer.paragraph_format.space_after = Pt(6)


def add_module7_signature(document: Document, meta: dict):
    profile = _company_profile(meta)
    signature_parts = [
        compact(profile.get('Company')),
        f"CAGE {compact(profile.get('CAGE'))}" if profile.get('CAGE') else '',
        compact(profile.get('GSA MAS')),
        compact(profile.get('Status')),
        compact(profile.get('Email')),
        compact(profile.get('Phone')),
        compact(profile.get('Web')),
    ]
    p = document.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    top = OxmlElement('w:top')
    top.set(qn('w:val'), 'single')
    top.set(qn('w:color'), '1F3864')
    top.set(qn('w:sz'), '8')
    top.set(qn('w:space'), '6')
    pBdr.append(top)
    pPr.append(pBdr)
    r = p.add_run('  |  '.join(part for part in signature_parts if part and part != 'N/A'))
    r.font.name = 'Arial'
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(89, 89, 89)


def compact(value: str) -> str:
    value = str(value or '').strip()
    return value if value else 'N/A'


def shade_cell(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text: str, bold: bool = False, color=None):
    cell.text = ''
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(10)
    if color:
        run.font.color.rgb = color


def add_cover(document: Document, meta: dict):
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(meta.get('title', 'Document Template'))
    run.bold = True
    run.font.size = Pt(28)
    run.font.color.rgb = ACCENT_BLUE

    p2 = document.add_paragraph(style='Title')
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(4)
    r2 = p2.add_run(meta.get('subtitle', ''))
    r2.font.size = Pt(16)

    banner = meta.get('banner', '')
    if banner:
        p3 = document.add_paragraph()
        p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p3.paragraph_format.space_after = Pt(8)
        r3 = p3.add_run(banner)
        r3.font.size = Pt(10)
        r3.font.color.rgb = MUTED_GRAY
        r3.italic = True


def add_company_profile_table(document: Document, meta: dict):
    profile = meta.get('company_profile', {})
    if not profile:
        return
    document.add_paragraph('Company', style='Heading 2')
    items = list(profile.items())
    table = document.add_table(rows=0, cols=4)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    try:
        widths = [Inches(1.15), Inches(2.15), Inches(1.15), Inches(2.15)]
        for idx, w in enumerate(widths):
            table.columns[idx].width = w
    except Exception:
        pass
    for i in range(0, len(items), 2):
        row = table.add_row().cells
        left = items[i]
        right = items[i + 1] if i + 1 < len(items) else ('', '')
        for cell in row:
            shade_cell(cell, ALT_FILL)
        set_cell_text(row[0], str(left[0]), bold=True)
        set_cell_text(row[1], compact(left[1]))
        set_cell_text(row[2], str(right[0]), bold=True)
        set_cell_text(row[3], compact(right[1]))

    document.add_paragraph('')

    submitted = meta.get('submitted_to', {})
    if submitted:
        document.add_paragraph('Submitted to', style='Heading 2')
        p = document.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.add_run(compact(submitted.get('name'))).bold = True
        if submitted.get('email'):
            p2 = document.add_paragraph(compact(submitted.get('email')))
            p2.paragraph_format.space_after = Pt(6)


def add_metadata_table(document: Document, meta: dict):
    document.add_page_break()
    document.add_paragraph('Document Overview', style='Heading 1')
    table = document.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    try:
        table.columns[0].width = Inches(1.8)
        table.columns[1].width = Inches(4.7)
    except Exception:
        pass
    shade_cell(table.rows[0].cells[0], LIGHT_BLUE_FILL)
    shade_cell(table.rows[0].cells[1], LIGHT_BLUE_FILL)
    set_cell_text(table.rows[0].cells[0], 'Field', bold=True, color=ACCENT_BLUE)
    set_cell_text(table.rows[0].cells[1], 'Value', bold=True, color=ACCENT_BLUE)

    fields = [
        ('Opportunity Name', meta.get('opportunity_name')),
        ('Agency', meta.get('agency')),
        ('Office', meta.get('office')),
        ('Notice ID', meta.get('notice_id')),
        ('Notice Type', meta.get('notice_type')),
        ('Posted Date', meta.get('posted_date')),
        ('Deadline', meta.get('deadline')),
        ('Inactive Date', meta.get('inactive_date')),
        ('Set-Aside', meta.get('set_aside')),
        ('NAICS', meta.get('naics_code')),
        ('URL', meta.get('url')),
    ]
    for idx, (label, value) in enumerate(fields):
        row = table.add_row().cells
        if idx % 2 == 0:
            shade_cell(row[0], ALT_FILL)
            shade_cell(row[1], ALT_FILL)
        set_cell_text(row[0], label, bold=True)
        set_cell_text(row[1], compact(value))


def add_table_section(document: Document, section: dict):
    table_payload = section.get('table', {})
    headers = table_payload.get('headers', [])
    rows = table_payload.get('rows', [])
    if not headers:
        return
    table = document.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    try:
        if len(headers) == 3:
            widths = [Inches(1.8), Inches(3.6), Inches(1.7)]
            for idx, w in enumerate(widths):
                table.columns[idx].width = w
        elif len(headers) == 4:
            widths = [Inches(1.5), Inches(1.3), Inches(2.7), Inches(1.4)]
            for idx, w in enumerate(widths):
                table.columns[idx].width = w
    except Exception:
        pass
    for idx, header in enumerate(headers):
        shade_cell(table.rows[0].cells[idx], LIGHT_BLUE_FILL)
        set_cell_text(table.rows[0].cells[idx], str(header), bold=True, color=ACCENT_BLUE)
    for ridx, row_data in enumerate(rows):
        row = table.add_row().cells
        for cidx, value in enumerate(row_data):
            if ridx % 2 == 0:
                shade_cell(row[cidx], ALT_FILL)
            set_cell_text(row[cidx], str(value))


def add_block(document: Document, block: dict):
    block_type = block.get('type', 'paragraph')
    text = block.get('text', '')
    if block_type == 'paragraph':
        p = document.add_paragraph(text)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.05
    elif block_type == 'bullet':
        p = document.add_paragraph(text, style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
    elif block_type == 'numbered':
        p = document.add_paragraph(text, style='List Number')
        p.paragraph_format.space_after = Pt(2)
    elif block_type == 'subheading':
        p = document.add_paragraph(text, style='Heading 2')
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
    elif block_type == 'highlight':
        p = document.add_paragraph(text, style='Heading 2')
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(3)
    elif block_type == 'framed_item':
        table = document.add_table(rows=1, cols=1)
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.rows[0].cells[0]
        paragraphs = text if isinstance(text, list) else [str(text)]
        cell.text = ''
        for idx, part in enumerate(paragraphs):
            p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(part)
            run.font.size = Pt(10)
            if idx == 0:
                run.bold = True
                run.font.color.rgb = ACCENT_BLUE
    elif block_type == 'table':
        rows = block.get('rows', [])
        if rows:
            table = document.add_table(rows=0, cols=len(rows[0]))
            table.style = 'Table Grid'
            for row_data in rows:
                row = table.add_row().cells
                for idx, value in enumerate(row_data):
                    row[idx].text = str(value)
    else:
        document.add_paragraph(text)


def build_template_docx(json_path: str, output_path: str):
    data = json.loads(Path(json_path).read_text(encoding='utf-8'))
    document = Document()
    configure_document_styles(document)
    set_page_layout(document)
    add_header_footer(document, data.get('meta', {}), data.get('contacts', {}))
    add_cover(document, data.get('meta', {}))
    add_company_profile_table(document, data.get('meta', {}))

    first_section = True
    for section in data.get('sections', []):
        if not first_section:
            document.add_page_break()
        first_section = False
        title_p = document.add_paragraph(section.get('title', 'Untitled Section'), style='Heading 1')
        title_p.paragraph_format.space_before = Pt(12)
        title_p.paragraph_format.space_after = Pt(3)
        intro = section.get('intro')
        if intro:
            p = document.add_paragraph()
            run = p.add_run(intro)
            run.italic = True
            run.font.color.rgb = MUTED_GRAY
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.line_spacing = 1.03
        if section.get('type') == 'table_section':
            add_table_section(document, section)
        if section.get('key') == 'points_of_contact_and_closing':
            add_module7_contact_tables(document, data.get('meta', {}), data.get('contacts', {}))
            for block in section.get('blocks', []):
                add_block(document, block)
            add_module7_signature(document, data.get('meta', {}))
        else:
            for block in section.get('blocks', []):
                add_block(document, block)

    document.save(output_path)
    return output_path


def render(json_path: str, output_path: str, template_path: str = None):
    final_template_path = str(template_path or DEFAULT_TEMPLATE_DOCX)
    rendered_path = render_using_template(json_path, output_path, final_template_path)
    print(rendered_path)
    return rendered_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Render proposal DOCX from JSON using a tracked DOCX template.')
    parser.add_argument('input_json', help='Path to the filled JSON payload.')
    parser.add_argument('output_docx', help='Path to the rendered DOCX output.')
    parser.add_argument(
        '--template',
        default=str(DEFAULT_TEMPLATE_DOCX),
        help='Path to the tracked DOCX template.',
    )
    parser.add_argument(
        '--build-template',
        action='store_true',
        help='Build a DOCX template from the JSON structure instead of filling an existing DOCX template.',
    )
    args = parser.parse_args()

    if args.build_template:
        output_path = build_template_docx(args.input_json, args.output_docx)
        print(output_path)
        raise SystemExit(0)

    render(args.input_json, args.output_docx, args.template)
