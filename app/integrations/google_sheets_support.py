import json
from datetime import date
from typing import List

from app.workflow.go_visibility_policy import can_surface_go_today


HEADERS = [
    'notice_id',
    'url',
    'title',
    'proposal_pdf_link',
    'proposal_docx_link',
    'agency',
    'office',
    'notice_type',
    'naics_code',
    'set_aside',
    'posted_date',
    'deadline',
    'inactive_date',
    'score',
    'score_detail',
    'reason',
    'go_type',
    'tier',
    'package_type',
    'workflow_status',
    'proposal_status',
    'submission_status',
    'contact_address',
    'poc_name',
    'poc_email',
    'poc_phone',
    'poc2_name',
    'poc2_email',
    'poc2_phone',
    'last_processed_at',
]


def to_cell(value) -> str:
    if value is None:
        return ''
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith('{') and stripped.endswith('}'):
            try:
                payload = json.loads(stripped)
                if isinstance(payload, dict) and payload.get('package_type'):
                    return str(payload.get('package_type'))
            except Exception:
                pass
    return str(value)


def to_hyperlink_cell(url: str, label: str) -> str:
    stripped = (url or '').strip()
    if not stripped:
        return ''
    escaped_url = stripped.replace('"', '""')
    escaped_label = label.replace('"', '""')
    return f'=HYPERLINK("{escaped_url}","{escaped_label}")'


def is_core_or_unset_naics(naics_text: str, core_naics: List[str]) -> bool:
    stripped = (naics_text or '').strip()
    if not stripped:
        return True
    parts = [part.strip() for part in stripped.split(',') if part.strip()]
    if not parts:
        return True
    return any(code in core_naics for code in parts)


def filter_daily_go_rows(rows: List[List[str]]) -> List[List[str]]:
    today_str = date.today().isoformat()
    filtered = []
    for row in rows:
        notice_type = row[7]
        deadline_text = row[11]
        inactive_date_text = row[12]
        recommendation = row[16]
        first_detected_today = True
        allowed, _reason = can_surface_go_today(
            notice_type=notice_type,
            deadline_text=deadline_text,
            inactive_date_text=inactive_date_text,
            first_detected_today=first_detected_today,
            recommendation=recommendation,
        )
        if allowed:
            filtered.append(row)
    return filtered
