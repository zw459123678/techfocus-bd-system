import os
from pathlib import Path
from typing import Dict, List

from app.proposals.docx_layout import expand_text_blocks
from app.proposals.external_template_renderer import render_payload_using_template
from app.proposals.notice_id import canonical_notice_id_for_path
from app.proposals.template_payload_builder import build_template_payload_from_docs


OUTPUT_DIR_NAME = os.path.join('outputs', 'proposals')
DEFAULT_TEMPLATE_DOCX = Path(__file__).resolve().parents[2] / 'knowledge_base' / 'templates' / 'docx' / 'capability_statement_template.docx'


def _expand_text_blocks(text: str) -> List[str]:
    return expand_text_blocks(text)


def build_proposal_docx(repo_root: str, opportunity: Dict, docs: Dict[str, str], folder_name: str, package_type: str = 'full_proposal') -> str:
    out_dir = os.path.join(repo_root, OUTPUT_DIR_NAME)
    os.makedirs(out_dir, exist_ok=True)

    opp_id = canonical_notice_id_for_path(opportunity, folder_name)
    filename = f"{opp_id}_{package_type}.docx"
    docx_path = os.path.join(out_dir, filename)

    payload = build_template_payload_from_docs(opportunity, docs, package_type)
    return render_payload_using_template(payload, docx_path, str(DEFAULT_TEMPLATE_DOCX))
