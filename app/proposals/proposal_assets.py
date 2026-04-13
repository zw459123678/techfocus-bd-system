from typing import Dict

from app.common.type_models.proposals import ProposalOpportunityResult
from app.common.type_models.rules import ClassificationResult
from app.knowledge.knowledge_router import assemble_capability_assets, select_relevant_company_facts
from app.knowledge.past_performance_router import render_experience_summary, select_relevant_experience
from app.proposals.prompt_router import build_prompt_context
from app.proposals.proposal_strategy_router import route_proposal_strategy


def build_proposal_assets(opportunity: Dict, classification: Dict, requirements: Dict, score: Dict) -> Dict:
    if isinstance(opportunity, ProposalOpportunityResult):
        opportunity = opportunity.payload
    else:
        opportunity = dict(opportunity or {})
    if not isinstance(classification, ClassificationResult):
        classification = ClassificationResult.from_dict(classification)
    strategy = route_proposal_strategy(classification, opportunity.get('notice_type', ''))
    capability_assets = assemble_capability_assets()
    selected_company_facts = select_relevant_company_facts(
        capability_assets.get('company_facts', {}),
        opportunity,
        requirements or {},
    )
    relevant_experience = select_relevant_experience(opportunity, requirements or {}, top_n=5)
    prompt_context = build_prompt_context(strategy['prompt_route'], strategy['package_type'])
    return {
        'normalized_opportunity': opportunity,
        'classification': classification,
        'score': score,
        'requirements': requirements or {},
        'strategy': strategy,
        'capability_assets': capability_assets,
        'selected_company_facts': selected_company_facts,
        'relevant_experience': relevant_experience,
        'relevant_experience_summary': render_experience_summary(relevant_experience),
        'prompt_context': prompt_context,
    }
