import json
import warnings

warnings.filterwarnings(
    "ignore",
    message=r".*google\.generativeai.*has ended.*",
    category=FutureWarning,
)
warnings.filterwarnings(
    "ignore",
    message=r".*All support for the `google\.generativeai` package has ended.*",
    category=FutureWarning,
)

from app.integrations.ai_client import generate_json


PROMPT_TEMPLATE = """You are a senior federal BD / capture manager for an IT services GovCon.

Company sweet spot:
- IT services
- custom software development
- AI/ML
- data analytics / data engineering
- cloud / platform engineering
- cybersecurity / compliance / GRC
- systems integration
- mission support and IT support services

Your job is NOT to reward superficial keyword overlap.
Your job is to decide whether the opportunity is actually a good pursuit for an IT services company.

Decision process:
1. First identify the true core work type.
2. Then identify any true hard blockers.
3. Only then assess capability fit and capture value, biasing against false negatives.

Hard blocker guidance:
- Past-due solicitations must not be GO.
- Past-due sources sought / RFIs should normally be WATCH, not GO.
- If the core work is environmental remediation, radiological field work, construction, hardware procurement, product resale, or product-specific maintenance, do NOT treat it as a normal IT services fit just because it mentions data, AI, cyber, reporting, or software.
- If a named platform/product is effectively mandatory (for example UiPath, Medialab, Archibus, Planon, FM:Systems), treat missing platform ecosystem / authorization / past performance as a negative scoring factor, not an automatic NO-GO.
- If the work is implementation, integration, configuration, migration, managed support, or platform support services around a named platform, it can still be a GO if the overall fit is viable.
- Heavy onsite / OCONUS / special regulatory models should strongly reduce pursuit viability.
- Avoid false negatives: when in doubt between WATCH and GO for a legitimate IT/services/integration/support opportunity, prefer GO if the score is otherwise viable.
- If win probability is low, do not recommend GO.

Return only valid JSON in exactly this schema:
{{
  "recommendation": "GO" | "WATCH" | "NO-GO",
  "win_probability": "High" | "Medium" | "Low",
  "reason": "short explanation",
  "risks": ["risk 1", "risk 2"],
  "missing_capabilities": ["gap 1", "gap 2"],
  "suggested_next_step": "one concrete next step",
  "core_work_type": "short label",
  "is_true_it_opportunity": true,
  "platform_dependency": "none | adjacent | mandatory_named_platform",
  "mandatory_blockers": ["blocker 1", "blocker 2"]
}}

TITLE: {title}
SUMMARY: {description}
RULE CONTEXT: {rule_context}
SOW / REQUIREMENTS (from attached PDF): {pdf_text}
"""


def _normalize_response(payload):
    if not payload:
        return None
    payload.setdefault('core_work_type', '')
    payload.setdefault('is_true_it_opportunity', True)
    payload.setdefault('platform_dependency', 'none')
    payload.setdefault('mandatory_blockers', [])
    payload.setdefault('risks', [])
    payload.setdefault('missing_capabilities', [])
    payload.setdefault('reason', '')
    payload.setdefault('suggested_next_step', '')
    payload.setdefault('recommendation', 'NO-GO')
    payload.setdefault('win_probability', 'Low')
    return payload


def score_opportunity(title, description, pdf_text, rule_context=None):
    rule_context = rule_context or {}
    prompt = PROMPT_TEMPLATE.format(
        title=title,
        description=description,
        rule_context=json.dumps(rule_context, ensure_ascii=False),
        pdf_text=(pdf_text or '')[:15000],
    )
    try:
        return _normalize_response(generate_json(prompt))
    except Exception as e:
        print(f'Error calling configured AI provider: {e}')
        return None
