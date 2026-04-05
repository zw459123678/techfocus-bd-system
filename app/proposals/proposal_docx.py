import os
from typing import Dict, List, Tuple

from app.proposals.package_sections import get_section_manifest, placeholder_for_package, resolve_section_body

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUTPUT_DIR_NAME = os.path.join('outputs', 'proposals')
ACCENT_BLUE = RGBColor(31, 78, 121)
SUBTLE_BLUE = RGBColor(47, 84, 150)
MUTED_GRAY = RGBColor(96, 96, 96)

DOCX_PROFILES = {
    'full_proposal': {
        'title_prefix': 'Formal Proposal Draft',
        'overview_title': 'Proposal Overview',
        'cover_label': 'Formal Response Package',
        'show_divider': True,
        'emphasize_intro': True,
        'stage_summary_title': 'Proposal Readiness',
        'stage_summary_lines': [
            'Use this version for mature GO-BID opportunities.',
            'Best suited for formal review, internal alignment, and submission preparation.',
        ],
    },
    'fast_bid': {
        'title_prefix': 'Quick Proposal Draft',
        'overview_title': 'Bid Snapshot',
        'cover_label': 'Fast-turn Response Package',
        'show_divider': False,
        'emphasize_intro': True,
        'stage_summary_title': 'Rapid Response Intent',
        'stage_summary_lines': [
            'Use this version for time-sensitive actionable GO opportunities.',
            'Optimized for speed, concise review, and fast-turn submission prep.',
        ],
    },
    'capture_response': {
        'title_prefix': 'Capture Response Draft',
        'overview_title': 'Capture Overview',
        'cover_label': 'Capture / Sources Sought Package',
        'show_divider': True,
        'emphasize_intro': False,
        'stage_summary_title': 'Capture Positioning Intent',
        'stage_summary_lines': [
            'Use this version for Sources Sought, RFI, and early capture work.',
            'Structured to support positioning, relevance signaling, and capture follow-up.',
        ],
    },
    'capability_statement': {
        'title_prefix': 'Capability Statement',
        'overview_title': 'Capability Snapshot',
        'cover_label': 'Capability Statement / Sources Sought Attachment',
        'show_divider': False,
        'emphasize_intro': False,
        'stage_summary_title': 'Document Purpose',
        'stage_summary_lines': [
            'Use this version as an external-facing capability statement attachment for sources sought and early capture outreach.',
            'Optimized for concise, scannable positioning rather than long-form proposal narrative.',
        ],
    },
    'opportunity_light': {
        'title_prefix': 'Outreach Draft',
        'overview_title': 'Outreach Snapshot',
        'cover_label': 'Lightweight Outreach Package',
        'show_divider': False,
        'emphasize_intro': False,
        'stage_summary_title': 'Outreach Intent',
        'stage_summary_lines': [
            'Use this version for lightweight opportunity touchpoints and initial outreach.',
            'Best suited for concise capability positioning rather than formal proposal depth.',
        ],
    },
    'intel_only': {
        'title_prefix': 'Intel Brief Draft',
        'overview_title': 'Intel Brief Overview',
        'cover_label': 'Internal Capture Brief',
        'show_divider': False,
        'emphasize_intro': False,
        'stage_summary_title': 'Internal Use Intent',
        'stage_summary_lines': [
            'Use this version for internal capture tracking and decision support.',
            'Not intended as an external-facing formal response package.',
        ],
    },
}


def _profile_for(package_type: str) -> Dict[str, object]:
    return DOCX_PROFILES.get(package_type, DOCX_PROFILES['full_proposal'])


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
    return [
        (str(section['heading']), resolve_section_body(docs, section))
        for section in get_section_manifest(package_type)
    ]


def _set_cell_text(cell, text: str, bold: bool = False, color=None):
    cell.text = ''
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(10.5)
    if color:
        run.font.color.rgb = color


def _set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement('w:tblHeader')
    tbl_header.set(qn('w:val'), 'true')
    tr_pr.append(tbl_header)


def _shade_cell(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), fill)
    tc_pr.append(shd)


def _configure_document_styles(document: Document):
    normal = document.styles['Normal']
    normal.font.name = 'Aptos'
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), '等线')
    normal.font.size = Pt(10.5)

    for style_name, size, color in [('Title', 20, ACCENT_BLUE), ('Heading 1', 14, ACCENT_BLUE), ('Heading 2', 12, SUBTLE_BLUE)]:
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


