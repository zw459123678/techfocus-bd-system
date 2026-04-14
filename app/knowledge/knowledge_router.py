import ast
import json
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from app.common.paths import KNOWLEDGE_BASE_DIR, KNOWLEDGE_TEMPLATES_DIR


KNOWLEDGE_ROOT = KNOWLEDGE_BASE_DIR
BOILERPLATE_ROOT = KNOWLEDGE_ROOT / 'boilerplate'
TEMPLATE_ROOT = KNOWLEDGE_TEMPLATES_DIR
COMPANY_KNOWLEDGE_BASE_PATH = KNOWLEDGE_ROOT / 'company_knowledge_base.json'
COMPANY_PROFILE_PATH = KNOWLEDGE_ROOT / 'combined_company_profile.json'
STAFF_INDEX_PATH = KNOWLEDGE_ROOT / 'staff_capability_index.json'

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

_TERM_STOPWORDS = {
    'the', 'and', 'for', 'with', 'from', 'into', 'this', 'that', 'your', 'their',
    'development', 'sustainment', 'support', 'system', 'tool', 'set', 'contracting',
    'division', 'department', 'federal', 'sources', 'sought',
}


def _load_json(path: str, default):
    if not Path(path).exists():
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _load_text(path: str, default: str = '') -> str:
    if not Path(path).exists():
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
        payload[key] = _load_text(BOILERPLATE_ROOT / f'{key}.md', default)
    return payload


def load_submission_templates() -> Dict[str, str]:
    payload = {}
    for key, default in DEFAULT_TEMPLATES.items():
        payload[key] = _load_text(TEMPLATE_ROOT / f'{key}.md', default)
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


def _normalize_terms(values: Sequence[str]) -> List[str]:
    terms: List[str] = []
    for value in values:
        text = str(value or '').strip().lower()
        if not text:
            continue
        if text not in terms:
            terms.append(text)
    return terms


def _normalize_requirement_value(value) -> str:
    if isinstance(value, dict):
        return str(value.get('value') or value.get('code') or '').strip()
    text = str(value or '').strip()
    if not text:
        return ''
    if text.startswith('{') and text.endswith('}'):
        try:
            parsed = ast.literal_eval(text)
        except (SyntaxError, ValueError):
            parsed = None
        if isinstance(parsed, dict):
            return str(parsed.get('value') or parsed.get('code') or text).strip()
    return text


def _title_theme_terms(title: str, agency: str = '') -> List[str]:
    text = f'{title or ""} {agency or ""}'.lower()
    tokens = re.findall(r'[a-z0-9]{4,}', text)
    terms: List[str] = [token for token in tokens if token not in _TERM_STOPWORDS]

    def _add(*items: str) -> None:
        for item in items:
            if item and item not in terms:
                terms.append(item)

    if 'monitor' in text:
        _add('monitoring', 'continuous monitoring', 'operational visibility', 'security monitoring')
    if 'analytic' in text or 'analysis' in text:
        _add('analytics', 'data analytics', 'reporting', 'decision support')
    if 'develop' in text:
        _add('software development', 'application engineering', 'platform engineering')
    if 'sustain' in text:
        _add('operations and maintenance', 'system sustainment', 'platform sustainment')
    if 'tool' in text or 'system' in text or 'platform' in text:
        _add('enterprise system', 'application platform', 'mission software')
    if 'defense' in text or 'dod' in text:
        _add('dod', 'defense', 'mission', 'mission systems')

    return terms[:20]


def _context_terms(opportunity: Dict, requirements: Dict) -> List[str]:
    requirement_lines = requirements.get('requirement_lines', []) or []
    named_products = requirements.get('named_products', []) or []
    values: List[str] = [
        opportunity.get('title', ''),
        opportunity.get('agency', ''),
        opportunity.get('office', ''),
        opportunity.get('notice_type', ''),
        _normalize_requirement_value(requirements.get('contract_type', '')),
        _normalize_requirement_value(requirements.get('response_type', '')),
        _normalize_requirement_value(requirements.get('clearance_required', '')),
    ]
    values.extend(requirements.get('capability_keywords', []) or [])
    values.extend(named_products[:6])
    values.extend(requirement_lines[:8])
    values.extend(_title_theme_terms(opportunity.get('title', ''), opportunity.get('agency', '')))
    return _normalize_terms(values)


def _score_against_terms(text: str, terms: Sequence[str]) -> Tuple[int, List[str]]:
    hay = str(text or '').lower()
    score = 0
    reasons: List[str] = []
    for term in terms:
        if not term:
            continue
        if term in hay:
            weight = 3 if ' ' in term else 1
            score += weight
            reasons.append(term)
    return score, reasons[:4]


