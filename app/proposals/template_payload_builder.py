import json
import re
from typing import Any, Dict, List
from app.integrations.ai_client import generate_field_json

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity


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
    executive_summary = seed_sections.get('executive_summary', {})
    technical_capability = seed_sections.get('technical_capability_matrix', {})
    key_personnel = seed_sections.get('key_personnel', {})
    past_performance = seed_sections.get('past_performance', {})
    teaming_strategy = seed_sections.get('teaming_strategy', {})
    key_differentiators = seed_sections.get('key_differentiators', {})
    return {
        'executive_summary': {
            'paragraphs': [
                _first_sentence(docs.get('capability_summary', ''), _block_text(executive_summary, 0, '')),
                _block_text(executive_summary, 1, ''),
                _block_text(executive_summary, 2, ''),
            ],
            'core_advantages_label': _block_text(executive_summary, 3, 'Core Advantages'),
            'bullets': [
                _first_sentence(docs.get('capability_statement_email', ''), 'Capability statement prepared for this opportunity.'),
                _first_sentence(docs.get('relevant_experience', ''), 'Relevant experience identified from current company knowledge.'),
                _first_sentence(docs.get('submission_email', ''), 'Submission communication drafted for follow-up.'),
                _first_sentence(docs.get('technical_response', ''), 'Technical capability summary prepared for the opportunity.'),
                _first_sentence(docs.get('technical_approach', ''), 'Delivery approach aligned to the stated requirement.'),
                _first_sentence(docs.get('capture_response_package', ''), 'Capture package prepared from the available snapshot.'),
            ],
        },
        'technical_capability_matrix': {
            'intro': _first_sentence(docs.get('technical_response', ''), technical_capability.get('intro', '')),
            'rows': technical_capability.get('table', {}).get('rows', []),
            'section_pairs': [
                {'heading': '1.1 Enterprise Application Delivery', 'body': _first_sentence(docs.get('technical_approach', ''), 'Application modernization and delivery support.')},
                {'heading': '1.2 Security, Compliance, and Data Handling', 'body': _first_sentence(docs.get('compliance_bullets', ''), 'Compliance and security support aligned to the opportunity.')},
                {'heading': '1.3 Delivery Governance and Program Controls', 'body': 'Structured project management and delivery controls support dependable execution.'},
                {'heading': '1.4 Analytics, AI, and Automation', 'body': _first_sentence(docs.get('technical_response', ''), 'Analytics and AI support align to mission system improvement goals.')},
            ],
        },
        'key_personnel': {
            'intro': key_personnel.get('intro', ''),
            'rows': key_personnel.get('table', {}).get('rows', []),
            'designation_heading': _block_text(key_personnel, 0, '2.1 Leadership Designations'),
            'designation_paragraphs': [
                _block_text(key_personnel, 1, ''),
                _block_text(key_personnel, 2, ''),
                _block_text(key_personnel, 3, ''),
            ],
        },
        'past_performance': {
            'intro': _first_sentence(docs.get('relevant_experience', ''), past_performance.get('intro', '')),
            'rows': past_performance.get('table', {}).get('rows', []),
            'highlight_pairs': [
                {'title': _block_text(past_performance, 1, 'Performance Highlight 1'), 'detail': _first_sentence(docs.get('past_performance', ''), 'Validated past performance should be inserted before external use.')},
                {'title': _block_text(past_performance, 3, 'Performance Highlight 2'), 'detail': _first_sentence(docs.get('relevant_experience', ''), 'Relevant experience should be tailored to the final scope.')},
                {'title': _block_text(past_performance, 5, 'Performance Highlight 3'), 'detail': 'Additional validated references can be inserted as the opportunity matures.'},
            ],
        },
        'teaming_strategy': {
            'intro': teaming_strategy.get('intro', ''),
            'rows': teaming_strategy.get('table', {}).get('rows', []),
            'accountability_heading': _block_text(teaming_strategy, 0, '4.1 Prime/Sub Accountability'),
            'accountability_paragraphs': [
                _block_text(teaming_strategy, 1, ''),
                _block_text(teaming_strategy, 2, ''),
            ],
            'transition_heading': _block_text(teaming_strategy, 3, '4.2 Early Transition Readiness'),
            'transition_paragraph': _block_text(teaming_strategy, 4, ''),
            'transition_bullets': [
                _block_text(teaming_strategy, 5, ''),
                _block_text(teaming_strategy, 6, ''),
                _block_text(teaming_strategy, 7, ''),
            ],
        },
        'key_differentiators': {
            'intro': _block_text(key_differentiators, 0, ''),
            'items': [
                {
                    'title': 'Capture-Ready Positioning',
                    'detail': _truncate(_first_sentence(docs.get('capability_statement_email', ''), 'Positioning aligns with the opportunity set-aside and timing.')),
                },
                {
                    'title': 'Enterprise Software + AI Blend',
                    'detail': _truncate(_first_sentence(docs.get('teaming_outreach', ''), 'Team combines enterprise delivery, analytics, and AI support.')),
                },
                {'title': 'Vehicle and Certification Fit', 'detail': 'Contract vehicles and certifications support federal procurement readiness.'},
                {'title': 'Cybersecurity Depth', 'detail': 'Security and compliance strengths support ATO and RMF-heavy environments.'},
                {'title': 'Delivery Discipline', 'detail': 'Project controls, quality checkpoints, and evidence-backed delivery support dependable execution.'},
            ],
        },
        'market_capacity_confirmation': {
            'opening': _first_sentence(docs.get('capture_response_package', ''), 'Capture response package prepared from the available opportunity snapshot.'),
            'criteria': [
                {'label': 'Criterion 1', 'text': _first_sentence(docs.get('capability_summary', ''), 'Capability positioning summarized for the opportunity.')},
                {'label': 'Criterion 2', 'text': _first_sentence(docs.get('technical_response', ''), 'Technical response points summarized for the opportunity.')},
                {'label': 'Criterion 3', 'text': 'Project management, staffing, and delivery controls can support a performance-based requirement.'},
                {'label': 'Criterion 4', 'text': 'Technical infrastructure, analytics, and compliance support are available within the combined capability base.'},
            ],
            'readiness_label': '6.1 Technical Infrastructure Readiness',
            'readiness_bullets': [
                'Cloud and hybrid modernization support',
                'Data and analytics engineering capability',
                'Compliance artifact and RMF workflow support',
                'Stakeholder-facing content and communication support',
            ],
        },
        'points_of_contact_and_closing': {
            'paragraphs': [
                _first_sentence(docs.get('submission_email', ''), f"Primary government contact is {seed_payload.get('meta', {}).get('submitted_to', {}).get('name', 'Government Contact')}."),
                'TechFocus welcomes the opportunity to discuss capability fit, staffing, teaming, and delivery approach in greater detail.',
            ],
        },
    }


