import json
from typing import Dict

from app.integrations.ai_client import generate_json, generate_text


def generate_outreach_artifacts(assets: Dict) -> Dict[str, str]:
    opportunity = assets['normalized_opportunity']
    templates = assets['capability_assets']['submission_templates']
    company_facts = assets.get('selected_company_facts') or assets['capability_assets']['company_facts']
    prompt = f"""Generate lightweight federal BD outreach artifacts.

Return EXACTLY valid JSON with keys:
{{
  "capability_statement_email": "...",
  "interest_notice": "...",
  "teaming_outreach": "...",
  "sources_sought_draft": "..."
}}

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:5000]}

Company facts:
{json.dumps(company_facts, ensure_ascii=False)}

Templates:
{json.dumps(templates, ensure_ascii=False)[:3000]}

Constraints:
- Keep each artifact concise.
- Make them clearly different in purpose.
- Do not invent unavailable corporate facts.
"""
    return generate_json(prompt)
