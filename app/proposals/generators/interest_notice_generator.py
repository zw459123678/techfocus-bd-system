from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_interest_notice(assets: Dict) -> str:
    return generate_field_text(
        'interest_notice',
        generation_context(assets),
        instructions=(
            "Generate a concise interest notice in fixed format.\n"
            "Required sections:\n"
            "1. Statement of Interest\n"
            "2. Relevant Capability Fit\n"
            "3. Socio-Economic / Company Profile\n"
            "4. Requested Next Step\n"
            "Keep it short and outreach-ready. Do not fabricate unavailable contact details or contract vehicles."
        ),
    )
