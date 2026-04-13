import json
import re
from typing import Any, Dict, List
from app.integrations.ai_client import generate_field_json

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity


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


def _doc_text(value: Any) -> str:
    value = _coerce_json_text(value)
    if isinstance(value, dict):
        parts = []
        for key in ('title', 'subject', 'text', 'content', 'body'):
            if value.get(key):
                parts.append(_strip_markdown(str(value.get(key)).strip()))
        return '\n\n'.join(part for part in parts if part)
    return _strip_markdown(str(value or '').strip())


def _first_sentence(text: str, fallback: str = '') -> str:
    compact = ' '.join(_doc_text(text).split())
    if not compact:
        return fallback
    parts = re.split(r'(?<=[.!?])\s+', compact, maxsplit=1)
    return parts[0].strip() or fallback


def _first_nonempty_lines(text: str, max_lines: int) -> List[str]:
    lines = [line.strip() for line in _doc_text(text).splitlines() if line.strip()]
    return lines[:max_lines]


def _truncate(text: str, limit: int = 220) -> str:
    compact = ' '.join(_doc_text(text).split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + '…'


def _json_object(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return {}


def _table_rows(payload: Any, key: str) -> List[List[str]]:
    rows = _json_object(payload).get(key, [])
    if not isinstance(rows, list):
        return []
    result: List[List[str]] = []
    for row in rows:
        if isinstance(row, list):
            result.append([_truncate(str(cell), 180) for cell in row])
    return result


def _fallback_structured_section_content(opportunity: Dict, docs: Dict, seed_payload: Dict) -> Dict[str, Any]:
    seed_sections = _section_map(seed_payload)
    return {
        'executive_summary': {
            'paragraph': _first_sentence(docs.get('capability_summary', ''), seed_sections.get('executive_summary', {}).get('blocks', [{}])[0].get('text', '')),
            'bullets': [
                _first_sentence(docs.get('capability_statement_email', ''), 'Capability statement prepared for this opportunity.'),
                _first_sentence(docs.get('relevant_experience', ''), 'Relevant experience identified from current company knowledge.'),
                _first_sentence(docs.get('submission_email', ''), 'Submission communication drafted for follow-up.'),
            ],
        },
        'technical_capability_matrix': {
            'intro': _first_sentence(docs.get('technical_response', ''), seed_sections.get('technical_capability_matrix', {}).get('intro', '')),
            'delivery_summary': _first_sentence(docs.get('technical_approach', ''), 'Application modernization and delivery support.'),
            'security_summary': _first_sentence(docs.get('compliance_bullets', ''), 'Compliance and security support aligned to the opportunity.'),
            'rows': seed_sections.get('technical_capability_matrix', {}).get('table', {}).get('rows', []),
        },
        'key_personnel': {
            'intro': seed_sections.get('key_personnel', {}).get('intro', ''),
            'rows': seed_sections.get('key_personnel', {}).get('table', {}).get('rows', []),
            'closing': seed_sections.get('key_personnel', {}).get('blocks', [{}])[0].get('text', ''),
        },
        'past_performance': {
            'intro': _first_sentence(docs.get('relevant_experience', ''), seed_sections.get('past_performance', {}).get('intro', '')),
            'highlight_heading': seed_sections.get('past_performance', {}).get('blocks', [{}])[0].get('text', 'Performance Highlights'),
            'highlights': [
                _first_sentence(docs.get('past_performance', ''), 'Validated past performance should be inserted before external use.'),
                _first_sentence(docs.get('relevant_experience', ''), 'Relevant experience should be tailored to the final scope.'),
            ],
            'rows': seed_sections.get('past_performance', {}).get('table', {}).get('rows', []),
        },
        'key_differentiators': {
            'items': [
                {
                    'title': 'Capture-Ready Positioning',
                    'detail': _truncate(_first_sentence(docs.get('capability_statement_email', ''), 'Positioning aligns with the opportunity set-aside and timing.')),
                },
                {
                    'title': 'Enterprise Software + AI Blend',
                    'detail': _truncate(_first_sentence(docs.get('teaming_outreach', ''), 'Team combines enterprise delivery, analytics, and AI support.')),
                },
            ],
        },
        'market_capacity_confirmation': {
            'opening': _first_sentence(docs.get('capture_response_package', ''), 'Capture response package prepared from the available opportunity snapshot.'),
            'criterion_1_label': 'Criterion 1',
            'criterion_1_text': _first_sentence(docs.get('capability_summary', ''), 'Capability positioning summarized for the opportunity.'),
            'criterion_2_label': 'Criterion 2',
            'criterion_2_text': _first_sentence(docs.get('technical_response', ''), 'Technical response points summarized for the opportunity.'),
        },
        'points_of_contact_and_closing': {
            'paragraph': _first_sentence(docs.get('submission_email', ''), f"Primary government contact is {seed_payload.get('meta', {}).get('submitted_to', {}).get('name', 'Government Contact')}."),
        },
    }


def _generate_structured_section_content(opportunity: Dict, docs: Dict, seed_payload: Dict) -> Dict[str, Any]:
    context = {
        'opportunity': opportunity,
        'seed_payload': seed_payload,
        'generated_docs': {key: _doc_text(value) for key, value in docs.items()},
    }
    instructions = (
        "Return concise plain-text field values for the existing DOCX template placeholders. "
        "Do not return markdown, bullet markers, headings, or rich formatting. "
        "Keep each field scoped to the placeholder it will fill. "
        "For table rows, return only the rows actually needed; do not pad or repeat rows. "
        "Use short titles and short cell values."
    )
    try:
        payload = generate_field_json(
            'template_fields',
            context,
            instructions=(
                instructions
                + " Return a JSON object with key 'template_fields' whose value has this shape: "
                  "{"
                  "\"executive_summary\":{\"paragraph\":\"\",\"bullets\":[\"\",\"\"]},"
                  "\"technical_capability_matrix\":{\"intro\":\"\",\"delivery_summary\":\"\",\"security_summary\":\"\",\"rows\":[[\"\",\"\",\"\"]]},"
                  "\"key_personnel\":{\"intro\":\"\",\"rows\":[[\"\",\"\",\"\"]],\"closing\":\"\"},"
                  "\"past_performance\":{\"intro\":\"\",\"highlight_heading\":\"\",\"highlights\":[\"\",\"\"],\"rows\":[[\"\",\"\",\"\",\"\"]]},"
                  "\"key_differentiators\":{\"items\":[{\"title\":\"\",\"detail\":\"\"},{\"title\":\"\",\"detail\":\"\"}]},"
                  "\"market_capacity_confirmation\":{\"opening\":\"\",\"criterion_1_label\":\"\",\"criterion_1_text\":\"\",\"criterion_2_label\":\"\",\"criterion_2_text\":\"\"},"
                  "\"points_of_contact_and_closing\":{\"paragraph\":\"\"}"
                  "}."
            ),
        )
        return _json_object(payload)
    except Exception:
        return _fallback_structured_section_content(opportunity, docs, seed_payload)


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
    structured = _generate_structured_section_content(opportunity, docs, payload)

    executive_summary = sections.get('executive_summary', {})
    exec_struct = _json_object(structured.get('executive_summary'))
    _set_block_text(executive_summary, 0, exec_struct.get('paragraph') or _first_sentence(docs.get('capability_summary', '')))
    bullet_values = exec_struct.get('bullets') if isinstance(exec_struct.get('bullets'), list) else []
    _set_block_text(executive_summary, 2, bullet_values[0] if len(bullet_values) > 0 else _first_sentence(docs.get('capability_statement_email', '')))
    _set_block_text(executive_summary, 3, bullet_values[1] if len(bullet_values) > 1 else _first_sentence(docs.get('relevant_experience', '')))
    _set_block_text(executive_summary, 4, bullet_values[2] if len(bullet_values) > 2 else _first_sentence(docs.get('submission_email', '')))

    technical = sections.get('technical_capability_matrix', {})
    if technical:
        tech_struct = _json_object(structured.get('technical_capability_matrix'))
        technical['intro'] = tech_struct.get('intro') or _first_sentence(docs.get('technical_response', ''), technical.get('intro', ''))
        if _table_rows(tech_struct, 'rows'):
            technical['table']['rows'] = _table_rows(tech_struct, 'rows')
        _set_block_text(technical, 1, tech_struct.get('delivery_summary') or _first_sentence(docs.get('technical_approach', '')))
        _set_block_text(technical, 3, tech_struct.get('security_summary') or _first_sentence(docs.get('compliance_bullets', '')))

    key_personnel = sections.get('key_personnel', {})
    if key_personnel:
        personnel_struct = _json_object(structured.get('key_personnel'))
        if _table_rows(personnel_struct, 'rows'):
            key_personnel['table']['rows'] = _table_rows(personnel_struct, 'rows')
        key_personnel['intro'] = personnel_struct.get('intro') or key_personnel.get('intro', '')
        _set_block_text(key_personnel, 0, personnel_struct.get('closing') or key_personnel.get('blocks', [{}])[0].get('text', ''))

    past_performance = sections.get('past_performance', {})
    if past_performance:
        past_struct = _json_object(structured.get('past_performance'))
        past_performance['intro'] = past_struct.get('intro') or _first_sentence(docs.get('relevant_experience', ''), past_performance.get('intro', ''))
        if _table_rows(past_struct, 'rows'):
            past_performance['table']['rows'] = _table_rows(past_struct, 'rows')
        if past_struct.get('highlight_heading'):
            _set_block_text(past_performance, 0, past_struct.get('highlight_heading'))
        highlights = past_struct.get('highlights') if isinstance(past_struct.get('highlights'), list) else []
        _set_block_text(past_performance, 1, highlights[0] if len(highlights) > 0 else _first_sentence(docs.get('past_performance', '')))
        _set_block_text(past_performance, 2, highlights[1] if len(highlights) > 1 else _first_sentence(docs.get('relevant_experience', '')))

    key_differentiators = sections.get('key_differentiators', {})
    diff_struct = _json_object(structured.get('key_differentiators'))
    diff_items = diff_struct.get('items') if isinstance(diff_struct.get('items'), list) else []
    if len(diff_items) > 0 and isinstance(diff_items[0], dict):
        blocks = key_differentiators.get('blocks') or []
        if blocks and isinstance(blocks[0].get('text'), list):
            blocks[0]['text'][0] = _truncate(str(diff_items[0].get('title') or blocks[0]['text'][0]), 80)
        _set_framed_text(key_differentiators, 0, _truncate(str(diff_items[0].get('detail') or _first_sentence(docs.get('capability_statement_email', ''))), 240))
    else:
        _set_framed_text(key_differentiators, 0, _first_sentence(docs.get('capability_statement_email', '')))
    if len(diff_items) > 1 and isinstance(diff_items[1], dict):
        blocks = key_differentiators.get('blocks') or []
        if len(blocks) > 1 and isinstance(blocks[1].get('text'), list):
            blocks[1]['text'][0] = _truncate(str(diff_items[1].get('title') or blocks[1]['text'][0]), 80)
        _set_framed_text(key_differentiators, 1, _truncate(str(diff_items[1].get('detail') or _first_sentence(docs.get('teaming_outreach', ''))), 240))
    else:
        _set_framed_text(key_differentiators, 1, _first_sentence(docs.get('teaming_outreach', '')))

    market_capacity = sections.get('market_capacity_confirmation', {})
    market_struct = _json_object(structured.get('market_capacity_confirmation'))
    _set_block_text(market_capacity, 0, market_struct.get('opening') or _first_sentence(docs.get('capture_response_package', '')))
    _set_block_text(market_capacity, 1, market_struct.get('criterion_1_label') or 'Criterion 1')
    _set_block_text(market_capacity, 2, market_struct.get('criterion_1_text') or _first_sentence(docs.get('capability_summary', '')))
    _set_block_text(market_capacity, 3, market_struct.get('criterion_2_label') or 'Criterion 2')
    _set_block_text(market_capacity, 4, market_struct.get('criterion_2_text') or _first_sentence(docs.get('technical_response', '')))

    closing = sections.get('points_of_contact_and_closing', {})
    closing_struct = _json_object(structured.get('points_of_contact_and_closing'))
    _set_block_text(closing, 0, closing_struct.get('paragraph') or _first_sentence(docs.get('submission_email', '')))

    return payload
