from typing import Optional, Tuple


def decide_go_email_action(existing_recommendation: Optional[str], existing_email_hash: Optional[str], content_hash: str) -> Tuple[bool, str, bool, bool]:
    should_email = False
    email_reason = 'unchanged-go-skip'
    is_new_or_upgraded_go = existing_recommendation != 'GO'
    is_material_go_update = (existing_recommendation == 'GO' and existing_email_hash != content_hash)

    if is_new_or_upgraded_go:
        should_email = True
        email_reason = 'new-or-upgraded-go'
    elif is_material_go_update:
        should_email = True
        email_reason = 'material-go-update'

    return should_email, email_reason, is_new_or_upgraded_go, is_material_go_update
