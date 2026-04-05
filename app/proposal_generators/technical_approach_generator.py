import json
from typing import Dict

from app.integrations.ai_client import generate_json, generate_text


def generate_technical_approach(assets: Dict, concise: bool = False) -> str:
    opportunity = assets['normalized_opportunity']
    requirements = assets['requirements']
    boilerplate = assets['capability_assets']['boilerplate']
    mode = 'concise technical response' if concise else 'full technical approach'
    prompt = f"""Write a {mode} for a federal opportunity.

Required structure:
1. Technical Understanding
2. Approach by Requirement Map
3. Delivery Method
4. Differentiators
5. Risks and Mitigations

For the requirement map section, use repeated bullets in this format:
- Requirement:
- Approach:
- Differentiator:

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:5000]}

Requirements:
{json.dumps(requirements, ensure_ascii=False)[:5000]}

Useful boilerplate:
{json.dumps(boilerplate, ensure_ascii=False)[:3000]}

Constraints:
- Do not invent unavailable tools, staff, or certifications.
- Keep requirement mapping concrete.
- Use markdown headings.
"""
    return generate_text(prompt)
