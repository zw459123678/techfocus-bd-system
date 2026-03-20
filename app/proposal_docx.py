import os
import zipfile
from typing import Dict, List, Tuple


OUTPUT_DIR_NAME = os.path.join('outputs', 'proposals')


def _esc(text: str) -> str:
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _clean_inline_markdown(text: str) -> str:
    text = (text or '').replace('**', '').replace('__', '')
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

    paragraphs = [
        f"{title_prefix} - {opportunity.get('title', '')}",
        f"SAM.gov URL: {opportunity.get('url', '')}",
        f"Agency: {opportunity.get('agency', '') or 'N/A'}",
        f"Set-Aside: {opportunity.get('set_aside', '') or 'N/A'}",
        f"NAICS: {opportunity.get('naics_code', '') or 'N/A'}",
        f"Package Type: {package_type}",
        '',
    ]
    for heading, body in _build_section_plan(package_type, docs):
        if not body:
            continue
        paragraphs.append(heading)
        paragraphs.extend(_expand_text_blocks(body))
        paragraphs.append('')

    body_xml = ''.join(
        f'<w:p><w:r><w:t xml:space="preserve">{_esc(p)}</w:t></w:r></w:p>' if p else '<w:p/>'
        for p in paragraphs
    )

    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''
    doc_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>'''
    document = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:w10="urn:schemas-microsoft-com:office:word" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk" xmlns:wne="http://schemas.microsoft.com/office/2006/wordml" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" mc:Ignorable="w14 wp14">
  <w:body>{body_xml}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body>
</w:document>'''
    core = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Proposal Draft</dc:title><dc:creator>OpenClaw</dc:creator></cp:coreProperties>'''
    app = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Application>OpenClaw</Application></Properties>'''

    with zipfile.ZipFile(docx_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', content_types)
        zf.writestr('_rels/.rels', rels)
        zf.writestr('word/document.xml', document)
        zf.writestr('word/_rels/document.xml.rels', doc_rels)
        zf.writestr('docProps/core.xml', core)
        zf.writestr('docProps/app.xml', app)

    return docx_path
