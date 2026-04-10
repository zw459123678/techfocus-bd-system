import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Dict, List, Optional, Sequence, Tuple

import requests

from app.common.config import PIPELINE_MAX_WORKERS


DEFAULT_SEARCH_URL = 'https://api.sam.gov/opportunities/v2/search'
DEFAULT_USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
    'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
)

SUPPLEMENTAL_ENABLED = os.getenv('SAM_SUPPLEMENTAL_ENABLED', 'true').strip().lower() in {'1', 'true', 'yes', 'on'}
SUPPLEMENTAL_API_KEY = os.getenv('SAM_API_KEY', '').strip()
SUPPLEMENTAL_TIMEOUT = int(os.getenv('SAM_SUPPLEMENTAL_TIMEOUT_SECONDS', '10') or '10')
SUPPLEMENTAL_PAGE_SIZE = min(int(os.getenv('SAM_SUPPLEMENTAL_PAGE_SIZE', '1000') or '1000'), 1000)
SUPPLEMENTAL_MAX_PAGES = max(int(os.getenv('SAM_SUPPLEMENTAL_MAX_PAGES', '2') or '2'), 1)
SUPPLEMENTAL_MAX_WORKERS = max(int(os.getenv('SAM_SUPPLEMENTAL_MAX_WORKERS', '1') or '1'), 1)
SUPPLEMENTAL_BASE_DELAY = float(os.getenv('SAM_SUPPLEMENTAL_BASE_DELAY_SECONDS', '1.2') or '1.2')
SUPPLEMENTAL_POSTED_FROM = os.getenv('SAM_SUPPLEMENTAL_POSTED_FROM', '2026-01-01').strip()
SUPPLEMENTAL_POSTED_TO = os.getenv('SAM_SUPPLEMENTAL_POSTED_TO', '').strip()
SUPPLEMENTAL_MIN_VALUE = os.getenv('SAM_SUPPLEMENTAL_MIN_VALUE', '0').strip() or '0'
SUPPLEMENTAL_NAICS = [v.strip() for v in os.getenv('SAM_SUPPLEMENTAL_NAICS', '').split(',') if v.strip()]
SUPPLEMENTAL_SET_ASIDES = [v.strip() for v in os.getenv('SAM_SUPPLEMENTAL_SET_ASIDES', '8A,WOSB,SDVOSB,EDWOSB,HUBZone').split(',') if v.strip()]
SUPPLEMENTAL_KEYWORDS = [
    v.strip() for v in os.getenv(
        'SAM_SUPPLEMENTAL_KEYWORDS',
        'artificial intelligence,data analytics,data engineering,cloud,software development,systems integration,cybersecurity,zero trust,vulnerability assessment,digital modernization,platform engineering,devsecops,systems engineering,mission support,mission software,it support services,help desk,enterprise it,network operations,infrastructure support,service desk,grc,rmf,ato,automation,business intelligence,program management support,pmo support,technical writing'
    ).split(',') if v.strip()
]
SUPPLEMENTAL_MAX_COMBOS = max(int(os.getenv('SAM_SUPPLEMENTAL_MAX_COMBOS', '4') or '4'), 1)


def is_enabled() -> bool:
    return SUPPLEMENTAL_ENABLED and bool(SUPPLEMENTAL_API_KEY)


def _format_date_to_api_required(date_str: str) -> str:
    if not date_str:
        return ''
    try:
        value = date_str.strip()
        if 'T' in value:
            dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
        elif '/' in value:
            dt = datetime.strptime(value, '%m/%d/%Y')
            return value
        else:
            dt = datetime.strptime(value[:10], '%Y-%m-%d')
        return dt.strftime('%m/%d/%Y')
    except Exception:
        return ''


def _get_today_api_date() -> str:
    return datetime.utcnow().strftime('%m/%d/%Y')


def _parse_retry_after_header(retry_after_str: str) -> int:
    if not retry_after_str:
        return 3600
    value = retry_after_str.strip()
    if value.isdigit():
        return max(int(value), 1)
    try:
        retry_dt = parsedate_to_datetime(value)
        if retry_dt.tzinfo is None:
            wait_seconds = int((retry_dt - datetime.utcnow()).total_seconds())
        else:
            wait_seconds = int((retry_dt.timestamp() - datetime.utcnow().timestamp()))
        return max(wait_seconds, 60)
    except Exception:
        return 3600


def _normalize_set_aside_for_existing_pipeline(value: str) -> str:
    mapping = {
        'SDVOSB': 'SBA',
        'EDWOSB': 'WOSB',
        'HUBZONE': 'HZC',
        'WOSB': 'WOSB',
        '8A': '8(a)',
    }
    text = (value or '').strip()
    if not text:
        return ''
    return mapping.get(text.upper(), text)


