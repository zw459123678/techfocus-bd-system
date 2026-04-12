import json
from typing import Dict

from app.integrations.ai_client import generate_json, generate_text


def generate_relevant_experience(assets: Dict) -> str:
    experience_summary = assets['relevant_experience_summary']
    opportunity = assets['normalized_opportunity']
    prompt = f"""Generate a Relevant Experience section for a federal response.

Required structure:
1. Experience Selection Rationale
2. Relevant Experience Items (2-5 items)
3. Relevance to Current Opportunity

Each experience item should use this format:
### <Experience Name>
- Role:
- Domains:
- Why it matters:

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Experience candidates:
{experience_summary}

Constraints:
- Use only provided experience candidates.
- Do not fabricate contract values or roles.
"""
    return generate_text(prompt)
