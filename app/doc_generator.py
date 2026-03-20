import json
import os
from datetime import datetime
from typing import Dict, List, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
STAFF_INDEX_PATH = os.path.join(REPO_ROOT, 'knowledges', 'staff_capability_index.json')
COMPANY_PROFILE_PATH = os.path.join(REPO_ROOT, 'knowledges', 'combined_company_profile.json')
FINANCIAL_SUMMARY_PATH = os.path.join(REPO_ROOT, 'knowledges', 'paragon_financial_summary.json')

import google.generativeai as genai
from dotenv import load_dotenv

from app.past_performance_router import render_experience_summary, select_relevant_experience
from app.proposal_assets import build_proposal_assets
from app.proposal_generators.executive_summary_generator import generate_executive_summary
from app.proposal_generators.technical_approach_generator import generate_technical_approach
from app.proposal_generators.experience_generator import generate_relevant_experience
from app.proposal_generators.outreach_generator import generate_outreach_artifacts
from app.proposal_generators.submission_email_generator import generate_submission_email
from app.proposal_generators.management_approach_generator import generate_management_approach
from app.proposal_generators.staffing_plan_generator import generate_staffing_plan
from app.proposal_generators.compliance_bullets_generator import generate_compliance_bullets
from app.proposal_generators.pricing_assumptions_generator import generate_pricing_assumptions
from app.proposal_generators.capability_summary_generator import generate_capability_summary
from app.proposal_generators.past_performance_generator import generate_past_performance_section
from app.proposal_generators.interest_notice_generator import generate_interest_notice

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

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


def _safe_json(text: str) -> Dict:
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:-3].strip()
    elif text.startswith("```"):
        text = text[3:-3].strip()
    return json.loads(text)


def _build_proposal_assets(opportunity: Dict, ai_score: Dict) -> Dict:
    requirements = ai_score.get('requirements', {}) or {}
    return build_proposal_assets(
        {
            **opportunity,
            'notice_type': (ai_score.get('classification') or {}).get('notice_type', opportunity.get('notice_type', '')),
        },
        ai_score.get('classification', {}),
        requirements,
        ai_score,
    )


def _generate_common_docs(proposal_assets: Dict, ai_score: Dict) -> Dict[str, str]:
    docs = generate_outreach_artifacts(proposal_assets)
    docs['interest_notice'] = generate_interest_notice(proposal_assets)
    docs['relevant_experience'] = generate_relevant_experience(proposal_assets)
    docs['capability_summary'] = generate_capability_summary(proposal_assets)
    docs['submission_email'] = generate_submission_email(proposal_assets, proposal_assets.get('strategy', {}).get('artifacts', []))
    if proposal_assets.get('strategy', {}).get('package_type') in {'intel_only', 'opportunity_light'}:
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


def generate_go_docs(opportunity: Dict, ai_score: Dict) -> Dict[str, str]:
    proposal_assets = _build_proposal_assets(opportunity, ai_score)
    strategy = proposal_assets.get('strategy', {})
    package_type = strategy.get('package_type')
    docs = _generate_common_docs(proposal_assets, ai_score)

    if package_type in {'full_proposal', 'fast_bid', 'capture_response'}:
        docs.update(_generate_bid_docs(proposal_assets, package_type))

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
