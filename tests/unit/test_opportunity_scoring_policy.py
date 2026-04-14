from app.common.type_models.rules import RuleEvaluationResult
from app.opportunity.opportunity_scoring import score_opportunity_dimensions


def test_score_opportunity_dimensions_caps_non_it_named_platform_work():
    record = {
        'title': 'RPA Bot Development Support',
        'description': 'Agency requires UiPath bot development and maintenance support.',
        'department': 'Department of Defense',
        'setAside': 'Total Small Business Set-Aside',
        'noticeType': 'Solicitation',
    }
    rule_eval = RuleEvaluationResult.from_dict({
        'agency': 'Department of Defense',
        'set_aside': 'Total Small Business Set-Aside',
        'notice_type': 'solicitation',
        'matched_keywords': ['automation'],
        'excluded_keywords': [],
        'is_past_due': False,
        'deadline_date': '2026-03-30',
    })
    ai_score = {
        'is_true_it_opportunity': True,
        'platform_dependency': 'mandatory_named_platform',
        'mandatory_blockers': ['No UiPath-certified personnel'],
    }

    result = score_opportunity_dimensions(record, rule_eval, ai_score, {'clearance_required': ''})

    assert result['total_score'] <= 49
    assert result['win_probability'] == 'Low'
    assert result['win_probability_value'] <= 0.25


def test_score_opportunity_dimensions_emits_reference_alignment_signals():
    record = {
        'title': 'Cloud Zero Trust Modernization Support',
        'description': 'Department of Defense seeks remote cloud engineering, cybersecurity, RMF, and zero trust support services.',
        'department': 'Department of Defense',
        'setAside': '8(a) Set-Aside',
        'noticeType': 'Sources Sought',
    }
    rule_eval = RuleEvaluationResult.from_dict({
        'agency': 'Department of Defense',
        'set_aside': '8(a) Set-Aside',
        'notice_type': 'sources_sought',
        'matched_keywords': ['cloud', 'cybersecurity', 'zero trust'],
        'excluded_keywords': [],
        'is_past_due': False,
        'deadline_date': '2026-03-30',
    })

    result = score_opportunity_dimensions(record, rule_eval, {'is_true_it_opportunity': True}, {'clearance_required': '', 'incumbent_risk': 'low', 'onsite_percent': 0})

    assert result['reference_alignment_score'] >= 8
    assert 'early_capture_it_signal' in result['reference_signal_hits']
    assert 'set_aside_wosb_8a' in result['reference_signal_hits']
    assert result['staffing_feasible'] is True
