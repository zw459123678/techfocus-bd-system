import json
from typing import Dict

import google.generativeai as genai


def generate_staffing_plan(assets: Dict) -> str:
    opportunity = assets['normalized_opportunity']
    staff_index = assets['capability_assets']['staff_index']
    experience_summary = assets['relevant_experience_summary']
    prompt = f"""Write a staffing / key personnel plan in fixed format.

Required sections:
1. Staffing Intent
2. Key Roles
3. Relevant Internal Talent Signals
4. Surge / Scaling Approach

Opportunity:
{json.dumps(opportunity, ensure_ascii=False)[:4000]}

Staff index summary:
{json.dumps({'staff_count': staff_index.get('staff_count'), 'sample_profiles': staff_index.get('profiles', [])[:5]}, ensure_ascii=False)[:5000]}

Relevant experience summary:
{experience_summary}

Constraints:
- Do not invent committed named personnel unless supported by the inputs.
- Keep it realistic and proposal-ready.
"""
    model = genai.GenerativeModel('gemini-2.5-pro')
    return model.generate_content(prompt).text.strip()
