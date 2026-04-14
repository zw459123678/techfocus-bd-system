import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from app.common.naics_utils import format_naics_candidates


def _norm(value: Any) -> str:
    if value is None:
        return ''
    if isinstance(value, list):
        return ' '.join(_norm(v) for v in value)
    if isinstance(value, dict):
        return ' '.join(_norm(v) for v in value.values())
    return str(value).strip()


def collect_text(record: Dict[str, Any]) -> str:
    parts: List[str] = []
    for key in [
        'title', 'department', 'subTier', 'office', 'description', 'setAside',
        'type', 'classificationCode', 'placeOfPerformance', 'placeOfPerformanceText',
        'uiLink', 'solicitationNumber', 'noticeType', 'notice_type',
        'typeOfSetAsideDescription', 'normalized_description', 'raw_description'
    ]:
        parts.append(_norm(record.get(key)))

    descriptions = record.get('descriptions') or []
    for d in descriptions:
        if isinstance(d, dict):
            parts.append(_norm(d.get('content')))
        else:
            parts.append(_norm(d))

    solicitation = record.get('solicitation')
    if isinstance(solicitation, dict):
        parts.append(_norm(solicitation))

    text = ' '.join(p for p in parts if p).lower()
    text = re.sub(r'[^a-z0-9+/().\-]+', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def keyword_matches(text: str, keyword: str) -> bool:
    kw = (keyword or '').strip().lower()
    if not kw:
        return False

    if re.fullmatch(r'[a-z0-9+/().-]+', kw):
        pattern = rf'(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])'
        return re.search(pattern, text) is not None

    normalized_kw = re.sub(r'[^a-z0-9+/().\-]+', ' ', kw)
    normalized_kw = re.sub(r'\s+', ' ', normalized_kw).strip()
    if not normalized_kw:
        return False
    pattern = rf'(?<![a-z0-9]){re.escape(normalized_kw)}(?![a-z0-9])'
    return re.search(pattern, text) is not None


def extract_naics(record: Dict[str, Any]) -> str:
    possible = [
        record.get('naicsCode'),
        record.get('naics'),
        record.get('naics_cd'),
        record.get('description'),
        record.get('descriptions'),
        record.get('solicitation'),
    ]
    for value in possible:
        text = format_naics_candidates(value)
        if text:
            return text
    return ''


def extract_set_aside(record: Dict[str, Any]) -> str:
    for key in ['typeOfSetAside', 'setAside', 'setAsideCode', 'typeOfSetAsideDescription']:
        text = _norm(record.get(key))
        if text:
            return text
    return ''


def extract_agency(record: Dict[str, Any]) -> str:
    return ' '.join(filter(None, [_norm(record.get('department')), _norm(record.get('subTier')), _norm(record.get('office'))])).strip()


def parse_date(value: Any) -> Optional[date]:
    text = _norm(value)
    if not text:
        return None
    candidates = [text]
    if len(text) >= 10:
        candidates.append(text[:10])
    normalized = text.replace('Z', '+00:00')
    candidates.append(normalized)
    if len(normalized) >= 10:
        candidates.append(normalized[:10])

    for candidate in candidates:
        candidate = candidate.strip()
        if not candidate:
            continue
        try:
            if len(candidate) == 10:
                return datetime.strptime(candidate, '%Y-%m-%d').date()
            return datetime.fromisoformat(candidate).date()
        except Exception:
            continue
    return None


def extract_notice_type(record: Dict[str, Any]) -> str:
    explicit_notice_type = _norm(record.get('notice_type') or record.get('noticeType') or record.get('type')).lower()
    if explicit_notice_type:
        if 'sources sought' in explicit_notice_type or 'source sought' in explicit_notice_type:
            return 'sources_sought'
        if 'request for information' in explicit_notice_type or explicit_notice_type == 'rfi':
            return 'rfi'
        if 'industry day' in explicit_notice_type:
            return 'industry_day'
        if 'draft rfp' in explicit_notice_type:
            return 'draft_rfp'
        if 'market research' in explicit_notice_type:
            return 'market_research'
        if any(token in explicit_notice_type for token in ['broad agency announcement', 'baa']):
            return 'baa'
        if any(token in explicit_notice_type for token in ['agency research announcement', 'ara']):
            return 'ara'
        if 'commercial solutions opening' in explicit_notice_type or explicit_notice_type == 'cso':
            return 'cso'
        if 'other transaction' in explicit_notice_type or explicit_notice_type == 'ota':
            return 'ota'
        if 'solicitation' in explicit_notice_type or explicit_notice_type in {'rfp', 'rfq', 'ifb'}:
            return 'solicitation'

    text = collect_text(record)

    if any(token in text for token in ['proposers day', 'proposer day']):
        return 'proposers_day'
    if any(token in text for token in ['industry day notice', 'industry day']):
        return 'industry_day'
    if any(token in text for token in ['draft rfp', 'draft request for proposal']):
        return 'draft_rfp'
    if any(token in text for token in ['broad agency announcement', ' agency announcement type ', 'baa announcement']) or re.search(r'\bbaa\b', text):
        return 'baa'
    if any(token in text for token in ['agency research announcement', 'ara announcement']) or re.search(r'\bara\b', text):
        return 'ara'
    if any(token in text for token in ['open call']):
        return 'open_call'
    if re.search(r'\b(cso)\b', text) or 'commercial solutions opening' in text:
        return 'cso'
    if re.search(r'\b(ota)\b', text) or any(token in text for token in ['other transaction', 'other transaction authority']):
        return 'ota'
    if any(token in text for token in ['market research notice', 'market research']) and not any(token in text for token in ['sources sought', 'rfi', 'industry day']):
        return 'market_research'
    if any(token in text for token in ['award notice', 'intent to award']):
        return 'award_notice'
    if any(token in text for token in ['request for information', ' rfi ', 'rfi #', 'rfi-']):
        return 'rfi'
    if any(token in text for token in ['source sought', 'sources sought']):
        return 'sources_sought'
    if any(token in text for token in ['request for proposal', 'request for quote', 'invitation for bid', 'combined synopsis/solicitation', 'presolicitation', 'pre-solicitation']):
        return 'solicitation'
    if re.search(r'\b(rfp|rfq|ifb)\b', text):
        return 'solicitation'
    if 'solicitation' in text:
        return 'solicitation'
    return 'other'


def extract_deadline(record: Dict[str, Any]) -> Optional[date]:
    for key in ['responseDeadLine', 'responseDeadline', 'archiveDate', 'dueDate', 'closeDate']:
        parsed = parse_date(record.get(key))
        if parsed:
            return parsed
    solicitation = record.get('solicitation')
    if isinstance(solicitation, dict):
        deadlines = solicitation.get('deadlines') or {}
        for key in ['response', 'offerReceipt', 'archiveDate']:
            parsed = parse_date(deadlines.get(key))
            if parsed:
                return parsed
    return None