def _rank_text_items(items: Sequence[str], terms: Sequence[str], limit: int) -> List[str]:
    normalized = [str(item).strip() for item in items if str(item).strip()]
    ranked = sorted(normalized, key=lambda item: _score_against_terms(item, terms)[0], reverse=True)
    matched = [item for item in ranked if _score_against_terms(item, terms)[0] > 0]
    return (matched or ranked)[:limit]


def _rank_dict_items(items: Sequence[Dict], terms: Sequence[str], *, text_fields: Sequence[str], limit: int) -> List[Dict]:
    ranked: List[Tuple[int, Dict]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        search_text = ' '.join(str(item.get(field, '') or '') for field in text_fields)
        score, reasons = _score_against_terms(search_text, terms)
        payload = dict(item)
        payload['selection_score'] = score
        payload['selection_reasons'] = reasons
        ranked.append((score, payload))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    selected = [payload for _score, payload in ranked if _score > 0]
    if not selected:
        selected = [payload for _score, payload in ranked]
    return selected[:limit]


def _opportunity_theme_flags(opportunity: Dict, requirements: Dict) -> Dict[str, bool]:
    text = " ".join(
        [
            str(opportunity.get("title") or ""),
            str(opportunity.get("agency") or ""),
            str(opportunity.get("office") or ""),
            " ".join(str(x) for x in (requirements.get("capability_keywords") or [])),
            " ".join(str(x) for x in (requirements.get("requirement_lines") or [])[:6]),
            _normalize_requirement_value(requirements.get("clearance_required", "")),
        ]
    ).lower()
    return {
        "analytics": any(term in text for term in ["analytic", "data", "report", "machine learning", "ai"]),
        "security": any(term in text for term in ["security", "compliance", "ato", "rmf", "nist", "fisma", "clearance"]),
        "defense": any(term in text for term in ["dod", "defense", "air force", "space force", "intelligence", "targeting", "combat"]),
        "platform": any(term in text for term in ["platform", "system", "application", "integration", "cloud", "software"]),
        "content": any(term in text for term in ["content", "communications", "outreach", "editorial", "dissemination"]),
    }


def _rank_personnel_items(items: Sequence[Dict], terms: Sequence[str], opportunity: Dict, requirements: Dict, limit: int) -> List[Dict]:
    themes = _opportunity_theme_flags(opportunity, requirements)
    ranked: List[Tuple[int, Dict]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role") or "")
        expertise = str(item.get("expertise") or "")
        name = str(item.get("name") or "")
        search_text = " ".join([name, role, expertise])
        score, reasons = _score_against_terms(search_text, terms)
        lowered_role = role.lower()
        lowered_expertise = expertise.lower()

        if any(term in lowered_role for term in ["president", "ceo", "program manager", "project manager"]):
            score += 3
            reasons = (reasons + ["leadership"])[:4]
        if themes["analytics"] and any(term in lowered_expertise for term in ["analytics", "data", "ai", "integration", "database", "pipeline"]):
            score += 3
        if themes["security"] and any(term in lowered_expertise for term in ["security", "compliance", "ato", "rmf", "nist", "fisma"]):
            score += 3
        if themes["platform"] and any(term in lowered_expertise for term in ["architecture", "full-stack", "application", "cloud", "software", "system"]):
            score += 2
        if themes["content"] and any(term in lowered_expertise for term in ["content", "editorial", "outreach", "communications"]):
            score += 2

        payload = dict(item)
        payload["selection_score"] = score
        payload["selection_reasons"] = reasons[:4]
        ranked.append((score, payload))

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    selected = [payload for score, payload in ranked if score > 3]
    if not selected:
        selected = [payload for _score, payload in ranked]

    leadership = [
        payload for _score, payload in ranked
        if any(term in str(payload.get("role") or "").lower() for term in ["president", "ceo", "program manager", "project manager"])
    ]
    combined: List[Dict] = []
    for item in leadership + selected:
        if item and item not in combined:
            combined.append(item)
    return combined[:limit]


def _parse_contract_like_entry(entry: str) -> Dict:
    text = str(entry or "").strip()
    if not text:
        return {}
    if "—" in text:
        left, right = [part.strip() for part in text.split("—", 1)]
    elif "-" in text:
        left, right = [part.strip() for part in text.split("-", 1)]
    else:
        left, right = text, ""
    project = re.sub(r"\s*\([^)]*\)\s*$", "", left).strip()
    if right.startswith("$"):
        agency = "Federal Agency"
        relevance = text
    else:
        agency = right or "Federal Agency"
        relevance = right or text
    return {
        "project": project or text,
        "agency": agency,
        "scope": text,
        "relevance": relevance,
        "highlight_title": f"{project or text} - {agency}",
    }


def _normalize_project_key(project: str) -> str:
    text = re.sub(r"[^a-z0-9]+", " ", str(project or "").lower()).strip()
    tokens = [token for token in text.split() if token not in {"idiq", "rfi", "contract", "services", "it"}]
    return " ".join(tokens)


def _rank_past_performance_items(
    structured_items: Sequence[Dict],
    key_contracts: Sequence[str],
    highlight_items: Sequence[str],
    terms: Sequence[str],
    opportunity: Dict,
    requirements: Dict,
    limit: int,
) -> List[Dict]:
    themes = _opportunity_theme_flags(opportunity, requirements)
    candidates: List[Dict] = [dict(item) for item in structured_items if isinstance(item, dict)]
    candidates.extend(_parse_contract_like_entry(item) for item in key_contracts if str(item or "").strip())
    candidates.extend(_parse_contract_like_entry(item) for item in highlight_items if str(item or "").strip())

    ranked: List[Tuple[int, Dict]] = []
    for item in candidates:
        if not item:
            continue
        search_text = " ".join(
            [
                str(item.get("project") or ""),
                str(item.get("contract_number") or ""),
                str(item.get("agency") or ""),
                str(item.get("role") or ""),
                str(item.get("period_of_performance") or ""),
                str(item.get("contract_value") or ""),
                str(item.get("scope") or ""),
                str(item.get("headline") or ""),
                str(item.get("highlight_title") or ""),
                str(item.get("highlight_detail") or ""),
                str(item.get("relevance") or ""),
                " ".join(str(tag) for tag in (item.get("capability_tags") or [])),
            ]
        )
        score, reasons = _score_against_terms(search_text, terms)
        lowered = search_text.lower()
        if themes["defense"] and any(term in lowered for term in ["dod", "air force", "space force", "mda", "navy", "socom", "intelligence"]):
            score += 3
        if themes["analytics"] and any(term in lowered for term in ["analytic", "data", "ai", "research", "knowledge", "engineering"]):
            score += 2
        if themes["security"] and any(term in lowered for term in ["cyber", "security", "ato", "rmf", "compliance"]):
            score += 2
        payload = dict(item)
        payload["selection_score"] = score
        payload["selection_reasons"] = reasons[:4]
        ranked.append((score, payload))

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    selected: List[Dict] = []
    seen = set()
    for score, payload in ranked:
        project = str(payload.get("project") or "").strip()
        normalized_project = _normalize_project_key(project)
        if not normalized_project:
            continue
        if normalized_project in seen or any(
            normalized_project in existing or existing in normalized_project
            for existing in seen
        ):
            continue
        seen.add(normalized_project)
        if score > 0 or len(selected) < limit:
            selected.append(payload)
        if len(selected) >= limit:
            break
    return selected[:limit]


def select_relevant_company_facts(company_facts: Dict, opportunity: Dict, requirements: Optional[Dict] = None) -> Dict:
    requirements = requirements or {}
    opportunity = opportunity or {}
    selected = dict(company_facts or {})
    terms = _context_terms(opportunity, requirements)

    for key, limit in [
        ('core_capabilities', 6),
        ('differentiators', 4),
        ('key_contracts', 4),
        ('past_performance_highlights', 4),
    ]:
        items = list(selected.get(key, []) or [])
        if not items:
            continue
        selected[key] = _rank_text_items(items, terms, limit)

    company_knowledge_base = load_company_knowledge_base()
    selected['selected_personnel'] = _rank_personnel_items(
        company_knowledge_base.get('key_personnel', []) or [],
        terms,
        opportunity,
        requirements,
        limit=5,
    )
    selected['selected_past_performance'] = _rank_past_performance_items(
        company_knowledge_base.get('past_performance_highlights', []) or [],
        selected.get('key_contracts', []) or [],
        selected.get('past_performance_highlights', []) or [],
        terms,
        opportunity,
        requirements,
        limit=5,
    )
    technical = company_knowledge_base.get('technical_capabilities', {}) or {}
    selected['selected_technical_capabilities'] = sorted(
        [
            {
                'category': category,
                'items': _rank_text_items(values or [], terms, 4),
                'selection_score': _score_against_terms(' '.join(values or []), terms)[0],
                'selection_reasons': _score_against_terms(' '.join(values or []), terms)[1],
            }
            for category, values in technical.items()
            if _rank_text_items(values or [], terms, 4)
        ],
        key=lambda item: int(item.get('selection_score', 0) or 0),
        reverse=True,
    )
    selected['selection_context_terms'] = terms[:20]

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
