import json
from typing import Dict

from app.integrations.ai_client import generate_json, generate_text


def generate_past_performance_section(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    experience_summary = assets['relevant_experience_summary']
    prompt = f"""Write a Past Performance section in fixed format.

Required sections:
1. Past Performance Relevance
2. Selected Performance Examples
3. Delivery Credibility for This Requirement

For each selected example, use this format:
### <Project / Experience>
- Relevance:
- Scope similarity:
- Why it supports confidence:

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Relevant experience summary:
{experience_summary}

Constraints:
- Use only the supplied experience material.
- Do not fabricate dollar values, customer names, or performance claims.
"""
    return generate_text(prompt)
