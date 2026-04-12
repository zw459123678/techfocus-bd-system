from typing import Optional, Tuple

from app.workflow.go_visibility_policy import should_email_go_today


def decide_go_email_action(
    existing_recommendation: Optional[str],
    existing_email_hash: Optional[str],
    content_hash: str,
    notice_type: Optional[str],
    deadline_text: Optional[str],
    inactive_date_text: Optional[str],
) -> Tuple[bool, str, bool, bool]:
    return should_email_go_today(
        existing_recommendation=existing_recommendation,
        notice_type=notice_type,
        deadline_text=deadline_text,
        inactive_date_text=inactive_date_text,
    )
