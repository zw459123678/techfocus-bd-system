import json

import google.generativeai as genai


def score_opportunity(title, description, pdf_text, rule_context=None):
    rule_context = rule_context or {}
    prompt = f"""You are a senior Business Development Manager for an IT Gov Con firm.
Specialties: Custom Software Development, AI, Data Analytics, Cyber, Cloud, Systems Engineering.

Analyze this Gov Opportunity (Title, Summary, SOW). Give a GO, WATCH, or NO-GO recommendation based on whether it matches our combined TechFocus + Paragon capability base.

Available combined strengths include custom software development, AI/ML, data analytics, cloud, cybersecurity, systems engineering, mission support, information technology, workforce development, compliance/GRC, vCISO-style security support, vulnerability assessments, remediation planning, and security program implementation.

Important strategic judgment rule: full-and-open Space Force / space R&D / space test-and-range opportunities under NAICS 541715, especially around Colorado Springs / Schriever / Peterson and dominated by major incumbents like Leidos, Northrop, Raytheon, or Boeing, should generally be treated as NO-GO unless there is a very specific and credible narrow subcontract wedge. If the opportunity appears to require deep space systems engineering, real space test & range experience, or likely TS/SCI + SAP access beyond current TechFocus positioning, do not mark it GO.

Time filter policy:
- Past-due solicitations must not be rated GO.
- Past-due sources sought / RFIs may still be relevant for capture awareness, but should usually be WATCH rather than GO unless there is a compelling reason.
- If rule context marks the record as past due, respect that heavily.

Use WATCH when the opportunity is relevant enough to monitor or review manually, but not yet strong enough for a confident GO.

TITLE: {title}
SUMMARY: {description}
RULE CONTEXT: {json.dumps(rule_context, ensure_ascii=False)}
SOW / REQUIREMENTS (from attached PDF): {pdf_text[:15000]}

Provide EXACTLY this JSON format (no extra text):
{{
  "recommendation": "GO" or "WATCH" or "NO-GO",
  "win_probability": "High" or "Medium" or "Low",
  "reason": "Short 2 sentence explanation",
  "risks": ["Risk 1"],
  "missing_capabilities": ["Missing 1"],
  "suggested_next_step": "One concrete next action"
}}
"""
    try:
        model = genai.GenerativeModel('gemini-2.5-pro')
        response = model.generate_content(prompt)
        raw_text = response.text.strip()
        if raw_text.startswith('```json'):
            raw_text = raw_text[7:-3].strip()
        elif raw_text.startswith('```'):
            raw_text = raw_text[3:-3].strip()
        return json.loads(raw_text)
    except Exception as e:
        print(f'Error calling Gemini: {e}')
        return None
