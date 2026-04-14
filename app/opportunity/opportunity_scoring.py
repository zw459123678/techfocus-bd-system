from typing import Any, Dict

from app.common.type_models.rules import RuleEvaluationResult
from app.rules.rule_engine import load_rules
from app.knowledge.past_performance_router import select_relevant_experience


CAPABILITY_KEYWORDS = {
    'ai': ['ai', 'machine learning', 'ml', 'artificial intelligence'],
    'cyber': ['cyber', 'cybersecurity', 'zero trust', 'grc', 'compliance', 'vulnerability'],
    'data': ['data analytics', 'data engineering', 'data platform', 'data management', 'etl'],
    'cloud': ['cloud', 'aws', 'azure', 'hosting'],
    'systems_integration': ['systems integration', 'integration', 'enterprise it', 'platform engineering', 'devsecops'],
    'mission_software': ['software development', 'application development', 'mission software', 'digital modernization'],
}

HIGH_FIT_FALLBACK_MARKERS = [
    'fallback scoring detected a high-fit early capture',
    'strong transformation / modernization signal in the title',
]

SERVICES_TERMS = ['service', 'services', 'support', 'engineering', 'operations', 'management', 'integration', 'analytics', 'development', 'idiq', 'task order']
NEGATIVE_CONTRACT_TERMS = ['brand name', 'cots', 'license', 'licensing', 'subscription', 'renewal', 'hardware', 'equipment', 'supply']
HIGH_COMPETITION_TERMS = ['multiple award contract', 'mac', 'seaport', 'gwac', 'stratus', 'enterprise']
FULL_AND_OPEN_TERMS = ['full and open', 'unrestricted']
LOWER_COMPETITION_TERMS = ['8(a)', 'wosb', 'edwosb', 'small business', 'set-aside', 'sources sought', 'rfi', 'industry day']
AGENCY_FAMILIARITY = {
    'intelligence community': 15,
    'disa': 15,
    'nsa': 15,
    'navy': 15,
    'marine corps': 14,
    'dod': 13,
    'air force': 11,
    'army': 10,
    'va': 9,
    'dhs': 9,
    'cisa': 9,
    'federal civilian': 8,
    'justice': 8,
    'cdc': 7,
    'hhs': 7,
    'nasa': 6,
}

CYBER_TERMS = ['cyber', 'cybersecurity', 'zero trust', 'rmf', 'ato', 'cmmc', 'security']
HIGH_SECURITY_TERMS = ['cmmc', 'c3pao', 'rmf', 'zero trust', 'penetration testing', 'soc', 'security operations center']
HIGH_CLEARANCE_TERMS = ['top secret', 'ts/sci', 'secret']
AI_DATA_TERMS = [
    'artificial intelligence',
    'machine learning',
    'predictive analytics',
    'analytics',
    'analytic',
    'automation',
    'devsecops',
    'data governance',
    'cloud migration',
    'intelligence',
    'targeting',
    'software development',
    'application development',
]
COLORADO_TERMS = ['colorado', 'denver', 'boulder', 'longmont', 'arvada']
REMOTE_TERMS = ['remote', 'hybrid', 'telework']
OCONUS_TERMS = ['oconus', 'outside the continental united states', 'sofa', 'germany', 'japan', 'korea', 'kuwait', 'qatar']
SECRET_TERMS = ['secret', 'classified']
HEALTHCARE_TERMS = ['hipaa', 'phi', 'ehr', 'emr', 'patient', 'clinical']
SAP_BI_TERMS = ['sap erp', 'sap bw', 'sap bi', 'bobj', 'web intelligence', 'businessobjects']
RESTRICTED_VEHICLE_TERMS = ['seaport', 'stratus', 'cio-sp', 'eis', 'oasis', 'alliant', 'restricted pool', 'bpa holder']
GSA_VEHICLE_TERMS = ['gsa mas', '54151s', 'schedule 70']


