import json
from typing import Dict

import google.generativeai as genai


def generate_management_approach(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    boilerplate = assets['capability_assets']['boilerplate']
    prompt = f"""Write a Management Approach section in fixed format.

Required sections:
1. Program Governance
2. Communication and Reporting
3. Risk and Issue Management
4. Quality Assurance

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Boilerplate:
{json.dumps(boilerplate, ensure_ascii=False)[:3000]}

Constraints:
- Use concise proposal style.
- Do not invent named tools or personnel.
- Use markdown headings.
"""
    model = genai.GenerativeModel('gemini-2.5-pro')
    return model.generate_content(prompt).text.strip()
