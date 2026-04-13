from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_capability_statement(assets: Dict) -> str:
    return generate_field_text(
        'capability_statement',
        generation_context(assets),
        instructions=(
            "Write a federal one-pager style capability statement in concise markdown-like plain text.\n"
            "Required sections and tone:\n"
            "1. Company Overview\n"
            "2. Core Capabilities\n"
            "3. Differentiators\n"
            "4. Key Contracts & Awards\n"
            "5. Past Performance Snapshot\n"
            "6. NAICS / Contracting Details\n"
            "7. Point of Contact\n"
            "8. Opportunity Alignment\n"
            "Write like an external-facing capability statement attachment, not an internal memo. "
            "Use compact, high-signal bullets where appropriate. Prefer concrete company facts provided above. "
            "Do not invent certifications, contract values, IDs, or contacts. Keep the total length relatively compact "
            "and scannable. Make Opportunity Alignment tailored to the opportunity title and stated need."
        ),
    )