def _headers() -> Dict[str, str]:
    return {
        'x-api-key': SUPPLEMENTAL_API_KEY,
        'User-Agent': DEFAULT_USER_AGENT,
        'Accept': 'application/json',
    }


def _build_request_params(keyword: str, set_aside: str, page: int) -> Dict[str, object]:
    posted_from = _format_date_to_api_required(SUPPLEMENTAL_POSTED_FROM)
    posted_to = _format_date_to_api_required(SUPPLEMENTAL_POSTED_TO) if SUPPLEMENTAL_POSTED_TO else _get_today_api_date()
    if not posted_from:
        raise ValueError('SAM supplemental fetch requires SAM_SUPPLEMENTAL_POSTED_FROM to be a valid date.')
    if not posted_to:
        raise ValueError('SAM supplemental fetch requires a valid postedTo date.')

    params: Dict[str, object] = {
        'postedFrom': posted_from,
        'postedTo': posted_to,
        'limit': SUPPLEMENTAL_PAGE_SIZE,
        'offset': page * SUPPLEMENTAL_PAGE_SIZE,
        'minValue': f"{float(SUPPLEMENTAL_MIN_VALUE):.2f}",
        'api_key': SUPPLEMENTAL_API_KEY,
    }
    if keyword:
        params['q'] = keyword
    if set_aside:
        params['setAside'] = set_aside
    if SUPPLEMENTAL_NAICS:
        params['naics'] = ','.join(SUPPLEMENTAL_NAICS)
    return params


def _safe_json(response: requests.Response) -> Dict:
    try:
        payload = response.json()
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def _send_request(params: Dict[str, object], attempts: int = 3) -> Dict:
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            time.sleep(SUPPLEMENTAL_BASE_DELAY)
            response = requests.get(
                DEFAULT_SEARCH_URL,
                params=params,
                headers=_headers(),
                timeout=SUPPLEMENTAL_TIMEOUT,
                verify=True,
            )
            if response.status_code == 429:
                retry_after = _parse_retry_after_header(response.headers.get('Retry-After', ''))
                body = response.text[:500]
                print(f'SAM supplemental fetch hit 429 quota/limit; skipping supplemental request immediately. retry_after={retry_after}s body={body}')
                return {}
            if response.status_code >= 400:
                body = response.text[:500]
                raise RuntimeError(f'SAM supplemental fetch failed with {response.status_code}: {body}')
            return _safe_json(response)
        except Exception as exc:
            last_error = exc
            message = str(exc).lower()
            if '429' in message or 'quota' in message or 'throttled' in message:
                print(f'SAM supplemental fetch got throttled; skipping supplemental request immediately: {exc}')
                return {}
            if isinstance(exc, requests.exceptions.Timeout):
                print(f'SAM supplemental fetch timed out; skipping supplemental request immediately: {exc}')
                return {}
            if isinstance(exc, requests.exceptions.ConnectionError):
                print(f'SAM supplemental fetch connection error; skipping supplemental request immediately: {exc}')
                return {}
            if attempt >= attempts:
                break
            backoff = min(2 ** attempt, 15)
            print(f'SAM supplemental fetch error ({attempt}/{attempts}): {exc}; retrying in {backoff}s...')
            time.sleep(backoff)
    if last_error:
        raise last_error
    return {}


def _extract_records(payload: Dict) -> Tuple[List[Dict], int]:
    items = payload.get('opportunitiesData') or payload.get('data') or []
    if not isinstance(items, list):
        items = []
    total_records = payload.get('totalRecords') or payload.get('totalrecords') or len(items)
    try:
        total_records = int(total_records)
    except Exception:
        total_records = len(items)
    return items, total_records


def _coalesce(*values):
    for value in values:
        if value not in (None, '', [], {}):
            return value
    return None


