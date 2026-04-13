from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_executive_summary(assets: Dict) -> str:
    return generate_field_text(
        'executive_summary',
        generation_context(assets),
        instructions=(
            "Write a concise federal proposal Executive Summary in a fixed structure.\n"
            "Required sections in this exact order:\n"
            "1. Mission Alignment\n"
            "2. Why TechFocus\n"
            "3. Certifications and Contracting Profile\n"
            "4. Relevant Experience Snapshot\n"
            "5. Proposed Value to the Customer\n"
            "Do not invent facts. Keep it concise and proposal-ready. Use markdown headings for the 5 required sections."
        ),
    )
