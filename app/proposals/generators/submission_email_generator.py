from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_submission_email(assets: Dict, document_list) -> str:
    return generate_field_text(
        'submission_email',
        generation_context(assets, included_documents=document_list),
        instructions=(
            "Write a federal submission email.\n"
            "Required format:\n"
            "Subject: Response to [Solicitation Number] – TechFocus LLC\n"
            "Body should include:\n"
            "- greeting\n"
            "- short company intro\n"
            "- short response statement\n"
            "- Included: bullet list\n"
            "- polite close\n"
            "- signer block\n"
            "Keep the email concise. Do not fabricate names beyond provided company facts."
        ),
    )
