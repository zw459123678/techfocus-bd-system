import json
import os
from dataclasses import replace
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from dotenv import load_dotenv

from app.common.paths import KNOWLEDGE_BASE_DIR
from app.common.type_models.proposals import (
    ProposalOpportunityResult,
    ProposalScorePayloadResult,
)
from app.common.type_models.rules import ClassificationResult
from app.common.type_models.serialization import to_serializable
from app.proposals.notice_id import canonical_notice_id
from app.proposals.generators.capability_statement_generator import generate_capability_statement
from app.proposals.generators.capability_summary_generator import generate_capability_summary
from app.proposals.generators.compliance_bullets_generator import generate_compliance_bullets
from app.proposals.generators.executive_summary_generator import generate_executive_summary
from app.proposals.generators.experience_generator import generate_relevant_experience
from app.proposals.generators.interest_notice_generator import generate_interest_notice
from app.proposals.generators.management_approach_generator import generate_management_approach
from app.proposals.generators.outreach_generator import generate_outreach_artifacts
from app.proposals.generators.past_performance_generator import generate_past_performance_section
from app.proposals.generators.pricing_assumptions_generator import generate_pricing_assumptions
from app.proposals.generators.staffing_plan_generator import generate_staffing_plan
from app.proposals.generators.submission_email_generator import generate_submission_email
from app.proposals.generators.technical_approach_generator import generate_technical_approach
from app.proposals.proposal_assets import build_proposal_assets
from app.proposals.template_inputs import TemplateDocInputs

STAFF_INDEX_PATH = KNOWLEDGE_BASE_DIR / 'staff_capability_index.json'
COMPANY_PROFILE_PATH = KNOWLEDGE_BASE_DIR / 'combined_company_profile.json'
FINANCIAL_SUMMARY_PATH = KNOWLEDGE_BASE_DIR / 'paragon_financial_summary.json'

load_dotenv()

COMPANY_PROFILE = """TechFocus / Paragon profile:
- Core capabilities: custom software development, AI/ML, data analytics, cloud, cyber, systems engineering, mission support
- Target vehicles: small business and socio-economic set-aside opportunities where technical differentiation matters
- Preferred outputs: concise, executive-friendly, capture-oriented drafting
"""


def load_json_file(path: str, default: Dict) -> Dict:
    if not os.path.exists(path):
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_staff_index() -> Dict:
    return load_json_file(STAFF_INDEX_PATH, {'staff_count': 0, 'profiles': []})


def load_company_context() -> Dict:
    return load_json_file(COMPANY_PROFILE_PATH, {})


def load_financial_context() -> Dict:
    data = load_json_file(FINANCIAL_SUMMARY_PATH, {})
    if isinstance(data, list):
        return {'financial_summaries': data}
    return data


def summarize_staff_fit(staff_index: Dict, opportunity: Dict) -> str:
    text = f"{opportunity.get('title','')}\n{opportunity.get('description','')}".lower()
    scored = []
    for profile in staff_index.get('profiles', []):
        score = 0
        for skill in profile.get('top_skills', []):
            if skill.lower() in text:
                score += 2
        for category in profile.get('skill_categories', {}).keys():
            if category.replace('_', ' ') in text:
                score += 1
        if score > 0:
            scored.append((score, profile))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:5]
    if not top:
        return 'No clear internal staff match identified from indexed resumes yet.'
    lines = []
    for score, profile in top:
        lines.append(
            f"- {profile.get('name','Unknown')} | {profile.get('headline','')} | skills: {', '.join(profile.get('top_skills', [])[:8])}"
        )
    return '\n'.join(lines)


def _opportunity_payload_dict(opportunity: ProposalOpportunityResult) -> Dict[str, str]:
    return {
        'title': opportunity.title,
        'notice_id': opportunity.notice_id,
        'agency': opportunity.agency,
        'subagency': opportunity.subagency,
        'office': opportunity.office,
        'naics_code': opportunity.naics_code,
        'set_aside': opportunity.set_aside,
        'deadline': opportunity.deadline,
        'url': opportunity.url,
        'description': opportunity.description,
        'notice_type': opportunity.notice_type,
        'clearance_required': opportunity.clearance_required,
        'response_type': opportunity.response_type,
        'contract_type': opportunity.contract_type,
        'contract_vehicle': opportunity.contract_vehicle,
    }


