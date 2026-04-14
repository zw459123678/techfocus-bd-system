import json
import re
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

from app.common.type_models.rules import (
    AIScoreResult,
    ensure_hard_rule_evaluation_result,
    ensure_rule_evaluation_result,
)
from app.common.type_models.serialization import to_serializable
from app.integrations.ai_client import generate_json


HIGH_FIT_TERMS = [
    'cmmc',
    'c3pao',
    'rmf',
    'zero trust',
    'penetration testing',
    'security operations center',
    'soc',
    'disa',
    'intelligence community',
    'predictive analytics',
    'analytics',
    'intelligence',
    'targeting',
    'cloud migration',
    'data governance',
    'devsecops',
    'technology transformation',
    'digital transformation',
    'digital modernization',
    'modernization',
    'next generation',
    'transformation program',
    'technology transformation next generation',
    'enterprise it',
    'hrsm',
    'human resource service management',
    'solution',
    'platform',
    'analytics',
    'software',
    'automation',
    'data platform',
    'data management',
]

HIGH_VALUE_SECURE_TERMS = [
    'cmmc', 'c3pao', 'rmf', 'zero trust', 'penetration testing', 'security operations center',
    'top secret', 'ts/sci', 'disa', 'intelligence community', 'targeting', 'killchain',
    'predictive analytics', 'analytics', 'analytic', 'intelligence', 'information assurance', 'assured cloud',
]

NEGATIVE_NON_IT_TERMS = [
    'fuel support',
    'petroleum',
    'base operations support',
    'elevator',
    'patient lift',
    'construction',
    'janitorial',
    'office rental',
    'coworking space',
    'real estate',
    'lease',
    'leasing',
    'rental',
    'commercial displays',
    'cables',
    'clerical',
    'administrative staffing',
    'eeo support',
    'hvac',
    'plumbing',
    'roofing',
    'facility renovation',
    'radiological',
    'medical supplies',
    'hardware procurement',
    'equipment purchase',
    'camera installation',
    'access control installation',
]

NAMED_PLATFORM_TERMS = [
    'uipath', 'medialab', 'archibus', 'planon', 'fm:systems', 'servicenow', 'salesforce', 'oracle', 'workday'
]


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
- Past-due sources sought / RFIs should normally be NO-GO, not GO.
- For high-value early capture notices (sources sought, RFI, BAA, ARA, white-paper style solicitations) in AI/data/cyber/advanced software, incomplete information is NOT by itself a hard blocker. In those cases, prefer GO with Low probability plus a next step to obtain the full package and shape capture.
- If the core work is environmental remediation, radiological field work, construction, hardware procurement, product resale, or product-specific maintenance, do NOT treat it as a normal IT services fit just because it mentions data, AI, cyber, reporting, or software.
- If a named platform/product is effectively mandatory (for example UiPath, Medialab, Archibus, Planon, FM:Systems), treat missing platform ecosystem / authorization / past performance as a negative scoring factor, not an automatic NO-GO.
- If the work is implementation, integration, configuration, migration, managed support, or platform support services around a named platform, it can still be a GO if the overall fit is viable.
- Heavy onsite / OCONUS / special regulatory models should strongly reduce pursuit viability.
- Avoid ambiguous middle-ground outputs. If it is not clearly GO, return NO-GO.
- If win probability is low, do not recommend GO.