def _lower(value: Any) -> str:
    if value is None:
        return ''
    if isinstance(value, list):
        return ' '.join(_lower(v) for v in value)
    if isinstance(value, dict):
        return ' '.join(_lower(v) for v in value.values())
    return str(value).lower().strip()


def _contains_any(text: str, terms) -> bool:
    return any(term in text for term in terms)


def _count_capability_hits(text: str) -> int:
    hits = 0
    for terms in CAPABILITY_KEYWORDS.values():
        if _contains_any(text, terms):
            hits += 1
    return hits


def score_opportunity_dimensions(record: Dict[str, Any], rule_eval: RuleEvaluationResult, ai_score: Dict[str, Any] = None, requirements: Dict[str, Any] = None) -> Dict[str, Any]:
    ai_score = ai_score or {}
    requirements = requirements or {}
    rules = load_rules()
    weights = rules.get('dimension_weights', {})
    win_policy = rules.get('win_probability_policy', {})
    capability_max = int(weights.get('capability_fit', 25))
    accessibility_max = int(weights.get('accessibility', 20))
    agency_fit_max = int(weights.get('agency_fit', 15))
    competition_max = int(weights.get('competition_risk', 10))
    timing_max = int(weights.get('timing_actionability', 10))
    contract_type_max = int(weights.get('contract_type_fit', 10))
    strategic_max = int(weights.get('strategic_value', 10))
    title = _lower(record.get('title'))
    desc = _lower(record.get('description')) or _lower((record.get('descriptions') or [{}])[0].get('content'))
    agency = _lower(rule_eval.agency or record.get('department'))
    set_aside = _lower(rule_eval.set_aside or record.get('setAside') or record.get('typeOfSetAside'))
    contract_type = _lower(record.get('type') or record.get('noticeType'))
    requirement_lines_text = ' '.join(str(x) for x in (requirements.get('requirement_lines') or [])[:20])
    capability_keywords_text = ' '.join(str(x) for x in (requirements.get('capability_keywords') or []))
    clearance_required = str(requirements.get('clearance_required', '') or '').lower()
    response_type = str(requirements.get('response_type', '') or '').lower()
    text = ' '.join([title, desc, agency, set_aside, contract_type, requirement_lines_text.lower(), capability_keywords_text.lower(), clearance_required, response_type])
    notice_type = rule_eval.notice_type or 'other'
    matched_keywords = rule_eval.matched_keywords or []
    excluded_keywords = rule_eval.excluded_keywords or []
    is_true_it_opportunity = ai_score.get('is_true_it_opportunity', True)
    platform_dependency = _lower(ai_score.get('platform_dependency'))
    mandatory_blockers = ai_score.get('mandatory_blockers', []) or []
    ai_reason = _lower(ai_score.get('reason'))
    high_fit_fallback_signal = any(marker in ai_reason for marker in HIGH_FIT_FALLBACK_MARKERS)

    capability_hits = max(_count_capability_hits(text), min(6, len(matched_keywords)))
    capability_fit = min(capability_max, capability_hits * max(1, capability_max // 6) + (1 if 'software' in text or 'it' in text else 0))
    if not is_true_it_opportunity:
        capability_fit = min(capability_fit, max(2, capability_max // 4))

    accessibility = max(1, accessibility_max // 3)
    if _contains_any(set_aside, ['8(a)', 'wosb', 'edwosb']):
        accessibility = accessibility_max
    elif _contains_any(set_aside, ['small business', 'set-aside']):
        accessibility = max(1, accessibility_max - 3)
    elif notice_type in {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'baa', 'ara'}:
        accessibility = max(1, accessibility_max - 6)
    elif _contains_any(text, ['restricted pool', 'restricted', 'bpa holder']):
        accessibility = max(1, accessibility_max // 2)

    agency_fit = max(1, agency_fit_max // 3)
    for term, points in AGENCY_FAMILIARITY.items():
        scaled_points = max(1, round((points / 15) * agency_fit_max))
        if term in agency or term in text:
            agency_fit = max(agency_fit, scaled_points)

    competition_risk = max(1, competition_max - 2)
    if _contains_any(text, HIGH_COMPETITION_TERMS):
        competition_risk = max(0, competition_max - 7)
    elif _contains_any(text, FULL_AND_OPEN_TERMS):
        competition_risk = max(0, competition_risk - 3)
    elif _contains_any(text, LOWER_COMPETITION_TERMS):
        competition_risk = max(1, competition_max - 2)
    if excluded_keywords:
        competition_risk = max(0, competition_risk - 2)

    timing_actionability = max(1, timing_max - 3)
    if rule_eval.is_past_due:
        if notice_type == 'solicitation':
            timing_actionability = 0
        elif notice_type in {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'baa', 'ara'}:
            timing_actionability = max(1, timing_max // 3)
        else:
            timing_actionability = max(1, timing_max // 4)
    elif rule_eval.deadline_date:
        timing_actionability = max(1, timing_max - 1)

    contract_type_fit = max(1, contract_type_max // 2)
    service_like_platform_work = _contains_any(text, ['implementation', 'integration', 'support', 'services'])
    if _contains_any(text, SERVICES_TERMS):
        contract_type_fit = max(1, contract_type_max - 1)
    if _contains_any(text, NEGATIVE_CONTRACT_TERMS):
        contract_type_fit -= max(2, contract_type_max // 3)
    if 'idiq' in text or 'task order' in text:
        contract_type_fit = contract_type_max
    if platform_dependency == 'mandatory_named_platform':
        contract_type_fit -= max(2, contract_type_max // 3)
    if service_like_platform_work:
        contract_type_fit = max(contract_type_fit, max(1, contract_type_max // 2))
    contract_type_fit = max(0, min(contract_type_max, contract_type_fit))

    strategic_value = max(1, strategic_max // 2)
    if notice_type in {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'baa', 'ara'}:
        strategic_value += max(1, strategic_max // 5)
    if agency_fit <= max(1, agency_fit_max // 2):
        strategic_value += max(1, strategic_max // 5)
    if _contains_any(text, ['idiq', 'vehicle', 'enterprise', 'account', 'platform']):
        strategic_value += max(1, strategic_max // 5)
    strategic_value = min(strategic_max, strategic_value)
    if not is_true_it_opportunity:
        strategic_value = min(strategic_value, max(2, strategic_max // 2))

    experience_items = select_relevant_experience({
        'title': record.get('title', ''),
        'description': desc,
        'agency': rule_eval.agency or record.get('department') or '',
    }, requirements, top_n=3)
    best_experience_score = max([item.get('score', 0) for item in experience_items] or [0])
    past_performance_match = min(1.0, best_experience_score / 6.0)

    compliance_feasibility = 0.8
    if any(token in clearance_required for token in ['top secret', 'ts/sci', 'sap']):
        compliance_feasibility = 0.2
    elif 'secret' in clearance_required:
        compliance_feasibility = 0.45
    elif 'public trust' in clearance_required:
        compliance_feasibility = 0.75
    if mandatory_blockers:
        compliance_feasibility = min(compliance_feasibility, 0.25)

    if not is_true_it_opportunity:
        capability_fit = max(0, capability_fit - max(6, capability_max // 3))
        strategic_value = max(0, strategic_value - max(3, strategic_max // 3))
    if platform_dependency == 'mandatory_named_platform':
        competition_risk = max(0, competition_risk - 2)
        strategic_value = max(0, strategic_value - 2)
    if mandatory_blockers:
        blocker_penalty = min(12, 4 * len(mandatory_blockers))
        capability_fit = max(0, capability_fit - blocker_penalty)
        competition_risk = max(0, competition_risk - min(4, len(mandatory_blockers) * 2))

    if high_fit_fallback_signal and notice_type in {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'baa', 'ara'}:
        capability_fit = max(capability_fit, max(5, capability_max // 3))
        contract_type_fit = max(contract_type_fit, max(5, contract_type_max // 2))
        strategic_value = max(strategic_value, max(7, strategic_max - 1))
        timing_actionability = max(timing_actionability, max(5, timing_max // 2))
        accessibility = max(accessibility, max(6, accessibility_max // 3))

    total_score = capability_fit + accessibility + agency_fit + competition_risk + timing_actionability + contract_type_fit + strategic_value

    if total_score >= int(win_policy.get('high_min_total_score', 85)):
        win_probability = 'High'
        win_probability_value = float(win_policy.get('high_value', 0.75))
    elif total_score >= int(win_policy.get('medium_min_total_score', 65)):
        win_probability = 'Medium'
        win_probability_value = float(win_policy.get('medium_value', 0.5))
    else:
        win_probability = 'Low'
        win_probability_value = float(win_policy.get('low_value', 0.25))

    if high_fit_fallback_signal and notice_type in {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'baa', 'ara'}:
        win_probability = 'Low'
        win_probability_value = max(win_probability_value, float(win_policy.get('low_value', 0.25)))

    if not is_true_it_opportunity:
        win_probability = 'Low'
        win_probability_value = min(win_probability_value, float(win_policy.get('low_value', 0.25)))
    elif platform_dependency == 'mandatory_named_platform' or mandatory_blockers:
        if win_probability == 'High':
            win_probability = 'Medium'
            win_probability_value = min(win_probability_value, float(win_policy.get('medium_value', 0.5)))
        else:
            win_probability = 'Low'
            win_probability_value = min(win_probability_value, float(win_policy.get('low_value', 0.25)))

    onsite_percent = int(requirements.get('onsite_percent', 0) or 0)
    has_preferred_set_aside = _contains_any(set_aside, ['8(a)', 'wosb', 'edwosb', 'small business', 'set-aside'])
    has_gsa_vehicle_signal = _contains_any(text, GSA_VEHICLE_TERMS)
    has_core_stack_signal = capability_hits >= 2 or len(matched_keywords) >= 2 or high_fit_fallback_signal
    has_paragon_dod_cyber_signal = (
        _contains_any(agency, ['dod', 'army', 'navy', 'air force', 'marine', 'space force'])
        and _contains_any(text, CYBER_TERMS)
    )
    paragon_high_clearance_signal = (
        _contains_any(agency + ' ' + text, ['dod', 'army', 'navy', 'air force', 'marine', 'space force', 'disa', 'intelligence community', 'nsa'])
        and (_contains_any(text, HIGH_SECURITY_TERMS) or _contains_any(text, AI_DATA_TERMS) or _contains_any(text, CYBER_TERMS))
        and _contains_any(clearance_required + ' ' + text, HIGH_CLEARANCE_TERMS)
    )
    ai_data_priority_signal = _contains_any(text, AI_DATA_TERMS)
    white_paper_signal = 'white paper' in response_type or 'white paper' in text or 'do not submit a formal proposal' in text or 'baa' in text or 'ara' in text

    if ai_data_priority_signal:
        capability_fit = min(capability_max, capability_fit + 2)
        strategic_value = min(strategic_max, strategic_value + 2)
    if paragon_high_clearance_signal:
        agency_fit = min(agency_fit_max, agency_fit + 2)
        strategic_value = min(strategic_max, strategic_value + 2)
    staffing_feasible = (
        onsite_percent < 70
        and not _contains_any(text, OCONUS_TERMS)
        and platform_dependency != 'mandatory_named_platform'
        and not mandatory_blockers
        and (not _contains_any(clearance_required, ['top secret', 'ts/sci']) or paragon_high_clearance_signal)
    )
    remote_or_colorado_signal = (
        _contains_any(text, REMOTE_TERMS)
        or _contains_any(text, COLORADO_TERMS)
        or (onsite_percent <= 25 and not _contains_any(text, OCONUS_TERMS))
    )
    past_performance_signal = past_performance_match >= 0.45
    no_strong_incumbent_signal = str(requirements.get('incumbent_risk', '') or '').lower() != 'high'

    reference_alignment_score = 0
    reference_signal_hits = []
    if has_gsa_vehicle_signal:
        reference_alignment_score += 3
        reference_signal_hits.append('vehicle_gsa_mas')
    if has_preferred_set_aside:
        reference_alignment_score += 2
        reference_signal_hits.append('set_aside_wosb_8a')
    if notice_type in {'sources_sought', 'rfi', 'market_research', 'draft_rfp', 'industry_day', 'baa', 'ara'} and (has_core_stack_signal or ai_data_priority_signal):
        reference_alignment_score += 2
        reference_signal_hits.append('early_capture_it_signal')
    if has_core_stack_signal:
        reference_alignment_score += 2
        reference_signal_hits.append('core_stack_match')
    if staffing_feasible:
        reference_alignment_score += 2
        reference_signal_hits.append('staff_without_new_hiring')
    if has_paragon_dod_cyber_signal:
        reference_alignment_score += 2
        reference_signal_hits.append('paragon_adds_dod_cyber')
    if paragon_high_clearance_signal:
        reference_alignment_score += 3
        reference_signal_hits.append('paragon_high_clearance_cyber')
    if ai_data_priority_signal:
        reference_alignment_score += 2
        reference_signal_hits.append('ai_data_software_priority')
    if white_paper_signal:
        reference_alignment_score += 2
        reference_signal_hits.append('white_paper_capture_signal')
    if past_performance_signal:
        reference_alignment_score += 1
        reference_signal_hits.append('past_performance_available')
    if no_strong_incumbent_signal:
        reference_alignment_score += 1
        reference_signal_hits.append('no_strong_incumbent')
    if remote_or_colorado_signal:
        reference_alignment_score += 1
        reference_signal_hits.append('remote_or_co_staffing')

    reference_conditional_flags = []
    if 'secret' in clearance_required and not any(term in clearance_required for term in ['top secret', 'ts/sci']):
        reference_conditional_flags.append('conditional_secret_classified')
    if _contains_any(text, HEALTHCARE_TERMS):
        reference_conditional_flags.append('conditional_healthcare_hipaa')
    if _contains_any(text, OCONUS_TERMS):
        reference_conditional_flags.append('conditional_oconus')
    if _contains_any(text, SAP_BI_TERMS):
        reference_conditional_flags.append('conditional_sap_bi')
    if (
        _contains_any(text, RESTRICTED_VEHICLE_TERMS)
        or (_contains_any(text, ['multiple award', 'enterprise', 'idiq']) and not has_preferred_set_aside)
    ):
        reference_conditional_flags.append('conditional_large_prime_over_50m')

    return {
        'capability_fit': capability_fit,
        'accessibility': accessibility,
        'agency_fit': agency_fit,
        'competition_risk': competition_risk,
        'timing_actionability': timing_actionability,
        'contract_type_fit': contract_type_fit,
        'strategic_value': strategic_value,
        'compliance_feasibility': compliance_feasibility,
        'past_performance_match': past_performance_match,
        'total_score': total_score,
        'win_probability': ai_score.get('win_probability') or win_probability,
        'win_probability_value': win_probability_value,
        'model_version': 'bd_100_v2',
        'reference_alignment_score': reference_alignment_score,
        'reference_signal_hits': reference_signal_hits,
        'reference_conditional_flags': reference_conditional_flags,
        'response_type': response_type,
        'white_paper_signal': white_paper_signal,
        'preferred_set_aside_signal': has_preferred_set_aside,
        'past_performance_signal': past_performance_signal,
        'staffing_feasible': staffing_feasible,
        'paragon_dod_cyber_signal': has_paragon_dod_cyber_signal,
        'paragon_high_clearance_signal': paragon_high_clearance_signal,
        'ai_data_priority_signal': ai_data_priority_signal,
        'remote_or_colorado_signal': remote_or_colorado_signal,
    }
