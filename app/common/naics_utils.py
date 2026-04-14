import re
from typing import Any, Iterable, List


def _flatten_text(value: Any) -> str:
    if value is None:
        return ''
    if isinstance(value, dict):
        return ' '.join(_flatten_text(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return ' '.join(_flatten_text(v) for v in value)
    return str(value)


def _extract_direct_codes(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, dict):
        codes: List[str] = []
        for inner in value.values():
            codes.extend(_extract_direct_codes(inner))
        return _dedupe_keep_order(codes)
    if isinstance(value, (list, tuple, set)):
        codes: List[str] = []
        for inner in value:
            codes.extend(_extract_direct_codes(inner))
        return _dedupe_keep_order(codes)

    text = str(value).strip()
    if _looks_like_naics_code(text):
        return [text]
    return []


NAICS_RE = re.compile(r'\b(\d{6})\b')
NAICS_CONTEXT_RE = re.compile(
    r'(?i)(?:naics(?:\s+code)?(?:s)?(?:\s+under\s+consideration)?(?:\s+recommendation)?\s*[:#-]?\s*)([^\n\r]{0,200})'
)
NAICS_NEARBY_RE = re.compile(r'(?i)(?:north\s+american\s+industry\s+classification\s+system|naics)')


def _looks_like_naics_code(code: str) -> bool:
    return bool(re.fullmatch(r'\d{6}', str(code or '').strip())) and str(code or '').strip().startswith(('51', '54'))


def _dedupe_keep_order(values: Iterable[str]) -> List[str]:
    seen = set()
    out = []
    for v in values:
        if not v or v in seen:
            continue
        seen.add(v)
        out.append(v)
    return out


def extract_naics_candidates(value: Any) -> List[str]:
    direct_codes = _extract_direct_codes(value)
    if direct_codes:
        return direct_codes

    text = _flatten_text(value)
    if not text:
        return []

    matches: List[str] = []

    for m in NAICS_CONTEXT_RE.finditer(text):
        snippet = m.group(1) or ''
        matches.extend(code for code in NAICS_RE.findall(snippet) if _looks_like_naics_code(code))

    if matches:
        return _dedupe_keep_order(matches)

    if not NAICS_NEARBY_RE.search(text):
        return []

    for code in NAICS_RE.findall(text):
        if _looks_like_naics_code(code):
            matches.append(code)

    return _dedupe_keep_order(matches)


def format_naics_candidates(value: Any) -> str:
    return ', '.join(extract_naics_candidates(value))
