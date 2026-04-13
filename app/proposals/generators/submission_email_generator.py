import json
from typing import Dict

from app.integrations.ai_client import generate_json, generate_text


def generate_submission_email(assets: Dict, document_list) -> str:
    opportunity = assets['normalized_opportunity']
    company_facts = assets.get('selected_company_facts') or assets['capability_assets']['company_facts']
    prompt = f"""Write a federal submission email.

Required format:
Subject: Response to [Solicitation Number] – TechFocus LLC

Body should include:
- greeting
- short company intro
- short response statement
- Included: bullet list
- polite close
- signer block

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Company facts:
{json.dumps(company_facts, ensure_ascii=False)}

Included documents:
{json.dumps(document_list, ensure_ascii=False)}

Constraints:
- Keep the email concise.
- Do not fabricate names beyond provided company facts.
"""
    return generate_text(prompt)
