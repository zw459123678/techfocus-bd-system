from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_capability_summary(assets: Dict) -> str:
    return generate_field_text(
        'capability_summary',
        generation_context(assets),
        instructions=(
            "Write a concise capability summary.\n"
            "Required sections:\n"
            "1. TechFocus Snapshot\n"
            "2. Relevant Capabilities\n"
            "3. Socio-Economic / Contracting Profile\n"
            "4. Why Relevant Here\n"
            "Keep it concise. Make it usable in a capability response or short proposal package."
        ),
    )