def _normalized_template_docs(package_type: str, docs: Dict[str, Any]) -> Dict[str, Any]:
    normalized = dict(docs or {})
    if package_type == "full_proposal":
        normalized.setdefault("capability_summary", docs.get("executive_summary") or docs.get("technical_approach") or "")
        normalized.setdefault("technical_response", docs.get("technical_approach") or "")
        normalized.setdefault("capture_response_package", docs.get("technical_approach") or docs.get("management_approach") or "")
        normalized.setdefault("relevant_experience", docs.get("past_performance") or "")
        normalized.setdefault("teaming_outreach", docs.get("management_approach") or "")
        normalized.setdefault("capability_statement_email", docs.get("submission_email") or "")
        normalized.setdefault("sources_sought_draft", docs.get("executive_summary") or docs.get("technical_approach") or "")
    elif package_type == "fast_bid":
        normalized.setdefault("capture_response_package", docs.get("technical_response") or docs.get("capability_summary") or "")
        normalized.setdefault("sources_sought_draft", docs.get("technical_response") or "")
        normalized.setdefault("teaming_outreach", docs.get("submission_email") or docs.get("capability_summary") or "")
        normalized.setdefault("capability_statement_email", docs.get("submission_email") or "")
    elif package_type == "capability_statement":
        normalized.setdefault("capture_response_package", docs.get("capability_statement") or docs.get("capability_summary") or "")
        normalized.setdefault("technical_response", docs.get("capability_statement") or docs.get("capability_summary") or "")
        normalized.setdefault("teaming_outreach", docs.get("submission_email") or "")
        normalized.setdefault("capability_statement_email", docs.get("submission_email") or "")
    elif package_type == "opportunity_light":
        normalized.setdefault("submission_email", docs.get("capability_statement_email") or docs.get("interest_notice") or "")
        normalized.setdefault("capture_response_package", docs.get("capability_summary") or docs.get("interest_notice") or "")
        normalized.setdefault("technical_response", docs.get("capability_summary") or docs.get("interest_notice") or "")
        normalized.setdefault("relevant_experience", docs.get("capability_summary") or "")
        normalized.setdefault("sources_sought_draft", docs.get("interest_notice") or "")
    elif package_type == "intel_only":
        normalized.setdefault("submission_email", docs.get("interest_notice") or docs.get("internal_capture_summary") or "")
        normalized.setdefault("capture_response_package", docs.get("internal_capture_summary") or "")
        normalized.setdefault("capability_summary", docs.get("internal_capture_summary") or "")
        normalized.setdefault("technical_response", docs.get("internal_capture_summary") or "")
        normalized.setdefault("relevant_experience", docs.get("interest_notice") or "")
        normalized.setdefault("teaming_outreach", docs.get("interest_notice") or "")
        normalized.setdefault("sources_sought_draft", docs.get("interest_notice") or "")
    return normalized