def _safe_json(text: str) -> Dict:
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:-3].strip()
    elif text.startswith("```"):
        text = text[3:-3].strip()
    return json.loads(text)


def _doc_text(value) -> str:
    if value is None:
        return ''
    if isinstance(value, dict):
        for key in ('body', 'content', 'text'):
            if value.get(key):
                return str(value.get(key)).strip()
        return json.dumps(value, ensure_ascii=False, indent=2).strip()
    return str(value).strip()


def _build_proposal_assets(
    opportunity: ProposalOpportunityResult,
    ai_score: ProposalScorePayloadResult,
) -> Dict:
    opportunity_payload = _opportunity_payload_dict(opportunity)
    requirements = dict(ai_score.requirements or {})
    classification = ai_score.classification
    return build_proposal_assets(
        replace(
            opportunity,
            notice_type=classification.classification_basis.get('notice_type', opportunity.notice_type),
        ),
        classification,
        requirements,
        to_serializable(ai_score),
    )


def _build_capture_response_package(proposal_assets: Dict, docs: Dict[str, str]) -> str:
    opportunity = proposal_assets.get('normalized_opportunity', {})
    requirements = proposal_assets.get('requirements', {}) or {}
    lines = [
        f"Opportunity: {opportunity.get('title', 'N/A')}",
        f"Agency: {opportunity.get('agency', 'N/A')}",
        f"Notice / Solicitation: {opportunity.get('notice_id') or opportunity.get('solicitation_number') or 'N/A'}",
        '',
        '1. Opportunity Understanding',
        f"- Core need summary: {opportunity.get('description', 'N/A')}",
        f"- Notice type: {opportunity.get('notice_type', 'N/A')}",
        f"- Set-aside: {opportunity.get('set_aside', 'N/A')}",
        '',
        '2. Capability Positioning Summary',
        _doc_text(docs.get('capability_summary', '')),
        '',
        '3. Draft Response Narrative',
        _doc_text(docs.get('sources_sought_draft', docs.get('capability_statement_email', ''))),
        '',
        '4. Requirement / Fit Notes',
        _doc_text(docs.get('compliance_bullets', '')),
        '',
        '5. Relevant Experience',
        _doc_text(docs.get('relevant_experience', docs.get('past_performance', ''))),
        '',
        '6. Teaming / Outreach Draft',
        _doc_text(docs.get('teaming_outreach', '')),
        '',
        '7. Submission Email Draft',
        _doc_text(docs.get('submission_email', '')),
    ]

    requested_items = []
    if requirements.get('clearance_required'):
        requested_items.append(f"- Clearance / vetting noted: {requirements.get('clearance_required')}")
    if requirements.get('response_type'):
        requested_items.append(f"- Requested response type: {requirements.get('response_type')}")
    if requirements.get('named_products'):
        requested_items.append(f"- Named products / platforms: {', '.join(requirements.get('named_products', []))}")
    if requirements.get('mandatory_credentials'):
        requested_items.append(f"- Mandatory credentials noted: {', '.join(requirements.get('mandatory_credentials', []))}")
    if requirements.get('requirement_lines'):
        requested_items.append('- Key requested items / requirement lines:')
        requested_items.extend(f"  • {line}" for line in requirements.get('requirement_lines', [])[:8])
    if requested_items:
        lines.extend(['', '8. Requested Items Checklist', *requested_items])

    return '\n'.join(line for line in lines if line is not None).strip()


def _generate_common_docs(proposal_assets: Dict, ai_score: Dict) -> Dict[str, str]:
    docs = generate_outreach_artifacts(proposal_assets)
    docs['interest_notice'] = generate_interest_notice(proposal_assets)
    docs['relevant_experience'] = generate_relevant_experience(proposal_assets)
    docs['capability_summary'] = generate_capability_summary(proposal_assets)
    docs['submission_email'] = generate_submission_email(proposal_assets, proposal_assets.get('strategy', {}).get('artifacts', []))

    package_type = proposal_assets.get('strategy', {}).get('package_type')
    if package_type == 'capability_statement':
        docs['capability_statement'] = generate_capability_statement(proposal_assets)
    if package_type in {'capture_response', 'fast_bid', 'full_proposal'}:
        docs['compliance_bullets'] = docs.get('compliance_bullets') or generate_compliance_bullets(proposal_assets)
        docs['capture_response_package'] = _build_capture_response_package(proposal_assets, docs)

    if package_type in {'intel_only', 'opportunity_light'}:
        docs['internal_capture_summary'] = docs.get('internal_capture_summary') or ai_score.get('reason', '')
    return docs


