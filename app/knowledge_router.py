import json
import os
from typing import Dict, List

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
KNOWLEDGE_ROOT = os.path.join(REPO_ROOT, 'knowledges')
BOILERPLATE_ROOT = os.path.join(KNOWLEDGE_ROOT, 'boilerplate')
TEMPLATE_ROOT = os.path.join(KNOWLEDGE_ROOT, 'templates')
COMPANY_PROFILE_PATH = os.path.join(KNOWLEDGE_ROOT, 'combined_company_profile.json')
STAFF_INDEX_PATH = os.path.join(KNOWLEDGE_ROOT, 'staff_capability_index.json')

DEFAULT_BOILERPLATE = {
    'management_narrative': 'TechFocus uses a delivery model centered on clear ownership, disciplined program management, and transparent customer communication.',
    'cybersecurity_narrative': 'TechFocus brings practical cybersecurity, RMF, compliance, and operational hardening experience for federal environments.',
    'ai_data_narrative': 'TechFocus combines AI, analytics, and data engineering to improve mission decisions, automation, and reporting.',
    'cloud_modernization_narrative': 'TechFocus supports cloud and hybrid modernization through secure architecture, migration planning, and platform engineering.',
    'quality_assurance_language': 'Quality is managed through reviews, traceability, validation checkpoints, and continuous improvement loops.',
    'risk_management_language': 'Program risks are identified early, tracked visibly, and mitigated through technical and management controls.',
    'compliance_language': 'Compliance is addressed through requirement traceability, policy alignment, and evidence-backed delivery artifacts.',
}

DEFAULT_TEMPLATES = {
    'sources_sought_response': 'Provide a concise capabilities-first response tailored to the stated market research objectives.',
    'rfi_response': 'Provide a concise technical and capability response mapped to the request for information.',
    'capability_briefing_request': 'Request a short capability briefing and highlight relevant mission fit.',
    'quote_transmittal': 'Transmit the attached response package and request confirmation of receipt.',
    'teaming_outreach': 'Introduce TechFocus, explain fit, and propose a short teaming discussion.',
    'proposal_cover_letter': 'Transmit the formal proposal package and summarize enclosed documents.',
}


def _load_json(path: str, default):
    if not os.path.exists(path):
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _load_text(path: str, default: str = '') -> str:
    if not os.path.exists(path):
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return f.read().strip()


def load_company_profile() -> Dict:
    return _load_json(COMPANY_PROFILE_PATH, {})


def load_staff_index() -> Dict:
    return _load_json(STAFF_INDEX_PATH, {'profiles': []})


def load_boilerplate_library() -> Dict[str, str]:
    payload = {}
    for key, default in DEFAULT_BOILERPLATE.items():
        payload[key] = _load_text(os.path.join(BOILERPLATE_ROOT, f'{key}.md'), default)
    return payload


def load_submission_templates() -> Dict[str, str]:
    payload = {}
    for key, default in DEFAULT_TEMPLATES.items():
        payload[key] = _load_text(os.path.join(TEMPLATE_ROOT, f'{key}.md'), default)
    return payload


def build_company_facts(company_profile: Dict) -> Dict:
    capabilities = company_profile.get('capabilities', {}) if isinstance(company_profile, dict) else {}
    return {
        'company_name': 'TechFocus LLC',
        'certifications': ['8(a)', 'WOSB', 'GSA MAS'],
        'vehicles': ['GSA MAS'],
        'contact_name': 'Lijuan Wang',
        'contact_email': 'maidong1024@gmail.com',
        'core_capabilities': capabilities.get('core', []),
        'positioning_guidance': (company_profile.get('positioning_guidance') or {}).get('default', ''),
    }


def assemble_capability_assets() -> Dict:
    company_profile = load_company_profile()
    return {
        'company_profile': company_profile,
        'company_facts': build_company_facts(company_profile),
        'boilerplate': load_boilerplate_library(),
        'submission_templates': load_submission_templates(),
        'staff_index': load_staff_index(),
    }
