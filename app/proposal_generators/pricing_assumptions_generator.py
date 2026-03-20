import json
from typing import Dict

import google.generativeai as genai


def generate_pricing_assumptions(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    classification = assets['classification']
    prompt = f"""Write a concise Pricing Assumptions section.

Required sections:
1. Pricing Basis Assumptions
2. Scope Clarifications
3. Key Unknowns Affecting Price
4. Recommended Next Pricing Step

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Classification:
{json.dumps(classification, ensure_ascii=False)}

Constraints:
- Do not fabricate actual prices.
- Focus on assumptions, labor mix sensitivity, optionality, and clarifications.
"""
    model = genai.GenerativeModel('gemini-2.5-pro')
    return model.generate_content(prompt).text.strip()
