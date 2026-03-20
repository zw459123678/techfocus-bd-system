import json
from typing import Dict

import google.generativeai as genai


def generate_capability_summary(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    company_facts = assets['capability_assets']['company_facts']
    prompt = f"""Write a concise capability summary.

Required sections:
1. TechFocus Snapshot
2. Relevant Capabilities
3. Socio-Economic / Contracting Profile
4. Why Relevant Here

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Company facts:
{json.dumps(company_facts, ensure_ascii=False)}

Constraints:
- Keep it concise.
- Make it usable in a capability response or short proposal package.
"""
    model = genai.GenerativeModel('gemini-2.5-pro')
    return model.generate_content(prompt).text.strip()
