from typing import Dict

PROMPT_LIBRARY = {
    'go_bid_full_proposal': 'Generate a full federal proposal draft with executive, technical, management, staffing, experience, compliance, pricing assumptions, and cover-letter style submission language.',
    'fast_bid_short_response': 'Generate a concise, tailored capability and technical response with relevant experience and compliance bullets for fast-turn pursuit.',
    'sources_sought_rfi': 'Generate a capture-oriented response emphasizing capabilities, relevance, socio-economic status, and early engagement interest.',
    'opportunity_light_touch': 'Generate lightweight outreach artifacts such as capability email, interest notice, and teaming outreach draft.',
    'teaming_outreach': 'Generate a partner-facing outreach note for teaming discussions with a prime or strategic partner.',
    'submission_email': 'Generate only the submission email subject and body for the relevant response package.',
    'intel_capture_note': 'Generate an internal capture/intel note focused on demand signals, future pipeline value, and next tracking actions.',
    'archive_only': 'No external response package is needed; produce minimal internal archival summary only if necessary.',
}


def get_prompt_instruction(route: str) -> str:
    return PROMPT_LIBRARY.get(route, PROMPT_LIBRARY['archive_only'])


def build_prompt_context(route: str, output_target: str) -> Dict[str, str]:
    return {
        'route': route,
        'output_target': output_target,
        'instruction': get_prompt_instruction(route),
    }
