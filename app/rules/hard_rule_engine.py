import re
from typing import Any, Dict, List, Optional

from app.common.type_models.rules import HardRuleEvaluationResult, RuleEvaluationResult

CAPTURE_NOTICE_TYPES = {
    'sources_sought', 'rfi', 'draft_rfp', 'proposers_day', 'industry_day', 'open_call', 'cso', 'ota', 'market_research', 'baa', 'ara'
}

EARLY_SIGNAL_NOTICE_TYPES = {
    'sources_sought', 'rfi', 'draft_rfp', 'industry_day', 'market_research', 'baa', 'ara'
}

INTEL_NOTICE_TYPES = {
    'award_notice', 'historical_pattern'
}

PRODUCT_NAMES = [
    'uipath', 'medialab', 'archibus', 'planon', 'fm:systems', 'fm systems',
    'servicenow', 'salesforce', 'sap', 'oracle', 'workday', 'microsoft dynamics',
]

PRODUCT_PROCUREMENT_TERMS = [
    'brand name only', 'sole source brand name', 'license renewal', 'subscription renewal',
    'software license', 'license and maintenance', 'license plus maintenance',
    'product support', 'product maintenance', 'maintenance and support',
    'commercial off the shelf', 'cots', 'brand name', 'authorized reseller',
    'authorized partner', 'oem', 'original equipment manufacturer',
]

PRODUCT_ONLY_TERMS = [
    'software licenses', 'license procurement', 'product subscription', 'renewal of licenses',
    'annual maintenance renewal', 'saas subscription',
]

IWMS_TERMS = [
    'iwms', 'integrated workplace management system', 'space planning software',
    'space management software', 'facility management software', 'facilities management software',
    'on-prem installation', 'on prem installation', 'on-premise installation',
]

NON_IT_FIELD_TERMS = {
    'real_estate_leasing': [
        'coworking space', 'office rental', 'real estate', 'office lease', 'workspace lease', 'commercial lease',
    ],
    'fuel_petroleum_facilities': [
        'fuel support', 'petroleum', 'fuel system', 'bulk fuel', 'hydrant system', 'tank farm',
    ],
    'state_local_government': [
        'state government', 'local government', 'city of ', 'county of ', 'state of ',
        'commonwealth of ', 'municipal government', 'municipality',
    ],
    'environmental_remediation': [
        'environmental remediation', 'site remediation', 'radiological', 'radioactive', 'radiation',
        'decontamination', 'cercla', 'fusrap', 'health and safety plan', 'industrial hygienist',
        'field screening', 'site characterization', 'sampling and analysis', 'remedial action',
        'asbestos', 'lead-based paint', 'hazmat',
    ],
    'construction_ae': [
        'construction', 'architect-engineer', 'architect engineer', 'civil engineering',
        'ae services', 'a-e services', 'roofing', 'plumbing', 'hvac', 'facility renovation',
        'design-build', 'renovation and repair',
    ],
    'medical_clinical': [
        'clinical research', 'cro', 'medical supplies', 'patient care', 'diagnostic evaluation',
        'nursing', 'laboratory services', 'pharmacy',
    ],
    'hardware_procurement': [
        'hardware procurement', 'equipment purchase', 'appliance purchase', 'supply only',
        'spare parts', 'warehouse stock', 'commercial displays', 'cables', 'switches', 'routers', 'leasing', 'rental',
    ],
    'administrative_staffing': [
        'eeo support', 'clerical', 'administrative staffing', 'administrative support', 'general admin support',
    ],
    'mainframe_legacy': [
        'cobol', 'mainframe', 'z/os', 'zos', 'cics', 'jcl', 'assembler',
    ],
    'rf_telecom_satcom': [
        'rf engineering', 'radio frequency', 'satcom',
        'antenna', 'waveform', 'signal propagation',
    ],
    'physical_security_install': [
        'camera installation', 'access control installation', 'badge reader installation',
        'alarm installation', 'physical security equipment',
    ],
}

INFORMATICA_TERMS = [
    'informatica', 'informatica powercenter', 'informatica administration', 'informatica admin',
]

SAP_BI_TERMS = [
    'sap erp', 'sap bw', 'sap bi', 'bobj', 'web intelligence', 'businessobjects',
]

INCUMBENT_SOLE_SOURCE_TERMS = [
    'sole source', 'sole-source', 'bridge contract', 'incumbent', 'follow-on',
]

SET_ASIDE_PATH_TERMS = [
    '8(a)', 'wosb', 'edwosb', 'small business', 'set-aside', 'set aside',
]

OCONUS_TERMS = [
    'oconus', 'outside the continental united states', 'sofa', 'status of forces agreement',
    'germany', 'japan', 'korea', 'kuwait', 'qatar', 'italy', 'united kingdom', 'europe',
    'pacaf', 'usfk', 'eucom', 'centcom',
]

