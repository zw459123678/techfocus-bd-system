import re
from typing import Dict

from app.common.type_models.serialization import to_serializable

PLACEHOLDER_REPLACEMENTS = {
    '[Contact Name]': 'Contracting Team',
    '[Government Point of Contact]': 'Contracting Team',
    '[Partner Name]': 'Partner Team',
    '[DNFSB Small Business Office]': 'DNFSB Small Business Office',
}


def enrich_opportunity_header_fields(opportunity: Dict, requirements: Dict = None) -> Dict:
    requirements = requirements or {}
    enriched = dict(opportunity)
    description = str(opportunity.get('description') or '')

    if not enriched.get('agency'):
        if 'defense nuclear facilities safety board' in description.lower() or 'dnfsb' in description.lower():
            enriched['agency'] = 'Defense Nuclear Facilities Safety Board (DNFSB)'
        else:
            enriched['agency'] = 'N/A'

    if not enriched.get('naics_code'):
        contract_type = str(requirements.get('contract_type') or '').lower()
        if 'idiq' in contract_type:
            enriched['naics_code'] = 'See notice / attachment'
        else:
            enriched['naics_code'] = 'N/A'

    if not enriched.get('set_aside'):
        if 'wosb' in description.lower():
            enriched['set_aside'] = 'WOSB'
        elif '8(a)' in description.lower():
            enriched['set_aside'] = '8(a)'
        else:
            enriched['set_aside'] = 'N/A'

    return enriched


def clean_generated_text(text: str, opportunity: Dict = None) -> str:
    cleaned = text or ''
    opportunity = to_serializable(opportunity) or {}

    agency = opportunity.get('agency') or 'Contracting Team'
    office = opportunity.get('office') or ''
    team_name = office or agency or 'Contracting Team'

    cleaned = cleaned.replace('Dear Contracting Team,', f'Hello {team_name},')
    cleaned = cleaned.replace('Dear [Contact Name],', f'Hello {team_name},')
    cleaned = cleaned.replace('Hi [Partner Name],', 'Hello Partner Team,')

    for old, new in PLACEHOLDER_REPLACEMENTS.items():
        cleaned = cleaned.replace(old, new)

    cleaned = cleaned.replace('Hi Partner Team,', 'Hello Partner Team,')
    cleaned = re.sub(r'\bNone\b', 'N/A', cleaned)
    return cleaned.strip()


def clean_generated_doc_value(value, opportunity: Dict = None):
    if isinstance(value, dict):
        return {key: clean_generated_doc_value(item, opportunity) for key, item in value.items()}
    if isinstance(value, list):
        return [clean_generated_doc_value(item, opportunity) for item in value]
    return clean_generated_text(str(value or ''), opportunity)


def clean_generated_docs(docs: Dict[str, str], opportunity: Dict = None) -> Dict[str, str]:
    return {k: clean_generated_doc_value(v, opportunity) for k, v in docs.items()}
