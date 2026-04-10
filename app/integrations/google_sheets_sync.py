import os
import socket
import time
from datetime import date
from typing import List, Sequence

from app.go_visibility_policy import can_surface_go_today

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from app.common.config import GOOGLE_SERVICE_ACCOUNT_FILE, GOOGLE_SHEETS_SPREADSHEET_ID
from app.pipeline.pipeline_runtime import get_db_conn

SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
]

SHEET_NAME = 'sam机会筛选'
ALL_GO_SHEET_NAME = '所有go'
ALL_OPPORTUNITIES_SHEET_NAME = '所有机会'
HEADERS = [
    'notice_id',
    'url',
    'title',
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


def is_enabled() -> bool:
    return bool(GOOGLE_SERVICE_ACCOUNT_FILE and GOOGLE_SHEETS_SPREADSHEET_ID)


def _with_retry(label: str, func, attempts: int = 2, delay_seconds: int = 3):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except socket.timeout as exc:
            last_error = exc
        except Exception as exc:
            message = str(exc).lower()
            if 'timed out' not in message and 'timeout' not in message and 'temporarily unavailable' not in message:
                raise
            last_error = exc
        if attempt >= attempts:
            break
        print(f'Google Sheets {label} timed out ({attempt}/{attempts}); retrying in {delay_seconds}s...')
        time.sleep(delay_seconds)
    raise last_error


def _build_service():
    if not GOOGLE_SERVICE_ACCOUNT_FILE:
        raise RuntimeError('GOOGLE_SERVICE_ACCOUNT_FILE is not configured.')
    if not GOOGLE_SHEETS_SPREADSHEET_ID:
        raise RuntimeError('GOOGLE_SHEETS_SPREADSHEET_ID is not configured.')
    credentials = Credentials.from_service_account_file(GOOGLE_SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return build('sheets', 'v4', credentials=credentials, cache_discovery=False)


def _fetch_rows(limit: int = 5000, where_sql: str = '', params: tuple = (), order_sql: str = '') -> List[List[str]]:
    conn = get_db_conn()
    cur = conn.cursor()
    query = f'''
        SELECT
            opportunities.notice_id,
            COALESCE(opportunities.url, ''),
            COALESCE(opportunities.title, ''),
            COALESCE(opportunities.agency, ''),
            COALESCE(opportunities.office, ''),
            COALESCE(opportunities.notice_type, ''),
            COALESCE(opportunities.naics_code, ''),
            COALESCE(opportunities.set_aside, ''),
            COALESCE(opportunities.posted_date::text, ''),
            COALESCE(opportunities.deadline::text, ''),
            COALESCE(opportunities.inactive_date::text, ''),
            COALESCE(scores.total_score::text, ''),
            COALESCE(
                CONCAT(
                    'fit:', COALESCE(scores.fit_score::text, '0'),
                    ' | access:', COALESCE(scores.access_score::text, '0'),
                    ' | agency:', COALESCE(scores.agency_fit_score::text, '0'),
                    ' | timing:', COALESCE(scores.timing_score::text, '0'),
                    ' | competition:', COALESCE(scores.competition_score::text, '0'),
                    ' | contract:', COALESCE(scores.contract_type_score::text, '0'),
                    ' | strategic:', COALESCE(scores.strategic_score::text, '0'),
                    ' | win:', COALESCE(scores.win_probability, '')
                ),
                ''
            ),
            COALESCE(scores.reason, ''),
            COALESCE(opportunities.last_recommendation, opportunities.go_type, ''),
            COALESCE(opportunities.tier, ''),
            COALESCE(opportunities.workflow_json, ''),
            COALESCE(opportunities.workflow_status, ''),
            COALESCE(opportunities.proposal_status, ''),
            COALESCE(opportunities.submission_status, ''),
            COALESCE(opportunities.contact_address, ''),
            COALESCE(opportunities.poc_name, ''),
            COALESCE(opportunities.poc_email, ''),
            COALESCE(opportunities.poc_phone, ''),
            COALESCE(opportunities.poc2_name, ''),
            COALESCE(opportunities.poc2_email, ''),
            COALESCE(opportunities.poc2_phone, ''),
            COALESCE(opportunities.last_processed_at::text, '')
        FROM opportunities
        JOIN opportunity_scores scores ON scores.notice_id = opportunities.notice_id
        {where_sql}
        {order_sql or 'ORDER BY opportunities.last_processed_at DESC NULLS LAST, opportunities.created_at DESC NULLS LAST'}
        LIMIT %s
    '''
    cur.execute(query, (*params, limit))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [[_to_cell(value) for value in row] for row in rows]


def _filter_daily_go_rows(rows: List[List[str]]) -> List[List[str]]:
    today_str = date.today().isoformat()
    filtered = []
    for row in rows:
        notice_type = row[5]
        deadline_text = row[9]
        inactive_date_text = row[10]
        recommendation = row[14]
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


def _to_cell(value) -> str:
    if value is None:
        return ''
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith('{') and stripped.endswith('}'):
            try:
                payload = __import__('json').loads(stripped)
                if isinstance(payload, dict) and payload.get('package_type'):
                    return str(payload.get('package_type'))
            except Exception:
                pass
    return str(value)


def _ensure_sheet(service, spreadsheet_id: str, title: str):
    spreadsheet = _with_retry(
        f'get sheet metadata for {title}',
        lambda: service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute(),
    )
    sheets = spreadsheet.get('sheets', [])
    for sheet in sheets:
        props = sheet.get('properties', {})
        if props.get('title') == title:
            return props.get('sheetId')

    body = {'requests': [{'addSheet': {'properties': {'title': title}}}]}
    resp = _with_retry(
        f'create sheet {title}',
        lambda: service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body=body).execute(),
    )
    replies = resp.get('replies', [])
    if replies:
        return replies[0].get('addSheet', {}).get('properties', {}).get('sheetId')
    return None


def _write_values(service, spreadsheet_id: str, sheet_name: str, values: Sequence[Sequence[str]]):
    body = {'values': values}
    _with_retry(
        f'clear values for {sheet_name}',
        lambda: service.spreadsheets().values().clear(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!A:AZ',
            body={},
        ).execute(),
    )
    _with_retry(
        f'update values for {sheet_name}',
        lambda: service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!A1',
            valueInputOption='RAW',
            body=body,
        ).execute(),
    )


