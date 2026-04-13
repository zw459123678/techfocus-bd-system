from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_technical_approach(assets: Dict, concise: bool = False) -> str:
    mode = 'concise technical response' if concise else 'full technical approach'
    return generate_field_text(
        'technical_response' if concise else 'technical_approach',
        generation_context(assets, response_mode=mode),
        instructions=(
            f"Write a {mode} for a federal opportunity.\n"
            "Required structure:\n"
            "1. Technical Understanding\n"
            "2. Approach by Requirement Map\n"
            "3. Delivery Method\n"
            "4. Differentiators\n"
            "5. Risks and Mitigations\n"
            "For the requirement map section, use repeated bullets in this format:\n"
            "- Requirement:\n"
            "- Approach:\n"
            "- Differentiator:\n"
            "Do not invent unavailable tools, staff, or certifications. Keep requirement mapping concrete. Use markdown headings."
        ),
    )
