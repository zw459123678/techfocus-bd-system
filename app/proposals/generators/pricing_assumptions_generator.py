from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_pricing_assumptions(assets: Dict) -> str:
    return generate_field_text(
        'pricing_assumptions',
        generation_context(assets),
        instructions=(
            "Write a concise Pricing Assumptions section.\n"
            "Required sections:\n"
            "1. Pricing Basis Assumptions\n"
            "2. Scope Clarifications\n"
            "3. Key Unknowns Affecting Price\n"
            "4. Recommended Next Pricing Step\n"
            "Do not fabricate actual prices. Focus on assumptions, labor mix sensitivity, optionality, and clarifications."
        ),
    )
