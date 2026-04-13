from typing import Dict

from app.integrations.ai_client import generate_field_json
from app.proposals.generators.shared import generation_context


def generate_outreach_artifacts(assets: Dict) -> Dict[str, str]:
    return generate_field_json(
        'outreach_artifacts',
        generation_context(assets),
        instructions=(
            "Generate lightweight federal BD outreach artifacts.\n"
            "Return a JSON object with exactly these keys:\n"
            "- capability_statement_email\n"
            "- interest_notice\n"
            "- teaming_outreach\n"
            "- sources_sought_draft\n"
            "Keep each artifact concise. Make them clearly different in purpose. Do not invent unavailable corporate facts."
        ),
    )
