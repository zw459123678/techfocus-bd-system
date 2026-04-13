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
                _first_sentence(docs.capability_summary, _block_text(executive_summary, 0, '')),
                _block_text(executive_summary, 1, ''),
                _block_text(executive_summary, 2, ''),
            ],
            'core_advantages_label': _block_text(executive_summary, 3, 'Core Advantages'),
            'bullets': [
                _first_sentence(docs.capability_statement_email, 'Capability statement prepared for this opportunity.'),
                _first_sentence(docs.relevant_experience, 'Relevant experience identified from current company knowledge.'),
                _first_sentence(docs.submission_email, 'Submission communication drafted for follow-up.'),
                _first_sentence(docs.technical_response, 'Technical capability summary prepared for the opportunity.'),
                _first_sentence(docs.technical_approach, 'Delivery approach aligned to the stated requirement.'),
                _first_sentence(docs.capture_response_package, 'Capture package prepared from the available snapshot.'),
            ],
        },
        'technical_capability_matrix': {
            'intro': _first_sentence(docs.technical_response, technical_capability.get('intro', '')),
            'rows': ((technical_capability.get('table') or {}).get('rows') or []),
            'section_pairs': [
                {'heading': '1.1 Enterprise Application Delivery', 'body': _first_sentence(docs.technical_approach, 'Application modernization and delivery support.')},
                {'heading': '1.2 Security, Compliance, and Data Handling', 'body': _first_sentence(docs.compliance_bullets, 'Compliance and security support aligned to the opportunity.')},
                {'heading': '1.3 Delivery Governance and Program Controls', 'body': 'Structured project management and delivery controls support dependable execution.'},
                {'heading': '1.4 Analytics, AI, and Automation', 'body': _first_sentence(docs.technical_response, 'Analytics and AI support align to mission system improvement goals.')},
            ],
        },
        'key_personnel': {
            'intro': key_personnel.get('intro', ''),
            'rows': ((key_personnel.get('table') or {}).get('rows') or []),
            'designation_heading': _block_text(key_personnel, 0, '2.1 Leadership Designations'),
            'designation_paragraphs': [
                _block_text(key_personnel, 1, ''),
                _block_text(key_personnel, 2, ''),
                _block_text(key_personnel, 3, ''),
            ],
        },
        'past_performance': {
            'intro': _first_sentence(docs.relevant_experience, past_performance.get('intro', '')),
            'rows': ((past_performance.get('table') or {}).get('rows') or []),
            'highlight_pairs': [
                {'title': _block_text(past_performance, 1, 'Performance Highlight 1'), 'detail': _first_sentence(docs.past_performance, 'Validated past performance should be inserted before external use.')},
                {'title': _block_text(past_performance, 3, 'Performance Highlight 2'), 'detail': _first_sentence(docs.relevant_experience, 'Relevant experience should be tailored to the final scope.')},
                {'title': _block_text(past_performance, 5, 'Performance Highlight 3'), 'detail': 'Additional validated references can be inserted as the opportunity matures.'},
            ],
        },
        'teaming_strategy': {
            'intro': teaming_strategy.get('intro', ''),
            'rows': ((teaming_strategy.get('table') or {}).get('rows') or []),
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
                {'title': 'Capture-Ready Positioning', 'detail': _truncate(_first_sentence(docs.capability_statement_email, 'Positioning aligns with the opportunity set-aside and timing.'))},
                {'title': 'Enterprise Software + AI Blend', 'detail': _truncate(_first_sentence(docs.teaming_outreach, 'Team combines enterprise delivery, analytics, and AI support.'))},
                {'title': 'Vehicle and Certification Fit', 'detail': 'Contract vehicles and certifications support federal procurement readiness.'},
                {'title': 'Cybersecurity Depth', 'detail': 'Security and compliance strengths support ATO and RMF-heavy environments.'},
                {'title': 'Delivery Discipline', 'detail': 'Project controls, quality checkpoints, and evidence-backed delivery support dependable execution.'},
            ],
        },
        'market_capacity_confirmation': {
            'opening': _first_sentence(docs.capture_response_package, 'Capture response package prepared from the available opportunity snapshot.'),
            'criteria': [
                {'label': 'Criterion 1', 'text': _first_sentence(docs.capability_summary, 'Capability positioning summarized for the opportunity.')},
                {'label': 'Criterion 2', 'text': _first_sentence(docs.technical_response, 'Technical response points summarized for the opportunity.')},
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
                _first_sentence(docs.submission_email, f"Primary government contact is {seed_payload.get('meta', {}).get('submitted_to', {}).get('name', 'Government Contact')}."),
                'TechFocus welcomes the opportunity to discuss capability fit, staffing, teaming, and delivery approach in greater detail.',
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
