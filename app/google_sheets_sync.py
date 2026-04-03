import os
from typing import List, Sequence

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from app.config import GOOGLE_SERVICE_ACCOUNT_FILE, GOOGLE_SHEETS_SPREADSHEET_ID
from app.pipeline_runtime import get_db_conn

SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
]

SHEET_NAME = 'Opportunities'
GO_PIPELINE_SHEET_NAME = 'GO Pipeline'
HEADERS = [
    'notice_id',
    'title',
    'agency',
    'office',
    'notice_type',
    'naics_code',
    'set_aside',
    'posted_date',
    'deadline',
    'recommendation',
    'go_type',
    'tier',
    'package_type',
    'workflow_status',
    'proposal_status',
    'submission_status',
    'url',
    'last_processed_at',
]


def is_enabled() -> bool:
    return bool(GOOGLE_SERVICE_ACCOUNT_FILE and GOOGLE_SHEETS_SPREADSHEET_ID)


def _build_service():
    if not GOOGLE_SERVICE_ACCOUNT_FILE:
        raise RuntimeError('GOOGLE_SERVICE_ACCOUNT_FILE is not configured.')
    if not GOOGLE_SHEETS_SPREADSHEET_ID:
        raise RuntimeError('GOOGLE_SHEETS_SPREADSHEET_ID is not configured.')
    credentials = Credentials.from_service_account_file(GOOGLE_SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return build('sheets', 'v4', credentials=credentials, cache_discovery=False)


def _fetch_rows(limit: int = 5000, where_sql: str = '', params: tuple = ()) -> List[List[str]]:
    conn = get_db_conn()
    cur = conn.cursor()
    query = f'''
        SELECT
            notice_id,
            COALESCE(title, ''),
            COALESCE(agency, ''),
            COALESCE(office, ''),
            COALESCE(notice_type, ''),
            COALESCE(naics_code, ''),
            COALESCE(set_aside, ''),
            COALESCE(posted_date::text, ''),
            COALESCE(deadline::text, ''),
            COALESCE(last_recommendation, ''),
            COALESCE(go_type, ''),
            COALESCE(tier, ''),
            COALESCE(workflow_json, ''),
            COALESCE(workflow_status, ''),
            COALESCE(proposal_status, ''),
            COALESCE(submission_status, ''),
            COALESCE(url, ''),
            COALESCE(last_processed_at::text, '')
        FROM opportunities
        {where_sql}
        ORDER BY last_processed_at DESC NULLS LAST, created_at DESC NULLS LAST
        LIMIT %s
    '''
    cur.execute(query, (*params, limit))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [[_to_cell(value) for value in row] for row in rows]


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
    spreadsheet = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    sheets = spreadsheet.get('sheets', [])
    for sheet in sheets:
        props = sheet.get('properties', {})
        if props.get('title') == title:
            return props.get('sheetId')

    body = {'requests': [{'addSheet': {'properties': {'title': title}}}]}
    resp = service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body=body).execute()
    replies = resp.get('replies', [])
    if replies:
        return replies[0].get('addSheet', {}).get('properties', {}).get('sheetId')
    return None


def _write_values(service, spreadsheet_id: str, sheet_name: str, values: Sequence[Sequence[str]]):
    body = {'values': values}
    service.spreadsheets().values().clear(
        spreadsheetId=spreadsheet_id,
        range=f'{sheet_name}!A:Z',
        body={},
    ).execute()
    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=f'{sheet_name}!A1',
        valueInputOption='RAW',
        body=body,
    ).execute()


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
    service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={'requests': requests},
    ).execute()


def sync_opportunities(limit: int = 5000) -> int:
    service = _build_service()

    opportunities_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, SHEET_NAME)
    rows = _fetch_rows(limit=limit)
    values = [HEADERS] + rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, SHEET_NAME, values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, opportunities_sheet_id, len(HEADERS))

    go_pipeline_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, GO_PIPELINE_SHEET_NAME)
    go_rows = _fetch_rows(
        limit=limit,
        where_sql="WHERE last_recommendation IN ('GO', 'WATCH') OR go_type IN ('GO_CAPTURE', 'GO_BID', 'GO_INTEL', 'WATCH')",
    )
    go_values = [HEADERS] + go_rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, GO_PIPELINE_SHEET_NAME, go_values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, go_pipeline_sheet_id, len(HEADERS))

    return len(rows)


if __name__ == '__main__':
    if not is_enabled():
        print('Google Sheets sync skipped: missing GOOGLE_SERVICE_ACCOUNT_FILE or GOOGLE_SHEETS_SPREADSHEET_ID')
    else:
        count = sync_opportunities()
        print(f'Synced {count} opportunity rows to Google Sheets.')