Return only valid JSON in exactly this schema:
{{
  "recommendation": "GO" | "NO-GO",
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


INSUFFICIENT_INFO_TERMS = [
    'insufficient information',
    'incomplete solicitation information',
    'truncated content',
    'minimal information',
    'vague scope',
    'cannot assess',
    'unable to assess',
    'no substantive sow',
    'no sow',
    'no requirements provided',
    'no sow or requirements provided',
    'lack of requirements',
    'lacks detailed requirements',
    'without complete requirements',
]

EARLY_CAPTURE_NOTICE_TYPES = {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'proposers_day', 'cso', 'ota', 'open_call', 'baa', 'ara'}
WHITE_PAPER_TERMS = ['white paper', 'baa', 'ara', 'broad agency announcement', 'agency research announcement', 'commercial solutions opening', 'cso']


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
    return AIScoreResult(
        recommendation=payload['recommendation'],
        win_probability=payload['win_probability'],
        reason=payload['reason'],
        risks=list(payload['risks']),
        missing_capabilities=list(payload['missing_capabilities']),
        suggested_next_step=payload['suggested_next_step'],
        core_work_type=payload['core_work_type'],
        is_true_it_opportunity=bool(payload['is_true_it_opportunity']),
        platform_dependency=payload['platform_dependency'],
        mandatory_blockers=list(payload['mandatory_blockers']),
    )


def _text_has_term(text: str, term: str) -> bool:
    normalized = (term or '').strip().lower()
    if not normalized:
        return False
    if ' ' not in normalized and re.fullmatch(r'[\w:/.-]+', normalized):
        pattern = r'(?<!\w)' + re.escape(normalized) + r'(?!\w)'
        return re.search(pattern, text) is not None
    return normalized in text


def _match_terms(text: str, terms) -> list:
    return [term for term in terms if _text_has_term(text, term)]


def _is_incomplete_info_no_go(payload: dict) -> bool:
    recommendation = str(payload.get('recommendation', '') or '').upper().strip()
    if recommendation != 'NO-GO':
        return False

    hay = ' '.join([
        str(payload.get('reason', '') or ''),
        ' '.join(str(x) for x in (payload.get('risks') or [])),
        ' '.join(str(x) for x in (payload.get('mandatory_blockers') or [])),
    ]).lower()
    return bool(_match_terms(hay, INSUFFICIENT_INFO_TERMS))


def _apply_capture_guardrails(payload, title, description, pdf_text, rule_context=None):
    payload = dict(payload or {})
    raw_rule_context = to_serializable(rule_context) or {}
    rule_eval = ensure_rule_evaluation_result(raw_rule_context)
    hard_eval = ensure_hard_rule_evaluation_result(raw_rule_context)
    requirements = dict(raw_rule_context.get('requirements', {}) or {})

    if not payload or not _is_incomplete_info_no_go(payload):
        return payload
    if rule_eval.is_past_due:
        return payload
    if str(hard_eval.hard_disposition or '').upper().strip() == 'NO_GO':
        return payload

    notice_type = str(rule_eval.notice_type or '').lower()
    response_type = str(requirements.get('response_type', '') or '').lower()
    text = ' '.join([
        (title or '').lower(),
        (description or '').lower(),
        (pdf_text or '').lower(),
        response_type,
        ' '.join(str(x).lower() for x in (rule_eval.matched_keywords or [])),
    ])
    high_fit_capture_signal = bool(_match_terms(text, HIGH_FIT_TERMS))
    secure_or_advanced_signal = bool(_match_terms(text, HIGH_VALUE_SECURE_TERMS))
    white_paper_signal = bool(_match_terms(text, WHITE_PAPER_TERMS))
    early_capture_signal = notice_type in EARLY_CAPTURE_NOTICE_TYPES or white_paper_signal

    if not early_capture_signal:
        return payload
    if not (high_fit_capture_signal or secure_or_advanced_signal):
        return payload

    payload['recommendation'] = 'GO'
    payload['win_probability'] = 'Low'
    payload['is_true_it_opportunity'] = True
    payload['reason'] = (
        'High-value early capture IT/cyber/AI signal is present. '
        'Available notice details are incomplete, but that should drive a cautious GO capture decision rather than an automatic NO-GO.'
    )
    payload['suggested_next_step'] = (
        'Obtain the full solicitation package or briefing materials, validate scope and eligibility, and prepare a focused capture response.'
    )
    payload['mandatory_blockers'] = [
        blocker for blocker in (payload.get('mandatory_blockers') or [])
        if not _match_terms(str(blocker).lower(), INSUFFICIENT_INFO_TERMS)
    ]
    risks = list(payload.get('risks') or [])
    risks.append('Incomplete information still requires manual document review before bid/no-bid commitment')
    payload['risks'] = sorted(set(risks))
    if not payload.get('core_work_type') or 'unknown' in str(payload.get('core_work_type', '')).lower():
        payload['core_work_type'] = 'early_capture_it_services'
    return payload


def _fallback_score(title, description, pdf_text, rule_context=None):
    raw_rule_context = to_serializable(rule_context) or {}
    rule_context = ensure_rule_evaluation_result(raw_rule_context)
    hard_context = ensure_hard_rule_evaluation_result(raw_rule_context)
    title_text = (title or '').lower()
    description_text = (description or '').lower()
    pdf_text_lower = (pdf_text or '').lower()
    text = ' '.join([title_text, description_text, pdf_text_lower]).lower()
    matched_keywords = rule_context.matched_keywords or []
    notice_type = str(rule_context.notice_type or '').lower()
    past_due = rule_context.is_past_due
    hard_disposition = str(hard_context.hard_disposition or '').upper().strip()

    has_high_fit = bool(_match_terms(text, HIGH_FIT_TERMS))
    has_high_fit_title = bool(_match_terms(title_text, HIGH_FIT_TERMS))
    hard_no_go = hard_disposition == 'NO_GO'
    past_due_solicitation = past_due and notice_type == 'solicitation'
    negative_non_it_hits = _match_terms(text, NEGATIVE_NON_IT_TERMS)
    has_non_it = bool(negative_non_it_hits)
    has_named_platform = bool(_match_terms(text, NAMED_PLATFORM_TERMS))
    strong_it_primary_scope = sum(1 for term in [
        'it support services',
        'technology transformation',
        'cloud applications',
        'custom development',
        'data services',
        'cybersecurity',
        'zero trust',
        'systems/software engineering',
        'software engineering',
        'operations & maintenance',
        'development, modernization, and enhancement',
        'integration and deployment',
        'end user support',
        'network support',
        'service desk',
    ] if term in text) >= 3

    recommendation = 'NO-GO'
    win_probability = 'Low'
    reason_bits = []
    risks = []
    missing_capabilities = []
    suggested_next_step = 'Review attachments and validate fit manually before outreach.'
    core_work_type = 'it_services_capture'
    is_true_it_opportunity = True
    platform_dependency = 'none'
    mandatory_blockers = []

    if hard_no_go or past_due_solicitation:
        recommendation = 'NO-GO'
        win_probability = 'Low'
        if hard_no_go:
            reason_bits.append('Rule context indicates a hard blocker.')
            mandatory_blockers.append('rule-context blocker')
        else:
            reason_bits.append('Opportunity is a past-due solicitation.')
            mandatory_blockers.append('past-due solicitation')
    elif has_non_it and not strong_it_primary_scope:
        recommendation = 'NO-GO'
        win_probability = 'Low'
        is_true_it_opportunity = False
        core_work_type = 'non_it_or_field_work'
        reason_bits.append('Fallback scoring detected likely non-core field/construction/hardware work.')
        risks.append('Core work appears outside primary IT services sweet spot')
    elif has_non_it and strong_it_primary_scope:
        recommendation = 'NO-GO'
        win_probability = 'Low'
        core_work_type = 'mixed_scope_it_services'
        reason_bits.append('Fallback scoring detected some non-IT support elements, but the primary scope is still strong IT transformation / enterprise support work.')
        risks.append('Scope includes mixed support elements; review for incidental non-IT work')
        suggested_next_step = 'Review the PWS to confirm the primary labor mix is still centered on enterprise IT transformation and support services.'
    elif (has_high_fit or has_high_fit_title) and notice_type in {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'baa', 'ara'}:
        recommendation = 'GO'
        win_probability = 'Low'
        core_work_type = 'early_capture_it_transformation'
        reason_bits.append('Fallback scoring detected a high-fit early capture IT transformation / platform / solution signal.')
        risks.append('AI provider unavailable; fallback decision is conservative')
        risks.append('Early-stage capture with limited certainty')
        suggested_next_step = 'Review the notice and attachments, then prepare a short capture response or capability brief.'
    elif (has_high_fit or has_high_fit_title) and notice_type == 'solicitation' and bool(_match_terms(text, HIGH_VALUE_SECURE_TERMS)):
        recommendation = 'GO'
        win_probability = 'Low'
        core_work_type = 'secure_advanced_it_services'
        reason_bits.append('Fallback scoring detected a high-value secure cyber / analytics / advanced software solicitation aligned to TechFocus and Paragon strengths.')
        risks.append('AI provider unavailable; fallback decision is conservative')
        suggested_next_step = 'Review the solicitation and attachments, then prepare a focused technical response and capture plan.'
    elif has_high_fit_title and notice_type in {'baa', 'ara', 'open_call', 'cso', 'ota'}:
        recommendation = 'GO'
        win_probability = 'Low'
        core_work_type = 'early_capture_research_call'
        reason_bits.append('Fallback scoring detected a high-fit title signal on an early research or white-paper style notice.')
        risks.append('AI provider unavailable; title-driven fallback remains conservative')
        risks.append('Manual review of full notice package is still required')
        suggested_next_step = 'Review the full notice and any attachment package, then prepare a focused capture response or white paper decision.'
    elif has_high_fit_title:
        recommendation = 'NO-GO'
        win_probability = 'Low'
        core_work_type = 'high_fit_title_signal_review'
        reason_bits.append('Fallback scoring detected a strong transformation / modernization signal in the title, so it should remain reviewable even without full AI scoring.')
        risks.append('AI provider unavailable; title-driven fallback kept this from being auto-rejected')
        suggested_next_step = 'Manually review the notice details and attachments to confirm whether this should be upgraded to GO capture.'
    elif matched_keywords or notice_type in {'sources_sought', 'rfi'}:
        recommendation = 'NO-GO'
        win_probability = 'Low'
        core_work_type = 'early_signal_review'
        reason_bits.append('Fallback scoring found some capture signals, but not enough confidence for GO.')
        risks.append('AI provider unavailable; deeper qualification still needed')
    else:
        recommendation = 'NO-GO'
        win_probability = 'Low'
        reason_bits.append('Fallback scoring did not find enough evidence of a strong IT-services fit.')

    if has_named_platform:
        platform_dependency = 'mandatory_named_platform'
        missing_capabilities.append('Named platform ecosystem / authorization may be required')
        risks.append('Platform-specific delivery risk')

    return _normalize_response({
        'recommendation': recommendation,
        'win_probability': win_probability,
        'reason': ' '.join(reason_bits).strip() or 'Fallback scoring applied because the primary AI provider was unavailable.',
        'risks': sorted(set(risks)),
        'missing_capabilities': sorted(set(missing_capabilities)),
        'suggested_next_step': suggested_next_step,
        'core_work_type': core_work_type,
        'is_true_it_opportunity': is_true_it_opportunity,
        'platform_dependency': platform_dependency,
        'mandatory_blockers': sorted(set(mandatory_blockers)),
    })


def score_opportunity(title, description, pdf_text, rule_context=None):
    rule_context = rule_context or {}
    prompt = PROMPT_TEMPLATE.format(
        title=title,
        description=description,
        rule_context=json.dumps(to_serializable(rule_context), ensure_ascii=False),
        pdf_text=(pdf_text or '')[:15000],
    )
    try:
        payload = generate_json(prompt)
        payload = _apply_capture_guardrails(payload, title, description, pdf_text, rule_context)
        return _normalize_response(payload)
    except Exception as e:
        print(f'Error calling configured AI provider: {e}')
        fallback = _fallback_score(title, description, pdf_text, rule_context)
        print(f'Using local fallback scoring for: {title}')
        return fallback
