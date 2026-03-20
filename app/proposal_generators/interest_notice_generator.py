import json
from typing import Dict

import google.generativeai as genai


def generate_interest_notice(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    company_facts = assets['capability_assets']['company_facts']
    prompt = f"""Generate a concise interest notice in fixed format.

Required sections:
1. Statement of Interest
2. Relevant Capability Fit
3. Socio-Economic / Company Profile
4. Requested Next Step

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Company facts:
{json.dumps(company_facts, ensure_ascii=False)}

Constraints:
- Keep it short and outreach-ready.
- Do not fabricate unavailable contact details or contract vehicles.
"""
    model = genai.GenerativeModel('gemini-2.5-pro')
    return model.generate_content(prompt).text.strip()