def _generate_bid_docs(proposal_assets: Dict, package_type: str) -> Dict[str, str]:
    docs = {
        'technical_approach': generate_technical_approach(proposal_assets, concise=False),
        'technical_response': generate_technical_approach(proposal_assets, concise=True),
        'compliance_bullets': generate_compliance_bullets(proposal_assets),
        'past_performance': generate_past_performance_section(proposal_assets),
    }
    if package_type == 'full_proposal':
        docs.update({
            'executive_summary': generate_executive_summary(proposal_assets),
            'management_approach': generate_management_approach(proposal_assets),
            'staffing_plan': generate_staffing_plan(proposal_assets),
            'pricing_assumptions': generate_pricing_assumptions(proposal_assets),
        })
    return docs


def build_session_writeback_seed(opportunity: ProposalOpportunityResult, ai_score: ProposalScorePayloadResult) -> Dict:
    proposal_assets = _build_proposal_assets(opportunity, ai_score)
    strategy = proposal_assets.get('strategy', {})
    package_type = strategy.get('package_type')
    return {
        'notice_id': canonical_notice_id(proposal_assets.get('normalized_opportunity', {}) or {}),
        'package_type': package_type,
        'prompt_context': proposal_assets.get('prompt_context', {}),
        'opportunity': proposal_assets.get('normalized_opportunity', {}),
        'classification': to_serializable(proposal_assets.get('classification', {})),
        'requirements': proposal_assets.get('requirements', {}),
        'relevant_experience_summary': proposal_assets.get('relevant_experience_summary', ''),
        'company_facts': proposal_assets.get('selected_company_facts')
        or proposal_assets.get('capability_assets', {}).get('company_facts', {}),
        'artifacts': strategy.get('artifacts', []),
        'docs': {},
    }


def generate_go_docs(
    opportunity: ProposalOpportunityResult,
    ai_score: ProposalScorePayloadResult,
    docs_override: Optional[Dict[str, str]] = None,
    *,
    strict_override: bool = False,
) -> Dict[str, str]:
    proposal_assets = _build_proposal_assets(opportunity, ai_score)
    strategy = proposal_assets.get('strategy', {})
    package_type = strategy.get('package_type')
    notice_id = canonical_notice_id(_opportunity_payload_dict(opportunity))

    docs = _generate_common_docs(proposal_assets, to_serializable(ai_score))

    if package_type in {'full_proposal', 'fast_bid', 'capture_response'}:
        docs.update(_generate_bid_docs(proposal_assets, package_type))
        if package_type == 'capture_response':
            docs['capture_response_package'] = _build_capture_response_package(proposal_assets, docs)

    if docs_override:
        merged = dict(docs)
        merged.update(docs_override)
        docs = merged
    elif strict_override:
        raise FileNotFoundError(
            f'Session writeback docs not found for notice_id={notice_id}, package_type={package_type}'
        )
    if package_type == 'capture_response' and 'capture_response_package' not in docs:
        docs['capture_response_package'] = _build_capture_response_package(proposal_assets, docs)
    return docs


def _normalize_doc_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "\n".join(str(item).strip() for item in value if item is not None).strip()
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, indent=2).strip()
    return str(value).strip()


def write_generated_docs(base_dir: str, docs: Dict[str, str]) -> List[Tuple[str, str]]:
    os.makedirs(base_dir, exist_ok=True)
    written = []
    for key, value in docs.items():
        filename = f"{key}.md"
        path = os.path.join(base_dir, filename)
        normalized_value = _normalize_doc_value(value)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(normalized_value + "\n")
        written.append((key, path))
    stamp = os.path.join(base_dir, 'generated_at.txt')
    with open(stamp, 'w', encoding='utf-8') as f:
        f.write(datetime.utcnow().isoformat() + 'Z\n')
    return written
