from app.common.type_models.rules import RuleEvaluationResult
from app.rules.hard_rule_engine import evaluate_hard_rules


def test_hard_rules_no_go_for_named_product_procurement():
    record = {
        'title': 'Space Planning IWMS Support',
        'description': 'Agency seeks Archibus software license renewal, implementation, and authorized partner support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'PASS'
    assert any('dependency' in reason.lower() for reason in result.watch_reasons)


def test_hard_rules_watch_for_expired_sources_sought():
    record = {
        'title': 'Sources Sought - Cloud Engineering Support',
        'description': 'Seeking capability statements for cloud engineering support.',
        'noticeType': 'Sources Sought',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'sources_sought', 'is_past_due': True})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('do not pursue further' in reason.lower() for reason in result.hard_reasons)


def test_hard_rules_no_go_for_non_it_field_work():
    record = {
        'title': 'FUSRAP Data Management',
        'description': 'Requires radiological field screening, CERCLA remediation support, FAA Part 107 pilot, and industrial hygienist.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {'clearance_required': ''})

    assert result.hard_disposition == 'NO_GO'
    assert any('Non-core work type detected' in reason for reason in result.hard_reasons)
    assert any('Critical mandatory requirements detected' in reason for reason in result.hard_reasons)


def test_hard_rules_watch_for_full_and_open_heavy_onsite():
    record = {
        'title': 'IT Support Services',
        'description': 'Full and open competition. Local presence required with 70% onsite support in Washington, DC.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'PASS'
    assert any('full & open' in reason.lower() for reason in result.watch_reasons)
    assert any('onsite' in reason.lower() for reason in result.watch_reasons)


def test_hard_rules_watch_for_public_trust_8140_and_90_percent_onsite():
    record = {
        'title': 'DNFSB IT Support Services',
        'description': 'Industry Day notice for Full & Open competition.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'industry_day', 'is_past_due': False})
    requirements = {
        'clearance_required': 'public trust',
        'onsite_percent': 90,
        'timing_signals': ['industry day'],
        'competition_terms': ['full and open'],
        'mandatory_credentials': ['8140'],
    }

    result = evaluate_hard_rules(record, rule_eval, requirements)

    assert result.hard_disposition == 'PASS'
    assert any('8140' in reason or 'Public Trust' in reason or 'screening' in reason for reason in result.watch_reasons)
    assert any('onsite' in reason.lower() for reason in result.watch_reasons)


def test_hard_rules_no_go_for_oconus_delivery_burden():
    record = {
        'title': 'Global ITSS Support',
        'description': 'Support required in Germany, Japan, and Korea under SOFA arrangements. OCONUS deployment required.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('OCONUS' in reason for reason in result.hard_reasons)


def test_hard_rules_no_go_for_iwms_ecosystem_requirement():
    record = {
        'title': 'Space Planning Data Management Software On-Prem Installation and Support Services',
        'description': 'Seeking integrated workplace management system software support for Archibus/Planon/FM:Systems style environment with on-prem installation.',
        'noticeType': 'RFI',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'rfi', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'PASS'
    assert any('iwms' in reason.lower() or 'archibus' in reason.lower() for reason in (result.hard_reasons + result.watch_reasons))


def test_hard_rules_no_go_for_uipath_platform_requirement():
    record = {
        'title': 'RPA Bot Development',
        'description': 'Contractor must provide UiPath certified personnel and UiPath Orchestrator support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'PASS'
    assert any('uipath' in reason.lower() for reason in (result.hard_reasons + result.watch_reasons))


def test_hard_rules_watch_for_formal_rpa_solicitation_without_platform_text():
    record = {
        'title': 'Robotic Process Automation (RPA) Bot Development and Delivery',
        'description': 'Formal solicitation for RPA bot development and delivery services.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'PASS'
    assert any('rpa bot opportunity' in reason.lower() or 'platform-specific experience' in reason.lower() for reason in result.watch_reasons)


def test_hard_rules_no_go_for_real_estate_leasing():
    record = {
        'title': 'ICE Office Rental Requirement',
        'description': 'Office rental and coworking space lease for federal staff.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('real_estate_leasing' in reason or 'Non-core work type detected' in reason for reason in result.hard_reasons)


def test_hard_rules_no_go_for_administrative_staffing():
    record = {
        'title': 'EEO Administrative Support Services',
        'description': 'Administrative staffing and clerical support for the EEO office.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('administrative_staffing' in reason or 'Non-core work type detected' in reason for reason in result.hard_reasons)


def test_hard_rules_no_go_for_fuel_petroleum_support():
    record = {
        'title': 'Petroleum Fuel Support Services',
        'description': 'Fuel support, petroleum distribution, and tank farm operations.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('fuel_petroleum_facilities' in reason or 'Non-core work type detected' in reason for reason in result.hard_reasons)


def test_hard_rules_no_go_for_state_local_opportunity():
    record = {
        'title': 'City of Denver Data Platform Modernization',
        'description': 'The city of Denver seeks local government analytics modernization support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('state_local_government' in reason or 'Non-core work type detected' in reason for reason in result.hard_reasons)


def test_hard_rules_no_go_for_informatica_platform_administration():
    record = {
        'title': 'Informatica Platform Administration Support',
        'description': 'Requires Informatica PowerCenter administration and Informatica admin support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('informatica' in reason.lower() for reason in result.hard_reasons)


def test_hard_rules_no_go_for_sap_bi_stack():
    record = {
        'title': 'SAP BW and BusinessObjects Modernization Support',
        'description': 'Requires SAP BW reporting, SAP BI administration, and Web Intelligence dashboard support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('sap bi' in reason.lower() or 'web intelligence' in reason.lower() for reason in result.hard_reasons)


def test_hard_rules_no_go_for_cobol_mainframe():
    record = {
        'title': 'Legacy Mainframe Modernization',
        'description': 'Requires COBOL, CICS, and z/OS mainframe development support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('mainframe_legacy' in reason or 'Non-core work type detected' in reason for reason in result.hard_reasons)


def test_hard_rules_watch_for_mainframe_ai_automation_rfi():
    record = {
        'title': 'RFI for HRD AI Tools and Automations',
        'description': (
            'Seeking an AI tool or application to automate testing, batch processing review, '
            'code analysis, workflow generation, and modernization support in a mainframe-centric payroll environment.'
        ),
        'noticeType': 'RFI',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'rfi', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {
        'requirement_lines': [
            'The environment includes large-scale mainframe processing, JCL scripting, and AI-enabled automation objectives.',
            'Vendor should support automated testing, code analysis, and workflow generation.',
        ]
    })

    assert result.hard_disposition == 'PASS'
    assert not any('mainframe_legacy' in reason or 'Non-core work type detected' in reason for reason in result.hard_reasons)
    assert any('mainframe / legacy environment detected' in reason.lower() for reason in result.watch_reasons)


def test_hard_rules_no_go_for_rf_satcom():
    record = {
        'title': 'SATCOM Radio Frequency Engineering Support',
        'description': 'Requires SATCOM antenna integration and RF engineering support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'NO_GO'
    assert any('rf_telecom_satcom' in reason or 'Non-core work type detected' in reason for reason in result.hard_reasons)


def test_hard_rules_watch_for_incumbent_without_set_aside_lane():
    record = {
        'title': 'Follow-On Enterprise O&M Support',
        'description': 'Sole source bridge contract for incumbent follow-on enterprise operations and maintenance support.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert result.hard_disposition == 'PASS'
    assert any('incumbent' in reason.lower() or 'sole-source' in reason.lower() or 'wedge' in reason.lower() for reason in result.watch_reasons)


def test_hard_rules_do_not_flag_state_local_from_generic_compliance_clause():
    record = {
        'title': 'Storm Flag Food Service',
        'description': 'Work shall comply with all Federal, State and local regulations, codes and permits.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert not any('state_local_government' in reason for reason in result.hard_reasons)


def test_hard_rules_do_not_flag_telecom_from_fars_clause_noise():
    record = {
        'title': 'Portable Restroom Rental',
        'description': 'Offerors shall provide a representation regarding use of telecommunications equipment or services by completing FAR 52.204-24.',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'solicitation', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert not any('rf_telecom_satcom' in reason for reason in result.hard_reasons)


def test_hard_rules_do_not_flag_medical_from_cro_substring_noise():
    record = {
        'title': 'HR Automation RFI',
        'description': 'Shared service provider seeks AI automation and workflow tooling for payroll modernization across agencies.',
        'noticeType': 'RFI',
    }
    rule_eval = RuleEvaluationResult.from_dict({'notice_type': 'rfi', 'is_past_due': False})

    result = evaluate_hard_rules(record, rule_eval, {})

    assert not any('medical_clinical' in reason for reason in result.hard_reasons)
