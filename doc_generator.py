import json
import os
from datetime import datetime
from typing import Dict, List, Tuple

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

COMPANY_PROFILE = """TechFocus / Paragon profile:
- Core capabilities: custom software development, AI/ML, data analytics, cloud, cyber, systems engineering, mission support
- Target vehicles: small business and socio-economic set-aside opportunities where technical differentiation matters
- Preferred outputs: concise, executive-friendly, capture-oriented drafting
"""


def _safe_json(text: str) -> Dict:
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:-3].strip()
    elif text.startswith("```"):
        text = text[3:-3].strip()
    return json.loads(text)


def generate_go_docs(opportunity: Dict, ai_score: Dict) -> Dict[str, str]:
    prompt = f"""You are a federal business development writer.

Use the opportunity and company profile below to generate concise INTERNAL-FIRST draft artifacts.

{COMPANY_PROFILE}

Opportunity:
Title: {opportunity.get('title','')}
Agency: {opportunity.get('agency','')}
Subagency: {opportunity.get('subagency','')}
Office: {opportunity.get('office','')}
NAICS: {opportunity.get('naics_code','')}
Set-Aside: {opportunity.get('set_aside','')}
Deadline: {opportunity.get('deadline','')}
URL: {opportunity.get('url','')}
Description: {opportunity.get('description','')[:12000]}

AI score:
Recommendation: {ai_score.get('recommendation','')}
Win Probability: {ai_score.get('win_probability','')}
Reason: {ai_score.get('reason','')}
Risks: {ai_score.get('risks', [])}
Missing Capabilities: {ai_score.get('missing_capabilities', [])}
Suggested Next Step: {ai_score.get('suggested_next_step', '')}

Return EXACTLY valid JSON with keys:
{{
  "sources_sought_draft": "...",
  "capability_summary": "...",
  "teaming_outreach": "...",
  "internal_capture_summary": "..."
}}
"""
    model = genai.GenerativeModel('gemini-2.5-pro')
    response = model.generate_content(prompt)
    return _safe_json(response.text)


def write_generated_docs(base_dir: str, docs: Dict[str, str]) -> List[Tuple[str, str]]:
    os.makedirs(base_dir, exist_ok=True)
    written = []
    for key, value in docs.items():
        filename = f"{key}.md"
        path = os.path.join(base_dir, filename)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(value.strip() + "\n")
        written.append((key, path))
    stamp = os.path.join(base_dir, 'generated_at.txt')
    with open(stamp, 'w', encoding='utf-8') as f:
        f.write(datetime.utcnow().isoformat() + 'Z\n')
    return written