HEAVY_ONSITE_TERMS = [
    '70% onsite', '75% onsite', '80% onsite', '90% onsite', '100% onsite', 'full-time onsite',
    'primarily onsite', 'on-site support required', 'on-site personnel required',
    'resident on-site', 'local presence required', 'must work on government site',
]

CRITICAL_MANDATORY_TERMS = [
    'faa certified',
    'faa part 107', 'rad ii', 'industrial hygienist', 'licensed clinician',
    'uscg captain license', 'professional engineer', 'pe license', 'active medical license',
]

PLATFORM_CERT_TERMS = [
    'uipath certified', 'uipath certification', 'uipath developer', 'uipath orchestrator',
    'authorized partner', 'authorized reseller', 'oem certification', 'vendor certification',
    'medialab experience', 'archibus partner', 'planon partner', 'fm:systems partner',
]

HEALTHCARE_CONDITIONAL_TERMS = [
    'hipaa', 'phi', 'ehr', 'emr', 'patient data', 'clinical',
]

LARGE_PRIME_TERMS = [
    '$50,000,000', '$50m', '50 million', '$100,000,000', '$100m', '100 million',
    'multiple award', 'enterprise-wide', 'enterprise wide', 'large business prime',
]

FULL_AND_OPEN_TERMS = [
    'full and open', 'unrestricted', 'full-and-open',
]

TIMING_SIGNAL_TERMS = [
    'industry day', 'capability brief', 'site visit', 'questions due', 'q&a due', 'question deadline', 'suspense'
]

RPA_SOLICITATION_TERMS = [
    'robotic process automation', 'rpa bot', 'bot development', 'bot delivery'
]

IT_SERVICE_OVERRIDE_TERMS = [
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
]

MAINFRAME_AI_MODERNIZATION_OVERRIDE_TERMS = [
    'artificial intelligence',
    'ai tool',
    'ai tools',
    'automation',
    'automate',
    'automated',
    'llm',
    'large language model',
    'analyze code',
    'refactoring code',
    'application modernization',
    'workflow generation',
    'test automation',
    'regression test',
    'performance test',
]

ONSITE_PERCENT_RE = re.compile(r'\b(\d{1,3})\s*%\s*(?:remote\s*/\s*)?onsite\b|\bonsite\s*(\d{1,3})\s*%')


def _text(record: Dict[str, Any]) -> str:
    parts = [
        str(record.get('title') or ''),
        str(record.get('description') or ''),
        ' '.join(str((d or {}).get('content') or '') for d in (record.get('descriptions') or []) if isinstance(d, dict)),
        str(record.get('type') or ''),
        str(record.get('noticeType') or ''),
        str(record.get('setAside') or ''),
        str(record.get('typeOfSetAside') or ''),
        str(record.get('placeOfPerformance') or ''),
        str(record.get('placeOfPerformanceText') or ''),
    ]
    return ' '.join(parts).lower()


def _match_terms(text: str, terms: List[str]) -> List[str]:
    matched = []
    for term in terms:
        normalized = (term or '').strip().lower()
        if not normalized:
            continue
        compact = normalized.replace(' ', '').replace('/', '').replace('-', '').replace(':', '')
        if compact.isalnum() and len(compact) <= 4:
            pattern = r'(?<!\w)' + re.escape(normalized) + r'(?!\w)'
            if re.search(pattern, text):
                matched.append(term)
        elif normalized in text:
            matched.append(term)
    return matched


def _first_requirement_lines(requirements: Dict[str, Any]) -> str:
    lines = requirements.get('requirement_lines') or []
    return ' '.join(str(x) for x in lines[:15]).lower()


def _extract_onsite_percent(text: str) -> int:
    match = ONSITE_PERCENT_RE.search(text)
    if not match:
        return 0
    for g in match.groups():
        if g:
            try:
                return int(g)
            except Exception:
                return 0
    return 0


