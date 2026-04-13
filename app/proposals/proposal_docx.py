import os
from pathlib import Path
from typing import Dict, List, Tuple

from app.proposals.docx_layout import (
    add_cover,
    add_header_and_footer,
    add_metadata_table,
    add_section_body,
    add_stage_summary,
    configure_document_styles,
    expand_text_blocks,
    profile_for,
    set_page_layout,
)
from app.proposals.external_template_renderer import render_payload_using_template
from app.proposals.package_sections import get_section_manifest, placeholder_for_package, resolve_section_body
from app.proposals.template_payload_builder import build_template_payload_from_docs

from docx import Document


OUTPUT_DIR_NAME = os.path.join('outputs', 'proposals')
DEFAULT_TEMPLATE_DOCX = Path(__file__).resolve().parents[2] / 'knowledge_base' / 'templates' / 'docx' / 'capability_statement_template.docx'


def _canonical_notice_id(opportunity: Dict, folder_name: str) -> str:
    return (
        opportunity.get('notice_id')
        or opportunity.get('solicitation_number')
        or opportunity.get('opp_id')
        or folder_name.split('_')[0]
    )

def _build_section_plan(package_type: str, docs: Dict[str, str]) -> List[Tuple[str, str]]:
    return [
        (str(section['heading']), resolve_section_body(docs, section))
        for section in get_section_manifest(package_type)
    ]


def _expand_text_blocks(text: str) -> List[str]:
    return expand_text_blocks(text)


def build_proposal_docx(repo_root: str, opportunity: Dict, docs: Dict[str, str], folder_name: str, package_type: str = 'full_proposal') -> str:
    out_dir = os.path.join(repo_root, OUTPUT_DIR_NAME)
    os.makedirs(out_dir, exist_ok=True)

    opp_id = _canonical_notice_id(opportunity, folder_name)
    filename = f"{opp_id}_{package_type}.docx"
    docx_path = os.path.join(out_dir, filename)

    if package_type in {'capture_response', 'capability_statement'}:
        payload = build_template_payload_from_docs(opportunity, docs, package_type)
        return render_payload_using_template(payload, docx_path, str(DEFAULT_TEMPLATE_DOCX))

    profile = profile_for(package_type)

    document = Document()
    configure_document_styles(document)
    set_page_layout(document)
    add_cover(document, opportunity, package_type, profile)
    document.add_page_break()
    add_metadata_table(document, opportunity, package_type, profile)
    add_stage_summary(document, profile)

    for heading, body in _build_section_plan(package_type, docs):
        section_body = body or placeholder_for_package(package_type)
        add_section_body(document, heading, section_body, bool(profile.get('emphasize_intro')))

    add_header_and_footer(document.sections[0], opportunity, package_type)
    document.core_properties.title = f"{profile['title_prefix']} - {opportunity.get('title', '')}"
    document.core_properties.author = 'OpenClaw'
    document.core_properties.subject = package_type
    document.save(docx_path)
    return docx_path