def _generate_structured_section_content(opportunity: Dict, docs: Dict, seed_payload: Dict) -> Dict[str, Any]:
    context = {
        'opportunity': opportunity,
        'seed_payload': seed_payload,
        'generated_docs': {key: _doc_text(value) for key, value in docs.items()},
        'selected_company_context': seed_payload.get('meta', {}).get('selected_company_context', {}),
    }
    instructions = (
        "Return plain-text field values for the existing DOCX template placeholders. "
        "Do not return markdown, bullet markers, headings, or rich formatting. "
        "Keep each field scoped to the placeholder it will fill. "
        "For table rows, return only the rows actually needed; do not pad or repeat rows. "
        "Use concise but information-dense titles, paragraphs, and cell values."
    )
    try:
        payload = generate_field_json(
            'template_fields',
            context,
            instructions=(
                instructions
                + " Return a JSON object with key 'template_fields' whose value has this shape: "
                  "{"
                  "\"executive_summary\":{\"paragraphs\":[\"\",\"\",\"\"],\"core_advantages_label\":\"\",\"bullets\":[\"\",\"\",\"\",\"\",\"\",\"\"]},"
                  "\"technical_capability_matrix\":{\"intro\":\"\",\"rows\":[[\"\",\"\",\"\"]],\"section_pairs\":[{\"heading\":\"\",\"body\":\"\"},{\"heading\":\"\",\"body\":\"\"},{\"heading\":\"\",\"body\":\"\"},{\"heading\":\"\",\"body\":\"\"}]},"
                  "\"key_personnel\":{\"intro\":\"\",\"rows\":[[\"\",\"\",\"\"]],\"designation_heading\":\"\",\"designation_paragraphs\":[\"\",\"\",\"\"]},"
                  "\"past_performance\":{\"intro\":\"\",\"rows\":[[\"\",\"\",\"\",\"\"]],\"highlight_pairs\":[{\"title\":\"\",\"detail\":\"\"},{\"title\":\"\",\"detail\":\"\"},{\"title\":\"\",\"detail\":\"\"}]},"
                  "\"teaming_strategy\":{\"intro\":\"\",\"rows\":[[\"\",\"\",\"\"]],\"accountability_heading\":\"\",\"accountability_paragraphs\":[\"\",\"\"],\"transition_heading\":\"\",\"transition_paragraph\":\"\",\"transition_bullets\":[\"\",\"\",\"\"]},"
                  "\"key_differentiators\":{\"intro\":\"\",\"items\":[{\"title\":\"\",\"detail\":\"\"},{\"title\":\"\",\"detail\":\"\"},{\"title\":\"\",\"detail\":\"\"},{\"title\":\"\",\"detail\":\"\"},{\"title\":\"\",\"detail\":\"\"}]},"
                  "\"market_capacity_confirmation\":{\"opening\":\"\",\"criteria\":[{\"label\":\"\",\"text\":\"\"},{\"label\":\"\",\"text\":\"\"},{\"label\":\"\",\"text\":\"\"},{\"label\":\"\",\"text\":\"\"}],\"readiness_label\":\"\",\"readiness_bullets\":[\"\",\"\",\"\",\"\"]},"
                  "\"points_of_contact_and_closing\":{\"paragraphs\":[\"\",\"\"]}"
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


def _block_text(section: Dict, block_index: int, default: str = '') -> str:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        return str(blocks[block_index].get('text', default))
    return default


def _set_framed_text(section: Dict, block_index: int, detail_text: str) -> None:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        current = blocks[block_index].get('text')
        if isinstance(current, list) and len(current) >= 2:
            current[1] = detail_text


def build_template_payload_from_docs(opportunity: Dict, docs: Dict, package_type: str) -> Dict:
    payload = build_docx_payload_seed_from_opportunity(opportunity)
    docs = _normalized_template_docs(package_type, docs)
    payload['document_type'] = package_type
    meta = payload.get('meta', {})
    meta_config = PACKAGE_TEMPLATE_META.get(package_type, PACKAGE_TEMPLATE_META["capability_statement"])
    notice_id = meta.get("notice_id") or opportunity.get("notice_id") or opportunity.get("solicitation_number") or "unknown_notice"
    deadline = opportunity.get("deadline") or opportunity.get("due_date") or meta.get("deadline") or "TBD"
    meta['title'] = meta_config['title']
    meta['subtitle'] = opportunity.get('title') or meta.get('subtitle')
    meta['banner'] = f"{meta_config['banner_prefix']} | {notice_id} | Response Due: {deadline}"
    meta['opportunity_name'] = opportunity.get('title') or meta.get('opportunity_name')

    sections = _section_map(payload)
    structured = _generate_structured_section_content(opportunity, docs, payload)

    executive_summary = sections.get('executive_summary', {})
    exec_struct = _json_object(structured.get('executive_summary'))
    paragraphs = exec_struct.get('paragraphs') if isinstance(exec_struct.get('paragraphs'), list) else []
    _set_block_text(executive_summary, 0, paragraphs[0] if len(paragraphs) > 0 else _first_sentence(docs.get('capability_summary', '')))
    _set_block_text(executive_summary, 1, paragraphs[1] if len(paragraphs) > 1 else _block_text(executive_summary, 1, ''))
    _set_block_text(executive_summary, 2, paragraphs[2] if len(paragraphs) > 2 else _block_text(executive_summary, 2, ''))
    _set_block_text(executive_summary, 3, exec_struct.get('core_advantages_label') or _block_text(executive_summary, 3, 'Core Advantages'))
    bullet_values = exec_struct.get('bullets') if isinstance(exec_struct.get('bullets'), list) else []
    for idx in range(6):
        fallback = _block_text(executive_summary, 4 + idx, '')
        _set_block_text(executive_summary, 4 + idx, bullet_values[idx] if len(bullet_values) > idx else fallback)

    technical = sections.get('technical_capability_matrix', {})
    if technical:
        tech_struct = _json_object(structured.get('technical_capability_matrix'))
        technical['intro'] = tech_struct.get('intro') or _first_sentence(docs.get('technical_response', ''), technical.get('intro', ''))
        if _table_rows(tech_struct, 'rows'):
            technical['table']['rows'] = _table_rows(tech_struct, 'rows')
        section_pairs = tech_struct.get('section_pairs') if isinstance(tech_struct.get('section_pairs'), list) else []
        for idx in range(4):
            pair = section_pairs[idx] if len(section_pairs) > idx and isinstance(section_pairs[idx], dict) else {}
            _set_block_text(technical, idx * 2, pair.get('heading') or _block_text(technical, idx * 2, ''))
            _set_block_text(technical, idx * 2 + 1, pair.get('body') or _block_text(technical, idx * 2 + 1, ''))

    key_personnel = sections.get('key_personnel', {})
    if key_personnel:
        personnel_struct = _json_object(structured.get('key_personnel'))
        if _table_rows(personnel_struct, 'rows'):
            key_personnel['table']['rows'] = _table_rows(personnel_struct, 'rows')
        key_personnel['intro'] = personnel_struct.get('intro') or key_personnel.get('intro', '')
        _set_block_text(key_personnel, 0, personnel_struct.get('designation_heading') or _block_text(key_personnel, 0, ''))
        designation_paragraphs = personnel_struct.get('designation_paragraphs') if isinstance(personnel_struct.get('designation_paragraphs'), list) else []
        for idx in range(3):
            fallback = _block_text(key_personnel, idx + 1, '')
            _set_block_text(key_personnel, idx + 1, designation_paragraphs[idx] if len(designation_paragraphs) > idx else fallback)

    past_performance = sections.get('past_performance', {})
    if past_performance:
        past_struct = _json_object(structured.get('past_performance'))
        past_performance['intro'] = past_struct.get('intro') or _first_sentence(docs.get('relevant_experience', ''), past_performance.get('intro', ''))
        if _table_rows(past_struct, 'rows'):
            past_performance['table']['rows'] = _table_rows(past_struct, 'rows')
        highlight_pairs = past_struct.get('highlight_pairs') if isinstance(past_struct.get('highlight_pairs'), list) else []
        _set_block_text(past_performance, 0, _block_text(past_performance, 0, 'Performance Highlights'))
        for idx in range(3):
            pair = highlight_pairs[idx] if len(highlight_pairs) > idx and isinstance(highlight_pairs[idx], dict) else {}
            _set_block_text(past_performance, idx * 2 + 1, pair.get('title') or _block_text(past_performance, idx * 2 + 1, ''))
            _set_block_text(past_performance, idx * 2 + 2, pair.get('detail') or _block_text(past_performance, idx * 2 + 2, ''))

    teaming_strategy = sections.get('teaming_strategy', {})
    if teaming_strategy:
        teaming_struct = _json_object(structured.get('teaming_strategy'))
        teaming_strategy['intro'] = teaming_struct.get('intro') or teaming_strategy.get('intro', '')
        if _table_rows(teaming_struct, 'rows'):
            teaming_strategy['table']['rows'] = _table_rows(teaming_struct, 'rows')
        _set_block_text(teaming_strategy, 0, teaming_struct.get('accountability_heading') or _block_text(teaming_strategy, 0, ''))
        accountability_paragraphs = teaming_struct.get('accountability_paragraphs') if isinstance(teaming_struct.get('accountability_paragraphs'), list) else []
        _set_block_text(teaming_strategy, 1, accountability_paragraphs[0] if len(accountability_paragraphs) > 0 else _block_text(teaming_strategy, 1, ''))
        _set_block_text(teaming_strategy, 2, accountability_paragraphs[1] if len(accountability_paragraphs) > 1 else _block_text(teaming_strategy, 2, ''))
        _set_block_text(teaming_strategy, 3, teaming_struct.get('transition_heading') or _block_text(teaming_strategy, 3, ''))
        _set_block_text(teaming_strategy, 4, teaming_struct.get('transition_paragraph') or _block_text(teaming_strategy, 4, ''))
        transition_bullets = teaming_struct.get('transition_bullets') if isinstance(teaming_struct.get('transition_bullets'), list) else []
        for idx in range(3):
            _set_block_text(teaming_strategy, 5 + idx, transition_bullets[idx] if len(transition_bullets) > idx else _block_text(teaming_strategy, 5 + idx, ''))

    key_differentiators = sections.get('key_differentiators', {})
    diff_struct = _json_object(structured.get('key_differentiators'))
    _set_block_text(key_differentiators, 0, diff_struct.get('intro') or _block_text(key_differentiators, 0, ''))
    diff_items = diff_struct.get('items') if isinstance(diff_struct.get('items'), list) else []
    for idx in range(5):
        if len(diff_items) > idx and isinstance(diff_items[idx], dict):
            blocks = key_differentiators.get('blocks') or []
            block = blocks[idx + 1] if len(blocks) > idx + 1 else {}
            if isinstance(block.get('text'), list):
                block['text'][0] = _truncate(str(diff_items[idx].get('title') or block['text'][0]), 80)
            _set_framed_text(key_differentiators, idx + 1, _truncate(str(diff_items[idx].get('detail') or ''), 240))

    market_capacity = sections.get('market_capacity_confirmation', {})
    market_struct = _json_object(structured.get('market_capacity_confirmation'))
    _set_block_text(market_capacity, 0, market_struct.get('opening') or _first_sentence(docs.get('capture_response_package', '')))
    criteria = market_struct.get('criteria') if isinstance(market_struct.get('criteria'), list) else []
    for idx in range(4):
        criterion = criteria[idx] if len(criteria) > idx and isinstance(criteria[idx], dict) else {}
        _set_block_text(market_capacity, idx * 2 + 1, criterion.get('label') or _block_text(market_capacity, idx * 2 + 1, f'Criterion {idx + 1}'))
        _set_block_text(market_capacity, idx * 2 + 2, criterion.get('text') or _block_text(market_capacity, idx * 2 + 2, ''))
    _set_block_text(market_capacity, 9, market_struct.get('readiness_label') or _block_text(market_capacity, 9, '6.1 Technical Infrastructure Readiness'))
    readiness_bullets = market_struct.get('readiness_bullets') if isinstance(market_struct.get('readiness_bullets'), list) else []
    for idx in range(4):
        _set_block_text(market_capacity, 10 + idx, readiness_bullets[idx] if len(readiness_bullets) > idx else _block_text(market_capacity, 10 + idx, ''))

    closing = sections.get('points_of_contact_and_closing', {})
    closing_struct = _json_object(structured.get('points_of_contact_and_closing'))
    closing_paragraphs = closing_struct.get('paragraphs') if isinstance(closing_struct.get('paragraphs'), list) else []
    _set_block_text(closing, 0, closing_paragraphs[0] if len(closing_paragraphs) > 0 else _first_sentence(docs.get('submission_email', '')))
    _set_block_text(closing, 1, closing_paragraphs[1] if len(closing_paragraphs) > 1 else _block_text(closing, 1, ''))

    return payload