def _add_divider(document: Document):
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('—' * 30)
    run.font.color.rgb = SUBTLE_BLUE
    run.font.size = Pt(10)


def _compact_value(value: str) -> str:
    normalized = str(value or '').strip()
    return normalized if normalized else 'N/A'


def _cover_metadata_line(opportunity: Dict, package_type: str) -> str:
    details = [
        f"Agency: {_compact_value(opportunity.get('agency'))}",
        f"Notice ID: {_compact_value(opportunity.get('notice_id') or opportunity.get('solicitation_number'))}",
        f"Notice Type: {_compact_value(opportunity.get('notice_type'))}",
    ]
    if package_type == 'intel_only':
        details.append(f"Office: {_compact_value(opportunity.get('office'))}")
    else:
        details.append(f"Deadline: {_compact_value(opportunity.get('deadline'))}")
    return '   |   '.join(details)


def _add_cover(document: Document, opportunity: Dict, package_type: str, profile: Dict[str, object]):
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(str(profile['title_prefix']))
    run.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = ACCENT_BLUE

    p2 = document.add_paragraph(style='Title')
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(8)
    p2.add_run(opportunity.get('title', 'Untitled Opportunity'))

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_text = str(profile['cover_label']) if package_type == 'capability_statement' else f"Prepared by OpenClaw • {profile['cover_label']}"
    subtitle_run = subtitle.add_run(subtitle_text)
    subtitle_run.italic = True
    subtitle_run.font.size = Pt(10.5)
    subtitle_run.font.color.rgb = MUTED_GRAY

    meta = document.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_run = meta.add_run(_cover_metadata_line(opportunity, package_type))
    meta_run.font.size = Pt(9.5)
    meta_run.font.color.rgb = MUTED_GRAY

    if profile.get('show_divider'):
        _add_divider(document)


def _metadata_fields(opportunity: Dict, package_type: str) -> List[Tuple[str, str]]:
    base = [
        ('Title', _compact_value(opportunity.get('title'))),
        ('Notice ID', _compact_value(opportunity.get('notice_id') or opportunity.get('solicitation_number'))),
        ('Notice Type', _compact_value(opportunity.get('notice_type'))),
        ('Agency', _compact_value(opportunity.get('agency'))),
        ('Office', _compact_value(opportunity.get('office'))),
        ('Set-Aside', _compact_value(opportunity.get('set_aside'))),
        ('NAICS', _compact_value(opportunity.get('naics_code'))),
        ('Deadline', _compact_value(opportunity.get('deadline'))),
        ('Clearance / Vetting', _compact_value(opportunity.get('clearance_required'))),
        ('Contract Vehicle', _compact_value(opportunity.get('contract_vehicle') or opportunity.get('contract_type'))),
        ('Response Type', _compact_value(opportunity.get('response_type'))),
        ('Package Type', package_type.replace('_', ' ').title()),
        ('SAM.gov URL', _compact_value(opportunity.get('url'))),
    ]
    if package_type == 'full_proposal':
        return base + [('Document Intent', 'Formal bid-ready proposal draft')]
    if package_type == 'fast_bid':
        return base + [('Document Intent', 'Quick-turn proposal for actionable GO stage')]
    if package_type == 'capture_response':
        return base + [('Document Intent', 'Capture-stage response / positioning draft')]
    if package_type == 'capability_statement':
        return base + [('Document Intent', 'External-facing capability statement attachment')]
    if package_type == 'opportunity_light':
        return base + [('Document Intent', 'Lightweight outreach / interest package')]
    if package_type == 'intel_only':
        return base + [('Document Intent', 'Internal intel brief for capture tracking')]
    return base


def _add_metadata_table(document: Document, opportunity: Dict, package_type: str, profile: Dict[str, object]):
    document.add_paragraph(str(profile['overview_title']), style='Heading 1')
    table = document.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'
    table.autofit = True
    _set_repeat_table_header(table.rows[0])
    _shade_cell(table.rows[0].cells[0], 'D9EAF7')
    _shade_cell(table.rows[0].cells[1], 'D9EAF7')
    _set_cell_text(table.rows[0].cells[0], 'Field', bold=True, color=ACCENT_BLUE)
    _set_cell_text(table.rows[0].cells[1], 'Value', bold=True, color=ACCENT_BLUE)

    for idx, (label, value) in enumerate(_metadata_fields(opportunity, package_type)):
        row = table.add_row().cells
        if idx % 2 == 0:
            _shade_cell(row[0], 'F7FBFE')
            _shade_cell(row[1], 'F7FBFE')
        _set_cell_text(row[0], label, bold=True)
        _set_cell_text(row[1], str(value))


