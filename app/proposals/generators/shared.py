from typing import Any, Dict


def selected_company_facts(assets: Dict[str, Any]) -> Dict[str, Any]:
    return assets.get('selected_company_facts') or assets.get('capability_assets', {}).get('company_facts', {})


def generation_context(assets: Dict[str, Any], **extra: Any) -> Dict[str, Any]:
    context: Dict[str, Any] = {
        'opportunity': assets.get('normalized_opportunity', {}),
        'classification': assets.get('classification', {}),
        'requirements': assets.get('requirements', {}) or {},
        'selected_company_facts': selected_company_facts(assets),
        'relevant_experience_summary': assets.get('relevant_experience_summary', ''),
        'strategy': assets.get('strategy', {}),
        'prompt_context': assets.get('prompt_context', {}),
    }
    if 'capability_assets' in assets:
        context['boilerplate'] = assets['capability_assets'].get('boilerplate', {})
        context['submission_templates'] = assets['capability_assets'].get('submission_templates', {})
        context['staff_index'] = assets['capability_assets'].get('staff_index', {})
    context.update(extra)
    return context
