from app.proposals import proposal_assets
from app.common.type_models.proposals import ProposalOpportunityResult
from app.common.type_models.rules import ClassificationResult


def test_build_proposal_assets_selects_company_facts_by_requirement_keywords(monkeypatch):
    monkeypatch.setattr(
        proposal_assets,
        'assemble_capability_assets',
        lambda: {
            'company_facts': {
                'company_name': 'TechFocus LLC',
                'core_capabilities': ['cybersecurity', 'data analytics', 'cloud'],
                'differentiators': ['cybersecurity depth', 'data modernization'],
            },
            'boilerplate': {},
            'submission_templates': {},
            'staff_index': {},
        },
    )
    monkeypatch.setattr(proposal_assets, 'select_relevant_experience', lambda opportunity, requirements, top_n=5: [])
    monkeypatch.setattr(proposal_assets, 'render_experience_summary', lambda items: 'summary')
    monkeypatch.setattr(
        proposal_assets,
        'route_proposal_strategy',
        lambda classification, notice_type: {'prompt_route': 'capture', 'package_type': 'capture_response'},
    )
    monkeypatch.setattr(proposal_assets, 'build_prompt_context', lambda prompt_route, package_type: {'prompt_route': prompt_route})

    assets = proposal_assets.build_proposal_assets(
        ProposalOpportunityResult({'title': 'Cybersecurity support', 'notice_type': 'sources_sought'}),
        ClassificationResult(
            go_type='GO_CAPTURE',
            tier='T1',
            effort_level='light',
            workflow_status='',
            classification_basis={},
        ),
        {'capability_keywords': ['cybersecurity']},
        {},
    )

    assert assets['selected_company_facts']['core_capabilities'] == ['cybersecurity']
