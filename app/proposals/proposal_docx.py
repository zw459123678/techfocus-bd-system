import os
from typing import Dict, List

from app.common.paths import DOCX_TEMPLATES_DIR
from app.proposals.docx_layout import expand_text_blocks
from app.proposals.external_template_renderer import render_payload_using_template
from app.proposals.notice_id import canonical_notice_id_for_path
from app.proposals.template_payload_builder import build_template_payload


OUTPUT_DIR_NAME = os.path.join('outputs', 'proposals')
DEFAULT_TEMPLATE_DOCX = DOCX_TEMPLATES_DIR / 'capability_statement_template.docx'
PACKAGE_FILENAME_LABELS = {
    'full_proposal': 'Proposal',
    'fast_bid': 'Proposal',
    'capture_response': 'Capability_Response',
    'capability_statement': 'Capability_Statement',
    'opportunity_light': 'Opportunity_Summary',
    'archive_only': 'Archive_Summary',
}


def _expand_text_blocks(text: str) -> List[str]:
    return expand_text_blocks(text)


def proposal_docx_filename(opportunity: Dict, folder_name: str, package_type: str) -> str:
    opp_id = canonical_notice_id_for_path(opportunity, folder_name)
    label = PACKAGE_FILENAME_LABELS.get(
        package_type,
        package_type.replace('_', ' ').title().replace(' ', '_'),
    )
    return f"{opp_id}_{label}.docx"


def build_proposal_docx(repo_root: str, opportunity: Dict, docs: Dict[str, str], folder_name: str, package_type: str = 'full_proposal') -> str:
    out_dir = os.path.join(repo_root, OUTPUT_DIR_NAME)
    os.makedirs(out_dir, exist_ok=True)

    filename = proposal_docx_filename(opportunity, folder_name, package_type)
    docx_path = os.path.join(out_dir, filename)

    payload = build_template_payload(opportunity, package_type=package_type, docs=docs)
    return render_payload_using_template(payload, docx_path, str(DEFAULT_TEMPLATE_DOCX))
