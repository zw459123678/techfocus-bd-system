import json
from typing import Dict

import google.generativeai as genai


def generate_outreach_artifacts(assets: Dict) -> Dict[str, str]:
    opportunity = assets['normalized_opportunity']
    templates = assets['capability_assets']['submission_templates']
    company_facts = assets['capability_assets']['company_facts']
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
    model = genai.GenerativeModel('gemini-2.5-pro')
    text = model.generate_content(prompt).text.strip()
    if text.startswith('```json'):
        text = text[7:-3].strip()
    elif text.startswith('```'):
        text = text[3:-3].strip()
    return json.loads(text)