def evaluate_hard_rules(record: Dict[str, Any], rule_eval: RuleEvaluationResult, requirements: Optional[Dict[str, Any]] = None) -> HardRuleEvaluationResult:
    requirements = requirements or {}
    text = _text(record)
    req_text = _first_requirement_lines(requirements)
    combined_text = ' '.join([text, req_text]).strip()
    buyer_text = ' '.join([
        str(record.get('title') or ''),
        str(record.get('description') or ''),
        str(record.get('noticeType') or ''),
        str(record.get('setAside') or ''),
        str(record.get('typeOfSetAside') or ''),
    ]).lower()
    notice_type = rule_eval.notice_type or 'other'
    reasons: List[str] = []
    watch_reasons: List[str] = []
    flags: Dict[str, Any] = {
        'deadline_passed': False,
        'non_it_work_type': [],
        'reference_hard_stops': [],
        'product_dependency': {},
        'critical_requirements': [],
        'delivery_risk': [],
        'competition_flags': [],
        'notice_stage_flags': [],
    }

    if rule_eval.is_past_due:
        flags['deadline_passed'] = True
        if notice_type in EARLY_SIGNAL_NOTICE_TYPES:
            flags['notice_stage_flags'].append('past_due_early_signal')
            reasons.append('Past due early-stage notice; do not pursue further without a fresh triggering change')
        elif notice_type not in INTEL_NOTICE_TYPES:
            reasons.append('Past due and not eligible for active pursuit')

    if notice_type in {'industry_day', 'draft_rfp'}:
        flags['notice_stage_flags'].append(notice_type)
        watch_reasons.append(f'Early-stage notice type: {notice_type}')

    timing_hits = _match_terms(combined_text, TIMING_SIGNAL_TERMS) + list(requirements.get('timing_signals', []) or [])
    if timing_hits:
        flags['notice_stage_flags'].extend(sorted(set(timing_hits))[:6])
        watch_reasons.append('Capture-shaping milestones present; timing must be assessed carefully')

    it_service_override_hits = _match_terms(combined_text, IT_SERVICE_OVERRIDE_TERMS)
    set_aside_present = any(term in combined_text for term in SET_ASIDE_PATH_TERMS)

    informatica_hits = _match_terms(combined_text, INFORMATICA_TERMS)
    if informatica_hits:
        flags['reference_hard_stops'].append({'label': 'informatica_admin', 'terms': informatica_hits[:4]})

    sap_bi_hits = _match_terms(combined_text, SAP_BI_TERMS)
    if sap_bi_hits:
        flags['reference_hard_stops'].append({'label': 'sap_bi_stack', 'terms': sap_bi_hits[:4]})

    incumbent_hits = _match_terms(combined_text, INCUMBENT_SOLE_SOURCE_TERMS)
    if incumbent_hits and not set_aside_present:
        watch_reasons.append('Incumbent / sole-source / follow-on pattern detected; require a clear wedge, mission fit, or differentiated past performance')

    for label, terms in NON_IT_FIELD_TERMS.items():
        haystack = buyer_text if label == 'state_local_government' else combined_text
        matched = _match_terms(haystack, terms)
        if matched:
            if label == 'medical_clinical' and it_service_override_hits:
                watch_reasons.append('Medical/clinical keywords present, but overridden by strong primary IT services / transformation scope')
                continue
            if label == 'mainframe_legacy':
                modernization_hits = _match_terms(combined_text, MAINFRAME_AI_MODERNIZATION_OVERRIDE_TERMS)
                if modernization_hits:
                    watch_reasons.append(
                        'Mainframe / legacy environment detected, but the primary ask appears to be AI automation, code analysis, testing, or modernization enablement rather than commodity legacy staffing'
                    )
                    continue
            flags['non_it_work_type'].append({'label': label, 'terms': matched[:5]})

    product_hits = _match_terms(combined_text, PRODUCT_PROCUREMENT_TERMS)
    product_only_hits = _match_terms(combined_text, PRODUCT_ONLY_TERMS)
    named_products = sorted(set(_match_terms(combined_text, PRODUCT_NAMES) + list(requirements.get('named_products', []) or [])))
    platform_cert_hits = _match_terms(combined_text, PLATFORM_CERT_TERMS)
    iwms_hits = _match_terms(combined_text, IWMS_TERMS)
    if product_hits or named_products or product_only_hits or platform_cert_hits or iwms_hits:
        flags['product_dependency'] = {
            'terms': product_hits[:8],
            'product_only_terms': product_only_hits[:6],
            'named_products': named_products[:8],
            'platform_cert_terms': platform_cert_hits[:6],
            'iwms_terms': iwms_hits[:6],
        }

    mandatory_hits = _match_terms(combined_text, CRITICAL_MANDATORY_TERMS)
    mandatory_hits.extend(_match_terms(' '.join(requirements.get('mandatory_credentials', []) or []).lower(), CRITICAL_MANDATORY_TERMS))
    clearance_required = str(requirements.get('clearance_required', '') or '').lower()
    if clearance_required:
        mandatory_hits.extend(_match_terms(clearance_required, CRITICAL_MANDATORY_TERMS))
    flags['critical_requirements'] = sorted(set(mandatory_hits))

    delivery_hits = _match_terms(combined_text, OCONUS_TERMS) + _match_terms(combined_text, HEAVY_ONSITE_TERMS)
    delivery_hits += list(requirements.get('delivery_model_keywords', []) or [])
    onsite_percent = int(requirements.get('onsite_percent', 0) or 0) or _extract_onsite_percent(combined_text)
    if onsite_percent >= 70:
        delivery_hits.append(f'{onsite_percent}% onsite')
    flags['delivery_risk'] = sorted(set(delivery_hits))

    competition_terms = _match_terms(combined_text, FULL_AND_OPEN_TERMS) + list(requirements.get('competition_terms', []) or [])
    if competition_terms:
        flags['competition_flags'].append('full_and_open')
        watch_reasons.append('Full & Open competition present; reflect in competition risk, not automatic disqualification')

    if 'public trust' in clearance_required or '8140' in combined_text or 'dod directive 8140' in combined_text:
        watch_reasons.append('Personnel screening / 8140 readiness adds onboarding friction')

    if 'secret' in clearance_required and 'ts/sci' not in clearance_required:
        watch_reasons.append('Secret-classified delivery requires explicit staffing, clearance, and vehicle validation')

    if any(term in clearance_required for term in ['top secret', 'ts/sci']) and any(term in combined_text for term in ['cmmc', 'c3pao', 'rmf', 'zero trust', 'cyber', 'penetration']):
        watch_reasons.append('High-clearance cyber scope may still be attractive if Paragon staffing and credential coverage are confirmed')

    healthcare_hits = _match_terms(combined_text, HEALTHCARE_CONDITIONAL_TERMS)
    if healthcare_hits:
        watch_reasons.append('Healthcare / HIPAA scope requires explicit compliance and delivery validation')

    large_prime_hits = _match_terms(combined_text, LARGE_PRIME_TERMS)
    if large_prime_hits:
        watch_reasons.append('Large-prime or enterprise-scale pursuit requires stronger teaming and past-performance proof')

    if any(term in combined_text for term in RPA_SOLICITATION_TERMS):
        watch_reasons.append('RPA bot opportunity should not auto-promote without proven platform-specific experience')

    if flags['non_it_work_type']:
        labels = ', '.join(item['label'] for item in flags['non_it_work_type'])
        reasons.append(f'Non-core work type detected: {labels}')

    if flags['reference_hard_stops']:
        for item in flags['reference_hard_stops']:
            label = item.get('label')
            terms = ', '.join(item.get('terms', [])[:4])
            if label == 'informatica_admin':
                reasons.append(f'Reference hard stop: Informatica platform administration not supported ({terms})')
            elif label == 'sap_bi_stack':
                reasons.append(f'Reference hard stop: SAP BI / BOBJ / Web Intelligence stack not supported ({terms})')

    if flags['product_dependency']:
        named = ', '.join(flags['product_dependency'].get('named_products', []))
        terms = flags['product_dependency'].get('product_only_terms', [])
        platform_terms = flags['product_dependency'].get('platform_cert_terms', [])
        iwms_terms = flags['product_dependency'].get('iwms_terms', [])
        detail_bits = []
        if named:
            detail_bits.append(named)
        if iwms_terms:
            detail_bits.append(', '.join(iwms_terms[:3]))
        if terms:
            detail_bits.append(', '.join(terms[:3]))
        if platform_terms:
            detail_bits.append(', '.join(platform_terms[:3]))
        descriptor = f" ({'; '.join(detail_bits)})" if detail_bits else ''
        service_like_platform_work = any(term in combined_text for term in ['implementation', 'integration', 'support', 'services'])
        if service_like_platform_work:
            watch_reasons.append(f'Named product / platform dependency should be scored as a penalty, not a hard blocker{descriptor}')
        else:
            watch_reasons.append(f'Named product / COTS dependency may reduce viability{descriptor}')

    if flags['critical_requirements']:
        reasons.append('Critical mandatory requirements detected: ' + ', '.join(flags['critical_requirements'][:5]))

    if flags['delivery_risk']:
        if any(term in flags['delivery_risk'] for term in OCONUS_TERMS):
            reasons.append('Delivery model risk detected: OCONUS / overseas / SOFA burden')
        else:
            watch_reasons.append('Delivery model risk detected: heavy onsite / local presence burden')

    disqualifying_reasons = [
        reason for reason in reasons
        if not reason.startswith('Named product / COTS dependency')
    ]

    if disqualifying_reasons:
        return HardRuleEvaluationResult(
            hard_disposition='NO_GO',
            hard_reasons=disqualifying_reasons,
            watch_reasons=watch_reasons,
            hard_flags=flags,
        )

    if watch_reasons:
        return HardRuleEvaluationResult(
            hard_disposition='PASS',
            hard_reasons=[],
            watch_reasons=watch_reasons,
            hard_flags=flags,
        )

    if notice_type in CAPTURE_NOTICE_TYPES:
        return HardRuleEvaluationResult(
            hard_disposition='PASS',
            hard_reasons=[f'Capture notice type: {notice_type}'],
            watch_reasons=[],
            hard_flags=flags,
        )

    return HardRuleEvaluationResult(
        hard_disposition='PASS',
        hard_reasons=[],
        watch_reasons=[],
        hard_flags=flags,
    )
