import json
import re
from typing import Any, Dict, List

from app.integrations.ai_client import generate_field_json
from app.proposals.template_inputs import TemplateDocInputs
from app.proposals.template_schema import (
    REQUIRED_TEMPLATE_SECTION_KEYS,
    normalize_template_section,
    template_section_prompt_fragment,
)

INTERNAL_LINE_PATTERNS = [
    r'^subject:\s*',
    r'^hello[, ]',
    r'^hi[, ]',
    r'^experience selection rationale\b',
    r'^capability positioning summary\b',
    r'^technical capability summary\b',
    r'^technical response\b',
    r'^compliance response bullets\b',
    r'^capture context\b',
]

INTERNAL_TEXT_PATTERNS = [
    r'manual review required',
    r'validated past performance should be inserted before external use',
    r'additional validated references can be inserted',
    r'tecnical capability summary prepared for the opportunity',
    r'delivery approach aligned to the stated requirement',
    r'submission communication drafted for follow-up',
]


def _coerce_json_text(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith('{') and stripped.endswith('}'):
            try:
                return json.loads(stripped)
            except json.JSONDecodeError:
                return value
    return value


def _strip_markdown(text: str) -> str:
    cleaned = (text or '').replace('\r', '\n')
    cleaned = re.sub(r'`([^`]*)`', r'\1', cleaned)
    cleaned = re.sub(r'\*\*([^*]+)\*\*', r'\1', cleaned)
    cleaned = re.sub(r'\*([^*]+)\*', r'\1', cleaned)
    cleaned = re.sub(r'^#{1,6}\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'^\s*[-*]\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'^\s*\d+\.\s*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    return cleaned.strip()


def _strip_internal_lines(text: str) -> str:
    lines: List[str] = []
    for raw_line in (text or '').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lowered = line.lower()
        if any(re.search(pattern, lowered) for pattern in INTERNAL_LINE_PATTERNS):
            continue
        if any(re.search(pattern, lowered) for pattern in INTERNAL_TEXT_PATTERNS):
            continue
        lines.append(line)
    return '\n'.join(lines).strip()


def _doc_text(value: Any) -> str:
    value = _coerce_json_text(value)
    if isinstance(value, dict):
        parts = []
        for key in ('title', 'subject', 'text', 'content', 'body'):
            if value.get(key):
                parts.append(_strip_internal_lines(_strip_markdown(str(value.get(key)).strip())))
        return '\n\n'.join(part for part in parts if part)
    return _strip_internal_lines(_strip_markdown(str(value or '').strip()))


def _first_sentence(text: str, fallback: str = '') -> str:
    compact = ' '.join(_doc_text(text).split())
    if not compact:
        return fallback
    parts = re.split(r'(?<=[.!?])\s+', compact, maxsplit=1)
    first = parts[0].strip()
    if any(re.search(pattern, first.lower()) for pattern in INTERNAL_TEXT_PATTERNS):
        return fallback
    return first or fallback


def _truncate(text: str, limit: int = 220) -> str:
    compact = ' '.join(_doc_text(text).split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + '…'


def _json_object(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return {}


def _section_map(payload: Dict) -> Dict[str, Dict]:
    return {str(section.get('key')): section for section in payload.get('sections', []) if isinstance(section, dict)}


def _block_text(section: Dict, block_index: int, default: str = '') -> str:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        return str(blocks[block_index].get('text', default))
    return default


def _pairs_from_blocks(section: Dict) -> List[Dict[str, str]]:
    blocks = section.get('blocks') or []
    pairs: List[Dict[str, str]] = []
    idx = 0
    while idx < len(blocks):
        heading = ''
        body = ''
        block = blocks[idx] if idx < len(blocks) and isinstance(blocks[idx], dict) else {}
        if block.get('type') == 'subheading':
            heading = str(block.get('text') or '')
            idx += 1
        if idx < len(blocks):
            block = blocks[idx] if isinstance(blocks[idx], dict) else {}
            if block.get('type') == 'paragraph':
                body = str(block.get('text') or '')
                idx += 1
        if heading or body:
            pairs.append({'heading': heading, 'body': body})
        else:
            idx += 1
    return pairs


def _framed_items_from_blocks(section: Dict) -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    for block in section.get('blocks') or []:
        if not isinstance(block, dict) or block.get('type') != 'framed_item':
            continue
        text = block.get('text')
        if isinstance(text, list):
            title = str(text[0] or '') if len(text) > 0 else ''
            detail = str(text[1] or '') if len(text) > 1 else ''
            items.append({'title': title, 'detail': detail})
    return items


def _block_items_from_blocks(section: Dict) -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    for block in section.get('blocks') or []:
        if not isinstance(block, dict):
            continue
        block_type = str(block.get('type') or '')
        if block_type not in {'subheading', 'paragraph', 'bullet'}:
            continue
        text = str(block.get('text') or '')
        if text:
            items.append({'type': block_type, 'text': text})
    return items


def _fallback_template_section(section_key: str, opportunity: Dict, docs: TemplateDocInputs, seed_payload: Dict) -> Dict[str, Any]:
    seed_sections = _section_map(seed_payload)
    executive_summary = seed_sections.get('executive_summary', {})
    technical_capability = seed_sections.get('technical_capability_matrix', {})
    key_personnel = seed_sections.get('key_personnel', {})
    past_performance = seed_sections.get('past_performance', {})
    teaming_strategy = seed_sections.get('teaming_strategy', {})
    key_differentiators = seed_sections.get('key_differentiators', {})

    fallback_sections = {
        'executive_summary': {
            'paragraphs': [
                _block_text(executive_summary, 0, ''),
                _block_text(executive_summary, 1, ''),
                _block_text(executive_summary, 2, ''),
            ],
            'core_advantages_label': _block_text(executive_summary, 3, 'Core Qualifications'),
            'bullets': [
                _block_text(executive_summary, 4, ''),
                _block_text(executive_summary, 5, ''),
                _block_text(executive_summary, 6, ''),
                _block_text(executive_summary, 7, ''),
                _block_text(executive_summary, 8, ''),
                _block_text(executive_summary, 9, ''),
            ],
        },
        'technical_capability_matrix': {
            'intro': technical_capability.get('intro', ''),
            'rows': ((technical_capability.get('table') or {}).get('rows') or []),
            'section_pairs': _pairs_from_blocks(technical_capability) or [
                {'heading': '1.1 Application Delivery and Modernization', 'body': 'Application modernization and delivery support.'},
            ],
        },
        'key_personnel': {
            'intro': key_personnel.get('intro', ''),
            'rows': ((key_personnel.get('table') or {}).get('rows') or []),
            'section_pairs': _pairs_from_blocks(key_personnel) or [
                {'heading': '2.1 Program Leadership', 'body': 'Leadership designations will be aligned to final scope and staffing requirements.'},
            ],
        },
        'past_performance': {
            'intro': past_performance.get('intro', ''),
            'rows': ((past_performance.get('table') or {}).get('rows') or []),
            'highlight_pairs': [
                {'title': pair.get('heading', ''), 'detail': pair.get('body', '')}
                for pair in _pairs_from_blocks({'blocks': (past_performance.get('blocks') or [])[1:]})
            ] or [
                {'title': '3.1 Selected Performance Highlights', 'detail': 'Performance highlights demonstrate relevant federal delivery experience.'},
            ],
        },
        'teaming_strategy': {
            'intro': teaming_strategy.get('intro', ''),
            'rows': ((teaming_strategy.get('table') or {}).get('rows') or []),
            'block_items': _block_items_from_blocks(teaming_strategy) or [
                {'type': 'subheading', 'text': '4.1 Prime Contractor Accountability'},
                {'type': 'paragraph', 'text': 'Prime contractor accountability and support roles will be aligned to final scope.'},
            ],
        },
        'key_differentiators': {
            'intro': _block_text(key_differentiators, 0, ''),
            'items': _framed_items_from_blocks(key_differentiators) or [
                {'title': 'Strategic Fit', 'detail': 'Positioning aligns with the opportunity set-aside, timing, and technical fit.'},
            ],
        },
        'market_capacity_confirmation': {
            'opening': _block_text(market_capacity := seed_sections.get('market_capacity_confirmation', {}), 0, 'TechFocus can support this opportunity with the technical, staffing, and delivery capacity required for a credible response.'),
            'criteria': [
                {'label': pair.get('heading', ''), 'text': pair.get('body', '')}
                for pair in _pairs_from_blocks({'blocks': (market_capacity.get('blocks') or [])[1:9]})
            ] or [
                {'label': '6.1 Mission and Technical Alignment', 'text': 'Capability positioning summarized for the opportunity.'},
            ],
            'readiness_label': _block_text(market_capacity, 9, f"6.{len(_pairs_from_blocks({'blocks': (market_capacity.get('blocks') or [])[1:9]})) + 1} Technical Infrastructure and Delivery Readiness"),
            'readiness_bullets': [
                str(block.get('text') or '')
                for block in (market_capacity.get('blocks') or [])[10:]
                if isinstance(block, dict) and block.get('type') == 'bullet'
            ] or ['Cloud and hybrid modernization support'],
        },
        'points_of_contact_and_closing': {
            'paragraphs': [
                f"TechFocus respectfully submits this capability statement for {seed_payload.get('meta', {}).get('notice_id', 'the referenced opportunity')}.",
                'TechFocus stands ready to discuss technical approach, staffing alignment, and delivery readiness in greater detail.',
            ],
        },
    }
    return normalize_template_section(section_key, fallback_sections[section_key])


def _section_context(section_key: str, opportunity: Dict, docs: TemplateDocInputs, seed_payload: Dict) -> Dict[str, Any]:
    relevant_docs = {
        'executive_summary': ['capability_summary', 'capability_statement_email', 'submission_email', 'relevant_experience'],
        'technical_capability_matrix': ['technical_response', 'technical_approach', 'compliance_bullets'],
        'key_personnel': ['staffing_plan', 'management_approach', 'relevant_experience'],
        'past_performance': ['past_performance', 'relevant_experience', 'capability_summary'],
        'teaming_strategy': ['teaming_outreach', 'management_approach', 'submission_email'],
        'key_differentiators': ['capability_summary', 'capability_statement_email', 'teaming_outreach'],
        'market_capacity_confirmation': ['capture_response_package', 'capability_summary', 'technical_response'],
        'points_of_contact_and_closing': ['submission_email', 'capability_statement_email'],
    }
    doc_payload = docs.as_dict()
    return {
        'opportunity': opportunity,
        'seed_meta': seed_payload.get('meta', {}),
        'seed_section': _section_map(seed_payload).get(section_key, {}),
        'selected_company_context': seed_payload.get('meta', {}).get('selected_company_context', {}),
        'relevant_docs': {
            key: _doc_text(doc_payload.get(key))
            for key in relevant_docs.get(section_key, [])
            if doc_payload.get(key)
        },
    }


def _generate_section(section_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
    payload = generate_field_json(
        section_key,
        context,
        instructions=(
            "Return plain-text field values for the DOCX template section. "
            "Do not return markdown, bullet markers, headings, or rich formatting. "
            "Keep each field scoped to the placeholder it will fill. "
            "For table rows, return only the rows actually needed; do not pad or repeat rows. "
            "Use concise but information-dense titles, paragraphs, and cell values. "
            f"Return a JSON object whose '{section_key}' value has this shape: "
            + template_section_prompt_fragment(section_key)
            + "."
        ),
    )
    return normalize_template_section(section_key, _json_object(payload).get(section_key, payload))


def build_template_section_fields_from_docs(opportunity: Dict, docs: TemplateDocInputs, seed_payload: Dict) -> Dict[str, Any]:
    return {
        section_key: _fallback_template_section(section_key, opportunity, docs, seed_payload)
        for section_key in REQUIRED_TEMPLATE_SECTION_KEYS
    }


def generate_template_section_fields(opportunity: Dict, docs: TemplateDocInputs, seed_payload: Dict) -> Dict[str, Any]:
    structured: Dict[str, Any] = {}
    for section_key in REQUIRED_TEMPLATE_SECTION_KEYS:
        try:
            structured[section_key] = _generate_section(
                section_key,
                _section_context(section_key, opportunity, docs, seed_payload),
            )
        except Exception:
            structured[section_key] = _fallback_template_section(section_key, opportunity, docs, seed_payload)
    return structured