def _normalize_record(raw: Dict, keyword: str, set_aside: str) -> Optional[Dict]:
    notice_id = _coalesce(raw.get('noticeId'), raw.get('solicitationNumber'), raw.get('id'))
    if not notice_id:
        return None
    title = raw.get('title') or raw.get('opportunityTitle') or notice_id
    sam_url = raw.get('uiLink') or raw.get('samUrl') or f'https://sam.gov/opp/{notice_id}/view'
    normalized_set_aside = _coalesce(
        raw.get('typeOfSetAsideDescription'),
        raw.get('setAsideDescription'),
        raw.get('setAsideCode'),
        raw.get('setAside'),
        set_aside,
    ) or ''
    office = _coalesce(raw.get('office'), raw.get('officeName'))
    agency_name = _coalesce(raw.get('fullParentPathName'), raw.get('organizationPath'), raw.get('department'), raw.get('agencyName'))
    description = _coalesce(raw.get('description'), raw.get('synopsis')) or ''
    response_deadline = _coalesce(raw.get('responseDeadLine'), raw.get('responseDeadline'), raw.get('responseDate'))
    publish_date = _coalesce(raw.get('postedDate'), raw.get('publishDate'))
    modified_date = _coalesce(raw.get('modifiedDate'), raw.get('lastModifiedDate'))
    archive_date = _coalesce(raw.get('archiveDate'), raw.get('inactiveDate'))
    naics = _coalesce(raw.get('naicsCode'), raw.get('naics'))

    record = {
        '_id': notice_id,
        'solicitationNumber': notice_id,
        'title': title,
        'department': agency_name,
        'fullParentPathName': agency_name,
        'office': office,
        'noticeType': raw.get('noticeType') or raw.get('type') or raw.get('notice_type'),
        'type': raw.get('type') or raw.get('noticeType') or raw.get('notice_type'),
        'typeOfSetAsideDescription': normalized_set_aside,
        'setAsideCode': _normalize_set_aside_for_existing_pipeline(str(normalized_set_aside)),
        'naicsCode': naics if isinstance(naics, str) else '',
        'naics': naics if isinstance(naics, list) else ([naics] if naics else []),
        'publishDate': publish_date,
        'postedDate': publish_date,
        'modifiedDate': modified_date,
        'archiveDate': archive_date,
        'responseDate': response_deadline,
        'responseDeadline': response_deadline,
        'responseDeadLine': response_deadline,
        'uiLink': sam_url,
        'description': description,
        '_detail_record': raw,
        '_query_bundle': [f'supplemental:{keyword or "all"}'],
        '_query_set_aside_variant': [f'supplemental:{set_aside or "all"}'],
        '_supplemental_source': 'sam_v2_api',
    }

    contacts = raw.get('pointOfContact') or raw.get('pointOfContacts')
    if contacts:
        record['pointOfContacts'] = contacts if isinstance(contacts, list) else [contacts]
    place = raw.get('placeOfPerformance') or raw.get('placeOfPerformanceText')
    if place:
        record['placeOfPerformance'] = place
        record['placeOfPerformanceText'] = place if isinstance(place, str) else ''
    return record


def _fetch_combo(keyword: str, set_aside: str) -> Tuple[List[Dict], List[Tuple[str, str, int, int]]]:
    results: List[Dict] = []
    stats: List[Tuple[str, str, int, int]] = []
    seen = set()

    for page in range(SUPPLEMENTAL_MAX_PAGES):
        params = _build_request_params(keyword, set_aside, page)
        payload = _send_request(params)
        items, total_records = _extract_records(payload)
        new_count = 0
        for raw in items:
            normalized = _normalize_record(raw, keyword, set_aside)
            if not normalized:
                continue
            notice_id = normalized.get('_id')
            if not notice_id or notice_id in seen:
                continue
            seen.add(notice_id)
            results.append(normalized)
            new_count += 1
        stats.append((keyword or 'all', set_aside or 'all', len(items), new_count))
        next_offset = (page + 1) * SUPPLEMENTAL_PAGE_SIZE
        if not items or next_offset >= total_records:
            break
    return results, stats


def fetch_supplemental_results() -> Tuple[List[Dict], List[Tuple[str, str, int, int]]]:
    if not is_enabled():
        return [], []

    combos: List[Tuple[str, str]] = []
    keywords = SUPPLEMENTAL_KEYWORDS or ['']
    set_asides = SUPPLEMENTAL_SET_ASIDES or ['']
    for keyword in keywords:
        for set_aside in set_asides:
            combos.append((keyword, set_aside))
    combos = combos[:SUPPLEMENTAL_MAX_COMBOS]

    unique_results: Dict[str, Dict] = {}
    all_stats: List[Tuple[str, str, int, int]] = []

    with ThreadPoolExecutor(max_workers=min(SUPPLEMENTAL_MAX_WORKERS, max(1, len(combos)))) as executor:
        future_map = {executor.submit(_fetch_combo, keyword, set_aside): (keyword, set_aside) for keyword, set_aside in combos}
        for future in as_completed(future_map):
            keyword, set_aside = future_map[future]
            try:
                rows, stats = future.result()
            except Exception as exc:
                print(f'SAM supplemental combo failed [{keyword} | {set_aside}]: {exc}')
                all_stats.append((keyword or 'all', set_aside or 'all', 0, 0))
                continue
            all_stats.extend(stats)
            for record in rows:
                opp_id = record.get('_id') or record.get('solicitationNumber')
                if not opp_id:
                    continue
                existing = unique_results.get(opp_id)
                if not existing:
                    unique_results[opp_id] = record
                    continue
                for field in ('_query_bundle', '_query_set_aside_variant'):
                    existing.setdefault(field, [])
                    for value in record.get(field, []):
                        if value not in existing[field]:
                            existing[field].append(value)
                if not existing.get('description') and record.get('description'):
                    existing['description'] = record.get('description')
                if not existing.get('_detail_record') and record.get('_detail_record'):
                    existing['_detail_record'] = record.get('_detail_record')

    return list(unique_results.values()), all_stats