def _add_stage_summary(document: Document, profile: Dict[str, object]):
    document.add_paragraph(str(profile['stage_summary_title']), style='Heading 2')
    for line in profile.get('stage_summary_lines', []):
        p = document.add_paragraph(style='List Bullet')
        p.add_run(str(line))
        p.paragraph_format.space_after = Pt(4)


def _add_section_body(document: Document, heading: str, body: str, emphasize_intro: bool):
    heading_p = document.add_paragraph(heading, style='Heading 1')
    heading_p.paragraph_format.space_before = Pt(12)
    heading_p.paragraph_format.space_after = Pt(6)

    blocks = _expand_text_blocks(body)
    if not blocks:
        placeholder = document.add_paragraph(style='Normal')
        placeholder_run = placeholder.add_run(body or 'Pending manual completion.')
        placeholder_run.italic = True
        placeholder_run.font.color.rgb = MUTED_GRAY
        placeholder.paragraph_format.space_after = Pt(6)
        return

    if emphasize_intro and blocks and blocks[0] and not blocks[0].startswith('• '):
        intro = document.add_paragraph(style='Normal')
        intro_run = intro.add_run(blocks[0])
        intro_run.bold = True
        intro_run.font.color.rgb = SUBTLE_BLUE
        intro.paragraph_format.space_after = Pt(6)
        blocks = blocks[1:]

    for block in blocks:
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


def _header_text(package_type: str, opportunity: Dict) -> str:
    if package_type == 'full_proposal':
        return f"Formal Proposal • {opportunity.get('agency', 'N/A') or 'N/A'}"
    if package_type == 'fast_bid':
        return f"Quick Proposal • {opportunity.get('agency', 'N/A') or 'N/A'}"
    if package_type == 'capture_response':
        return f"Capture Response • {opportunity.get('agency', 'N/A') or 'N/A'}"
    if package_type == 'capability_statement':
        return f"Capability Statement • {opportunity.get('agency', 'N/A') or 'N/A'}"
    if package_type == 'intel_only':
        return f"Intel Brief • {opportunity.get('agency', 'N/A') or 'N/A'}"
    return f"Outreach Draft • {opportunity.get('agency', 'N/A') or 'N/A'}"


def _add_header_and_footer(section, opportunity: Dict, package_type: str):
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header_run = header.add_run(_header_text(package_type, opportunity))
    header_run.font.size = Pt(8)
    header_run.font.color.rgb = MUTED_GRAY

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_text = f"{opportunity.get('title', 'Proposal Draft')} • Capability statement draft" if package_type == 'capability_statement' else f"{opportunity.get('title', 'Proposal Draft')} • OpenClaw generated draft"
    footer_run = footer.add_run(footer_text)
    footer_run.font.size = Pt(8)
    footer_run.italic = True
    footer_run.font.color.rgb = MUTED_GRAY


def build_proposal_docx(repo_root: str, opportunity: Dict, docs: Dict[str, str], folder_name: str, package_type: str = 'full_proposal') -> str:
    out_dir = os.path.join(repo_root, OUTPUT_DIR_NAME)
    os.makedirs(out_dir, exist_ok=True)

    opp_id = opportunity.get('notice_id') or opportunity.get('opp_id') or folder_name.split('_')[0]
    filename = f"{opp_id}_{package_type}.docx"
    docx_path = os.path.join(out_dir, filename)
    profile = _profile_for(package_type)

    document = Document()
    _configure_document_styles(document)
    _set_page_layout(document)
    _add_cover(document, opportunity, package_type, profile)
    document.add_page_break()
    _add_metadata_table(document, opportunity, package_type, profile)
    _add_stage_summary(document, profile)

    for heading, body in _build_section_plan(package_type, docs):
        section_body = body or placeholder_for_package(package_type)
        _add_section_body(document, heading, section_body, bool(profile.get('emphasize_intro')))

    _add_header_and_footer(document.sections[0], opportunity, package_type)
    document.core_properties.title = f"{profile['title_prefix']} - {opportunity.get('title', '')}"
    document.core_properties.author = 'OpenClaw'
    document.core_properties.subject = package_type
    document.save(docx_path)
    return docx_path
