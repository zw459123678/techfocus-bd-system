import json
from typing import Dict

from app.integrations.ai_client import generate_json, generate_text


def generate_executive_summary(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    classification = assets['classification']
    company_facts = assets.get('selected_company_facts') or assets['capability_assets']['company_facts']
    experience_summary = assets['relevant_experience_summary']
    prompt = f"""Write a concise federal proposal Executive Summary in a fixed structure.

Required sections in this exact order:
1. Mission Alignment
2. Why TechFocus
3. Certifications and Contracting Profile
4. Relevant Experience Snapshot
5. Proposed Value to the Customer

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:5000]}

Classification:
{json.dumps(classification, ensure_ascii=False)}

Company facts:
{json.dumps(company_facts, ensure_ascii=False)}

Relevant experience:
{experience_summary}

Constraints:
- Do not invent facts.
- Keep it concise and proposal-ready.
- Use markdown headings for the 5 required sections.
"""
    return generate_text(prompt)
