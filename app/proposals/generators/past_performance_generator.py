from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_past_performance_section(assets: Dict) -> str:
    return generate_field_text(
        'past_performance',
        generation_context(assets),
        instructions=(
            "Write a Past Performance section in fixed format.\n"
            "Required sections:\n"
            "1. Past Performance Relevance\n"
            "2. Selected Performance Examples\n"
            "3. Delivery Credibility for This Requirement\n"
            "For each selected example, use this format:\n"
            "### <Project / Experience>\n"
            "- Relevance:\n"
            "- Scope similarity:\n"
            "- Why it supports confidence:\n"
            "Use only the supplied experience material. Do not fabricate dollar values, customer names, or performance claims."
        ),
    )
