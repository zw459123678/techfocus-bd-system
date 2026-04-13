from copy import deepcopy
import json
from pathlib import Path
from typing import Dict

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity


def _doc_text(value) -> str:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith('{') and stripped.endswith('}'):
            try:
                value = json.loads(stripped)
            except json.JSONDecodeError:
                pass
    if isinstance(value, dict):
        parts = []
        for key in ('title', 'subject', 'text', 'content', 'body'):
            if value.get(key):
                parts.append(str(value.get(key)).strip())
        return '\n\n'.join(part for part in parts if part)
    return str(value or '').strip()


def _section_map(payload: Dict) -> Dict[str, Dict]:
    return {str(section.get('key')): section for section in payload.get('sections', []) if isinstance(section, dict)}


def _set_block_text(section: Dict, block_index: int, text: str) -> None:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        blocks[block_index]['text'] = text


def _set_framed_text(section: Dict, block_index: int, detail_text: str) -> None:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        current = blocks[block_index].get('text')
        if isinstance(current, list) and len(current) >= 2:
            current[1] = detail_text


def build_template_payload_from_docs(opportunity: Dict, docs: Dict, package_type: str) -> Dict:
    payload = build_docx_payload_seed_from_opportunity(opportunity)
    payload['document_type'] = package_type
    meta = payload.get('meta', {})
    meta['title'] = 'CAPTURE RESPONSE DRAFT' if package_type == 'capture_response' else 'CAPABILITY STATEMENT'
    meta['subtitle'] = opportunity.get('title') or meta.get('subtitle')
    meta['opportunity_name'] = opportunity.get('title') or meta.get('opportunity_name')

    sections = _section_map(payload)

    executive_summary = sections.get('executive_summary', {})
    _set_block_text(executive_summary, 0, _doc_text(docs.get('capability_summary')) or _doc_text(docs.get('capture_response_package')))
    _set_block_text(executive_summary, 2, _doc_text(docs.get('capability_statement_email')))
    _set_block_text(executive_summary, 3, _doc_text(docs.get('relevant_experience')))
    _set_block_text(executive_summary, 4, _doc_text(docs.get('submission_email')))

    technical = sections.get('technical_capability_matrix', {})
    if technical:
        technical['intro'] = _doc_text(docs.get('technical_response')) or technical.get('intro', '')
        _set_block_text(technical, 1, _doc_text(docs.get('technical_approach')))
        _set_block_text(technical, 3, _doc_text(docs.get('compliance_bullets')))

    past_performance = sections.get('past_performance', {})
    if past_performance:
        past_performance['intro'] = _doc_text(docs.get('relevant_experience')) or past_performance.get('intro', '')
        _set_block_text(past_performance, 1, _doc_text(docs.get('past_performance')))
        _set_block_text(past_performance, 2, _doc_text(docs.get('relevant_experience')))

    key_differentiators = sections.get('key_differentiators', {})
    _set_framed_text(key_differentiators, 0, _doc_text(docs.get('capability_statement_email')))
    _set_framed_text(key_differentiators, 1, _doc_text(docs.get('teaming_outreach')))

    market_capacity = sections.get('market_capacity_confirmation', {})
    _set_block_text(market_capacity, 0, _doc_text(docs.get('capture_response_package')))
    _set_block_text(market_capacity, 2, _doc_text(docs.get('capability_summary')))
    _set_block_text(market_capacity, 4, _doc_text(docs.get('technical_response')))

    closing = sections.get('points_of_contact_and_closing', {})
    _set_block_text(closing, 0, _doc_text(docs.get('submission_email')))

    return payload
