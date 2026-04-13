import json
import os
from typing import Dict, List, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
KNOWLEDGE_ROOT = os.path.join(REPO_ROOT, 'knowledge_base')
BOILERPLATE_ROOT = os.path.join(KNOWLEDGE_ROOT, 'boilerplate')
TEMPLATE_ROOT = os.path.join(KNOWLEDGE_ROOT, 'templates')
COMPANY_KNOWLEDGE_BASE_PATH = os.path.join(KNOWLEDGE_ROOT, 'company_knowledge_base.json')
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


def load_company_knowledge_base() -> Dict:
    return _load_json(COMPANY_KNOWLEDGE_BASE_PATH, {})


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
        'legal_name': 'TechFocus LLC',
        'certifications': ['SBA 8(a)', 'WOSB', 'GSA MAS'],
        'vehicles': ['GSA MAS'],
        'gsa_schedule': '47QSWA22D0091',
        'uei': 'VK6PGKQ6CFN9',
        'cage': '8YU06',
        'contact_name': 'Dr. Lijuan Wang',
        'contact_title': 'President',
        'contact_email': 'lwang@techfocususa.com',
        'phone': '304-906-8124',
        'address': '1601 29th St. Suite 1292, Boulder, CO 80301',
        'website': 'techfocususa.com',
        'naics_codes': ['541511', '541512', '541513', '541519', '541715', '518210', '541330'],
        'core_capabilities': capabilities.get('core', []),
        'differentiators': [
            'SBA 8(a) Certified & GSA MAS Contract Holder',
            'Access to TS/SCI cleared cybersecurity professionals',
            'CMMC C3PAO access — DoD supply chain compliance',
            'AI expertise for scientific & mission applications',
            'Rapid integration of AI, cyber, and data analytics',
            'Team backgrounds: NREL, DoD, national labs & enterprise',
        ],
        'key_contracts': [
            'MDA SHIELD IDIQ (HQ085926DF561) — Missile Defense Agency',
            'GSA MAS (47QSWA22D0091) — Multiple Award Schedule',
            'SOCOM Cyber Support — Active',
            'Space Force SE & Cyber — $7.91M Active',
        ],
        'past_performance_highlights': [
            'Space Force System Engineering & Cyber — $7.91M',
            'Army Military Orders & Exercise Planning — $4.11M',
            'SOCOM Cybersecurity Support — $3.20M',
            'Navy Instructional System Design — $2.07M',
            'SOCOM System Engineering (Prime) — $1.52M',
            'USTRANSCOM Functional User Training — $230K',
            'Total contract value ~ $20.8M',
        ],
        'positioning_guidance': (company_profile.get('positioning_guidance') or {}).get('default', ''),
    }


def select_relevant_company_facts(company_facts: Dict, opportunity: Dict, requirements: Optional[Dict] = None) -> Dict:
    requirements = requirements or {}
    opportunity = opportunity or {}
    selected = dict(company_facts or {})
    keywords = [str(value).lower() for value in (requirements.get('capability_keywords') or []) if value]
    haystack = ' '.join(
        str(value or '')
        for value in [
            opportunity.get('title', ''),
            opportunity.get('agency', ''),
            opportunity.get('notice_type', ''),
            requirements.get('contract_type', ''),
            requirements.get('response_type', ''),
            ' '.join(requirements.get('requirement_lines', [])[:10]),
        ]
    ).lower()

    def _score(item: str) -> int:
        text = str(item or '').lower()
        score = 0
        for keyword in keywords:
            if keyword and keyword in text:
                score += 2
        if haystack and text and any(token in text for token in haystack.split()):
            score += 1
        return score

    for key, limit in [
        ('core_capabilities', 6),
        ('differentiators', 4),
        ('key_contracts', 4),
        ('past_performance_highlights', 4),
    ]:
        items = list(selected.get(key, []) or [])
        if not items:
            continue
        ranked = sorted(items, key=_score, reverse=True)
        matched = [item for item in ranked if _score(item) > 0]
        selected[key] = (matched or ranked)[:limit]

    return selected


def assemble_capability_assets() -> Dict:
    company_profile = load_company_profile()
    company_knowledge_base = load_company_knowledge_base()
    return {
        'company_profile': company_profile,
        'company_knowledge_base': company_knowledge_base,
        'company_facts': build_company_facts(company_profile),
        'boilerplate': load_boilerplate_library(),
        'submission_templates': load_submission_templates(),
        'staff_index': load_staff_index(),
    }
