from app.proposals.generators import (
    capability_statement_generator,
    capability_summary_generator,
    executive_summary_generator,
    experience_generator,
    interest_notice_generator,
    management_approach_generator,
    outreach_generator,
    past_performance_generator,
    pricing_assumptions_generator,
    staffing_plan_generator,
    submission_email_generator,
    technical_approach_generator,
)


def _sample_assets():
    return {
        'normalized_opportunity': {
            'title': 'Example opportunity',
            'agency': 'Example Agency',
            'notice_type': 'sources_sought',
        },
        'classification': {'go_type': 'GO_CAPTURE'},
        'requirements': {'capability_keywords': ['cybersecurity']},
        'selected_company_facts': {'company_name': 'TechFocus LLC', 'core_capabilities': ['cybersecurity']},
        'relevant_experience_summary': 'Relevant experience summary',
        'strategy': {'package_type': 'capture_response'},
        'prompt_context': {'route': 'capture'},
        'capability_assets': {
            'boilerplate': {'quality_assurance_language': 'QA'},
            'submission_templates': {'sources_sought_response': 'Template'},
            'staff_index': {'staff_count': 2, 'profiles': [{'name': 'A'}]},
            'company_facts': {'company_name': 'Fallback Co'},
        },
    }


def test_text_generators_use_field_text_helper(monkeypatch):
    assets = _sample_assets()
    calls = []

    def _fake_generate_field_text(field_name, context, instructions='', provider=None):
        calls.append((field_name, context, instructions, provider))
        return f'{field_name}-ok'

    modules_and_calls = [
        (executive_summary_generator, lambda: executive_summary_generator.generate_executive_summary(assets), 'executive_summary'),
        (capability_summary_generator, lambda: capability_summary_generator.generate_capability_summary(assets), 'capability_summary'),
        (capability_statement_generator, lambda: capability_statement_generator.generate_capability_statement(assets), 'capability_statement'),
        (experience_generator, lambda: experience_generator.generate_relevant_experience(assets), 'relevant_experience'),
        (interest_notice_generator, lambda: interest_notice_generator.generate_interest_notice(assets), 'interest_notice'),
        (management_approach_generator, lambda: management_approach_generator.generate_management_approach(assets), 'management_approach'),
        (past_performance_generator, lambda: past_performance_generator.generate_past_performance_section(assets), 'past_performance'),
        (pricing_assumptions_generator, lambda: pricing_assumptions_generator.generate_pricing_assumptions(assets), 'pricing_assumptions'),
        (staffing_plan_generator, lambda: staffing_plan_generator.generate_staffing_plan(assets), 'staffing_plan'),
        (submission_email_generator, lambda: submission_email_generator.generate_submission_email(assets, ['doc1']), 'submission_email'),
        (technical_approach_generator, lambda: technical_approach_generator.generate_technical_approach(assets, concise=False), 'technical_approach'),
        (technical_approach_generator, lambda: technical_approach_generator.generate_technical_approach(assets, concise=True), 'technical_response'),
    ]

    for module, invoke, expected_field in modules_and_calls:
        monkeypatch.setattr(module, 'generate_field_text', _fake_generate_field_text)
        assert invoke() == f'{expected_field}-ok'

    recorded_fields = [field_name for field_name, _, _, _ in calls]
    assert recorded_fields == [item[2] for item in modules_and_calls]
    assert all('_shared_context' in context for _, context, _, _ in calls)
    assert all('selected_company_facts' in context['_shared_context'] for _, context, _, _ in calls)


def test_outreach_generator_uses_field_json_helper(monkeypatch):
    assets = _sample_assets()
    captured = {}

    def _fake_generate_field_json(field_name, context, instructions='', provider=None):
        captured['field_name'] = field_name
        captured['context'] = context
        captured['instructions'] = instructions
        return {'capability_statement_email': 'a', 'interest_notice': 'b', 'teaming_outreach': 'c', 'sources_sought_draft': 'd'}

    monkeypatch.setattr(outreach_generator, 'generate_field_json', _fake_generate_field_json)

    result = outreach_generator.generate_outreach_artifacts(assets)

    assert captured['field_name'] == 'outreach_artifacts'
    assert 'selected_company_facts' in captured['context']['_shared_context']
    assert result['teaming_outreach'] == 'c'
