from typing import Dict

from app.integrations.ai_client import generate_field_text
from app.proposals.generators.shared import generation_context


def generate_staffing_plan(assets: Dict) -> str:
    staff_index = assets['capability_assets']['staff_index']
    return generate_field_text(
        'staffing_plan',
        generation_context(
            assets,
            staff_index_summary={
                'staff_count': staff_index.get('staff_count'),
                'sample_profiles': staff_index.get('profiles', [])[:5],
            },
        ),
        instructions=(
            "Write a staffing / key personnel plan in fixed format.\n"
            "Required sections:\n"
            "1. Staffing Intent\n"
            "2. Key Roles\n"
            "3. Relevant Internal Talent Signals\n"
            "4. Surge / Scaling Approach\n"
            "Do not invent committed named personnel unless supported by the inputs. Keep it realistic and proposal-ready."
        ),
    )
