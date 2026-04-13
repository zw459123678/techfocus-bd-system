import json
from typing import Dict

from app.integrations.ai_client import generate_text


def generate_capability_statement(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    company_facts = assets.get('selected_company_facts') or assets['capability_assets']['company_facts']
    relevant_experience = assets.get('relevant_experience_summary', '')
    requirements = assets.get('requirements', {}) or {}

    prompt = f"""Write a federal one-pager style capability statement in concise markdown-like plain text.

Required sections and tone:
1. Company Overview
2. Core Capabilities
3. Differentiators
4. Key Contracts & Awards
5. Past Performance Snapshot
6. NAICS / Contracting Details
7. Point of Contact
8. Opportunity Alignment

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Requirements:
{json.dumps(requirements, ensure_ascii=False)[:3000]}

Company facts:
{json.dumps(company_facts, ensure_ascii=False)[:5000]}

Relevant experience summary:
{relevant_experience[:2500]}

Constraints:
- Write like an external-facing capability statement attachment, not an internal memo.
- Use compact, high-signal bullets where appropriate.
- Prefer concrete company facts provided above.
- Do not invent certifications, contract values, IDs, or contacts.
- Keep the total length relatively compact and scannable.
- Make Opportunity Alignment tailored to the opportunity title and stated need.
"""
    return generate_text(prompt)
