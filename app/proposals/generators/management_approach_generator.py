from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_management_approach(assets: Dict) -> str:
    return generate_field_text(
        'management_approach',
        generation_context(assets),
        instructions=(
            "Write a Management Approach section in fixed format.\n"
            "Required sections:\n"
            "1. Program Governance\n"
            "2. Communication and Reporting\n"
            "3. Risk and Issue Management\n"
            "4. Quality Assurance\n"
            "Use concise proposal style. Do not invent named tools or personnel. Use markdown headings."
        ),
    )
