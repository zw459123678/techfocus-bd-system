from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_relevant_experience(assets: Dict) -> str:
    return generate_field_text(
        'relevant_experience',
        generation_context(assets),
        instructions=(
            "Generate a Relevant Experience section for a federal response.\n"
            "Required structure:\n"
            "1. Experience Selection Rationale\n"
            "2. Relevant Experience Items (2-5 items)\n"
            "3. Relevance to Current Opportunity\n"
            "Each experience item should use this format:\n"
            "### <Experience Name>\n"
            "- Role:\n"
            "- Domains:\n"
            "- Why it matters:\n"
            "Use only provided experience candidates. Do not fabricate contract values or roles."
        ),
    )
