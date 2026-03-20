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


def generate_go_docs(opportunity: Dict, ai_score: Dict) -> Dict[str, str]:
    staff_index = load_staff_index()
    staff_fit = summarize_staff_fit(staff_index, opportunity)
    company_context = load_company_context()
    financial_context = load_financial_context()
    requirements = ai_score.get('requirements', {}) or {}
    proposal_assets = build_proposal_assets(
        {
            **opportunity,
            'notice_type': (ai_score.get('classification') or {}).get('notice_type', opportunity.get('notice_type', '')),
        },
        ai_score.get('classification', {}),
        requirements,
        ai_score,
    )
    relevant_experience = proposal_assets.get('relevant_experience', [])
    relevant_experience_summary = proposal_assets.get('relevant_experience_summary', render_experience_summary(relevant_experience))
    strategy = proposal_assets.get('strategy', {})
    capability_assets = proposal_assets.get('capability_assets', {})
    prompt_context = proposal_assets.get('prompt_context', {})
    prompt = f"""You are a federal business development writer.

Use the opportunity and company profile below to generate concise INTERNAL-FIRST draft artifacts.

{COMPANY_PROFILE}

Prompt route: {prompt_context.get('route', '')}
Prompt instruction: {prompt_context.get('instruction', '')}
Package type: {strategy.get('package_type', '')}
Target artifacts: {strategy.get('artifacts', [])}

Opportunity:
Title: {opportunity.get('title','')}
Agency: {opportunity.get('agency','')}
Subagency: {opportunity.get('subagency','')}
Office: {opportunity.get('office','')}
NAICS: {opportunity.get('naics_code','')}
Set-Aside: {opportunity.get('set_aside','')}
Deadline: {opportunity.get('deadline','')}
URL: {opportunity.get('url','')}
Description: {opportunity.get('description','')[:12000]}

AI score:
Recommendation: {ai_score.get('recommendation','')}
Win Probability: {ai_score.get('win_probability','')} ({ai_score.get('win_probability_value', '')})
Reason: {ai_score.get('reason','')}
Risks: {ai_score.get('risks', [])}
Missing Capabilities: {ai_score.get('missing_capabilities', [])}
Suggested Next Step: {ai_score.get('suggested_next_step', '')}
Classification: {json.dumps(ai_score.get('classification', {}), ensure_ascii=False)}

Indexed internal staff fit (use this for realistic staffing language, but do not invent unavailable certifications/clearances):
{staff_fit}

Combined company context (TechFocus + acquired Paragon capability base):
{json.dumps(company_context, ensure_ascii=False)}

Selected capability assets:
{json.dumps(capability_assets.get('company_facts', {}), ensure_ascii=False)}

Boilerplate library snippets:
{json.dumps(capability_assets.get('boilerplate', {}), ensure_ascii=False)[:5000]}

Submission templates:
{json.dumps(capability_assets.get('submission_templates', {}), ensure_ascii=False)[:4000]}

Financial/context signals (use cautiously for internal credibility framing, not fabricated proposal claims):
{json.dumps(financial_context, ensure_ascii=False)[:5000]}

Parsed requirements / extracted signals:
{json.dumps(requirements, ensure_ascii=False)[:5000]}

Relevant experience candidates:
{relevant_experience_summary}

Return EXACTLY valid JSON with keys:
{{
  "sources_sought_draft": "...",
  "capability_summary": "...",
  "teaming_outreach": "...",
  "internal_capture_summary": "...",
  "executive_summary": "...",
  "technical_approach": "...",
  "management_approach": "...",
  "staffing_plan": "...",
  "past_performance": "...",
  "technical_response": "...",
  "compliance_bullets": "...",
  "pricing_assumptions": "...",
  "relevant_experience": "...",
  "capability_statement_email": "...",
  "interest_notice": "...",
  "submission_email": "..."
}}
"""
    model = genai.GenerativeModel('gemini-2.5-pro')
    response = model.generate_content(prompt)
    return _safe_json(response.text)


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