def _format_sheet(service, spreadsheet_id: str, sheet_id: int, column_count: int):
    if sheet_id is None:
        return
    requests = [
        {
            'updateSheetProperties': {
                'properties': {
                    'sheetId': sheet_id,
                    'gridProperties': {
                        'frozenRowCount': 1,
                    },
                },
                'fields': 'gridProperties.frozenRowCount',
            }
        },
        {
            'setBasicFilter': {
                'filter': {
                    'range': {
                        'sheetId': sheet_id,
                        'startRowIndex': 0,
                        'startColumnIndex': 0,
                        'endColumnIndex': column_count,
                    }
                }
            }
        },
    ]
    _with_retry(
        f'format sheet {sheet_id}',
        lambda: service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={'requests': requests},
        ).execute(),
    )


def sync_opportunities(limit: int = 5000) -> int:
    service = _build_service()

    daily_go_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, SHEET_NAME)
    daily_go_rows = _fetch_rows(
        limit=limit,
        where_sql="""
            WHERE opportunities.go_first_detected_at >= CURRENT_DATE
              AND COALESCE(opportunities.last_recommendation, '') = 'GO'
              AND COALESCE(scores.total_score, 0) > 0
        """,
        order_sql="ORDER BY scores.total_score DESC NULLS LAST, opportunities.deadline ASC NULLS LAST, opportunities.last_processed_at DESC NULLS LAST",
    )
    daily_go_rows = _filter_daily_go_rows(daily_go_rows)
    daily_go_values = [HEADERS] + daily_go_rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, SHEET_NAME, daily_go_values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, daily_go_sheet_id, len(HEADERS))

    all_go_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_GO_SHEET_NAME)
    go_rows = _fetch_rows(
        limit=limit,
        where_sql="WHERE COALESCE(opportunities.last_recommendation, opportunities.go_type, '') = 'GO' AND COALESCE(scores.total_score, 0) > 0",
        order_sql="ORDER BY scores.total_score DESC NULLS LAST, opportunities.deadline ASC NULLS LAST, opportunities.last_processed_at DESC NULLS LAST",
    )
    go_values = [HEADERS] + go_rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_GO_SHEET_NAME, go_values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, all_go_sheet_id, len(HEADERS))

    all_opportunities_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_OPPORTUNITIES_SHEET_NAME)
    rows = _fetch_rows(limit=limit, where_sql="WHERE COALESCE(scores.total_score, 0) > 0")
    values = [HEADERS] + rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_OPPORTUNITIES_SHEET_NAME, values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, all_opportunities_sheet_id, len(HEADERS))

    return len(rows)


if __name__ == '__main__':
    if not is_enabled():
        print('Google Sheets sync skipped: missing GOOGLE_SERVICE_ACCOUNT_FILE or GOOGLE_SHEETS_SPREADSHEET_ID')
    else:
        count = sync_opportunities()
        print(f'Synced {count} opportunity rows to Google Sheets.')
