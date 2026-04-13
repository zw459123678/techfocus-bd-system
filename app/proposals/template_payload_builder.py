from typing import Dict, Optional

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity
from app.proposals.proposal_quality import assert_template_payload_quality
from app.proposals.template_ai_sections import build_template_section_fields_from_docs
from app.proposals.template_inputs import build_template_doc_inputs
from app.proposals.template_payload_merger import merge_template_sections
from app.proposals.template_schema import assert_template_payload_contract


PACKAGE_TEMPLATE_META = {
    "full_proposal": {
        "title": "FORMAL PROPOSAL DRAFT",
        "banner_prefix": "Formal Proposal",
    },
    "fast_bid": {
        "title": "FAST BID RESPONSE DRAFT",
        "banner_prefix": "Fast Bid",
    },
    "capture_response": {
        "title": "CAPTURE RESPONSE DRAFT",
        "banner_prefix": "Capture Response",
    },
    "capability_statement": {
        "title": "CAPABILITY STATEMENT",
        "banner_prefix": "Capability Statement",
    },
    "opportunity_light": {
        "title": "OPPORTUNITY BRIEF",
        "banner_prefix": "Opportunity Brief",
    },
    "intel_only": {
        "title": "INTEL BRIEF DRAFT",
        "banner_prefix": "Intel Brief",
    },
}
def build_template_payload(
    opportunity: Dict,
    package_type: str = "capability_statement",
    docs: Optional[Dict] = None,
) -> Dict:
    payload = build_docx_payload_seed_from_opportunity(opportunity)

    payload['document_type'] = package_type
    meta = payload.get('meta', {})
    meta_config = PACKAGE_TEMPLATE_META.get(package_type, PACKAGE_TEMPLATE_META["capability_statement"])
    notice_id = meta.get("notice_id") or opportunity.get("notice_id") or opportunity.get("solicitation_number") or "unknown_notice"
    deadline = opportunity.get("deadline") or opportunity.get("due_date") or meta.get("deadline") or "TBD"
    meta['title'] = meta_config['title']
    meta['subtitle'] = opportunity.get('title') or meta.get('subtitle')
    meta['banner'] = f"{meta_config['banner_prefix']} | {notice_id} | Response Due: {deadline}"
    meta['opportunity_name'] = opportunity.get('title') or meta.get('opportunity_name')

    if docs:
        doc_inputs = build_template_doc_inputs(package_type, docs)
        structured = build_template_section_fields_from_docs(opportunity, doc_inputs, payload)
        payload = merge_template_sections(payload, structured)

    assert_template_payload_contract(payload)
    assert_template_payload_quality(payload)
    return payload


def build_template_payload_from_docs(opportunity: Dict, docs: Dict, package_type: str) -> Dict:
    return build_template_payload(opportunity, package_type=package_type, docs=docs)
