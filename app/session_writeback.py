import json
import os
from pathlib import Path
from typing import Dict, Optional

from app.common.config import DOC_GEN_MODE, SESSION_WRITEBACK_DIR, SESSION_WRITEBACK_STRICT


ALLOWED_DOC_KEYS = {
    'executive_summary',
    'technical_approach',
    'technical_response',
    'management_approach',
    'staffing_plan',
    'past_performance',
    'pricing_assumptions',
    'submission_email',
    'capability_summary',
    'relevant_experience',
    'compliance_bullets',
    'capture_response_package',
    'sources_sought_draft',
    'capability_statement_email',
    'teaming_outreach',
    'interest_notice',
    'internal_capture_summary',
}


def _candidate_paths(notice_id: str, package_type: str) -> list:
    base = Path(SESSION_WRITEBACK_DIR)
    return [
        base / f'{notice_id}.json',
        base / f'{notice_id}_{package_type}.json',
    ]


def load_session_writeback_docs(notice_id: str, package_type: str) -> Optional[Dict[str, str]]:
    if DOC_GEN_MODE != 'session_writeback':
        return None
    for path in _candidate_paths(notice_id, package_type):
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        docs = data.get('docs', data)
        return {
            key: str(value).strip()
            for key, value in docs.items()
            if key in ALLOWED_DOC_KEYS and value is not None and str(value).strip()
        }
    return None


def resolve_docs_source(notice_id: str, package_type: str, generated_docs: Dict[str, str]) -> Dict[str, str]:
    session_docs = load_session_writeback_docs(notice_id, package_type)
    if session_docs:
        merged = dict(generated_docs)
        merged.update(session_docs)
        return merged
    if DOC_GEN_MODE == 'session_writeback' and SESSION_WRITEBACK_STRICT:
        raise FileNotFoundError(
            f'Session writeback docs not found for notice_id={notice_id}, package_type={package_type} in {SESSION_WRITEBACK_DIR}'
        )
    return generated_docs


def write_session_writeback_template(notice_id: str, package_type: str, payload: Dict) -> str:
    os.makedirs(SESSION_WRITEBACK_DIR, exist_ok=True)
    path = Path(SESSION_WRITEBACK_DIR) / f'{notice_id}_{package_type}.json'
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    return str(path)
