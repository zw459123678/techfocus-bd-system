import os
import socket
import time
from typing import List, Sequence, Tuple

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from app.common.config import GOOGLE_SERVICE_ACCOUNT_FILE, GOOGLE_SHEETS_SPREADSHEET_ID
from app.db.connection import get_db_conn
from app.integrations.google_sheets_support import HEADERS, is_core_or_unset_naics, row_indexes_for_recent_dates, to_cell, to_hyperlink_cell
from app.rules.rule_engine import get_core_naics

SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
]

SHEET_NAME = 'sam机会筛选'
ALL_GO_SHEET_NAME = '所有go'
ALL_OPPORTUNITIES_SHEET_NAME = '所有机会'
CORE_NAICS = get_core_naics()
TODAY_ROW_COLOR = {'red': 0.80, 'green': 0.93, 'blue': 0.82}
YESTERDAY_ROW_COLOR = {'red': 1.0, 'green': 0.89, 'blue': 0.68}
DEFAULT_ROW_COLOR = {'red': 1.0, 'green': 1.0, 'blue': 1.0}
GO_ORDER_SQL = """
ORDER BY
    CASE
        WHEN opportunities.go_last_changed_at::date = CURRENT_DATE THEN 0
        WHEN opportunities.go_last_changed_at::date = CURRENT_DATE - 1 THEN 1
        ELSE 2
    END,
    scores.total_score DESC NULLS LAST,
    opportunities.last_processed_at DESC NULLS LAST,
    opportunities.created_at DESC NULLS LAST
"""
ALL_OPPORTUNITIES_ORDER_SQL = """
ORDER BY
    CASE
        WHEN opportunities.first_seen_at::date = CURRENT_DATE THEN 0
        WHEN opportunities.first_seen_at::date = CURRENT_DATE - 1 THEN 1
        ELSE 2
    END,
    scores.total_score DESC NULLS LAST,
    opportunities.last_processed_at DESC NULLS LAST,
    opportunities.created_at DESC NULLS LAST
"""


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
            COALESCE(opportunities.proposal_pdf_remote_storage_url, ''),
            COALESCE(opportunities.proposal_remote_storage_url, ''),
            COALESCE(opportunities.agency, ''),
            COALESCE(opportunities.office, ''),
            COALESCE(opportunities.notice_type, ''),
            COALESCE(opportunities.naics_code, ''),
            COALESCE(opportunities.set_aside, ''),
            COALESCE(opportunities.posted_date::text, ''),
            COALESCE(opportunities.deadline::text, ''),
            COALESCE(opportunities.inactive_date::text, ''),
            COALESCE(opportunities.first_seen_at::date::text, ''),
            COALESCE(opportunities.go_first_detected_at::date::text, ''),
            COALESCE(opportunities.go_last_changed_at::date::text, ''),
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
            COALESCE(opportunities.go_type, ''),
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
    normalized_rows = []
    for row in rows:
        values = [to_cell(value) for value in row]
        values[3] = to_hyperlink_cell(values[3], 'PDF')
        values[4] = to_hyperlink_cell(values[4], 'DOCX')
        normalized_rows.append(values)
    return normalized_rows


def _fetch_rows_with_recent_dates(limit: int = 5000, where_sql: str = '', params: tuple = (), order_sql: str = '') -> Tuple[List[List[str]], List[str], List[str], List[str]]:
    conn = get_db_conn()
    cur = conn.cursor()
    query = f'''
        SELECT
            opportunities.notice_id,
            COALESCE(opportunities.url, ''),
            COALESCE(opportunities.title, ''),
            COALESCE(opportunities.proposal_pdf_remote_storage_url, ''),
            COALESCE(opportunities.proposal_remote_storage_url, ''),
            COALESCE(opportunities.agency, ''),
            COALESCE(opportunities.office, ''),
            COALESCE(opportunities.notice_type, ''),
            COALESCE(opportunities.naics_code, ''),
            COALESCE(opportunities.set_aside, ''),
            COALESCE(opportunities.posted_date::text, ''),
            COALESCE(opportunities.deadline::text, ''),
            COALESCE(opportunities.inactive_date::text, ''),
            COALESCE(opportunities.first_seen_at::date::text, ''),
            COALESCE(opportunities.go_first_detected_at::date::text, ''),
            COALESCE(opportunities.go_last_changed_at::date::text, ''),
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
            COALESCE(opportunities.go_type, ''),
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
            COALESCE(opportunities.last_processed_at::text, ''),
            COALESCE(opportunities.first_seen_at::date::text, ''),
            COALESCE(opportunities.go_first_detected_at::date::text, ''),
            COALESCE(opportunities.go_last_changed_at::date::text, '')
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
    normalized_rows = []
    first_seen_dates = []
    go_first_detected_dates = []
    go_last_changed_dates = []
    for row in rows:
        *row_values, first_seen, go_first_detected, go_last_changed = row
        values = [to_cell(value) for value in row_values]
        values[3] = to_hyperlink_cell(values[3], 'PDF')
        values[4] = to_hyperlink_cell(values[4], 'DOCX')
        normalized_rows.append(values)
        first_seen_dates.append(str(first_seen or ''))
        go_first_detected_dates.append(str(go_first_detected or ''))
        go_last_changed_dates.append(str(go_last_changed or ''))
    return normalized_rows, first_seen_dates, go_first_detected_dates, go_last_changed_dates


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
            valueInputOption='USER_ENTERED',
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


def _collapse_row_indexes(row_indexes: List[int]) -> List[Tuple[int, int]]:
    if not row_indexes:
        return []
    sorted_rows = sorted(set(row_indexes))
    ranges: List[Tuple[int, int]] = []
    start = prev = sorted_rows[0]
    for value in sorted_rows[1:]:
        if value == prev + 1:
            prev = value
            continue
        ranges.append((start, prev + 1))
        start = prev = value
    ranges.append((start, prev + 1))
    return ranges


def _apply_recent_row_colors(service, spreadsheet_id: str, sheet_id: int, column_count: int, row_count: int, recent_dates: List[str]):
    if sheet_id is None or row_count <= 0:
        return
    today_rows, yesterday_rows = row_indexes_for_recent_dates(recent_dates, data_row_offset=1)
    requests = [
        {
            'repeatCell': {
                'range': {
                    'sheetId': sheet_id,
                    'startRowIndex': 1,
                    'endRowIndex': row_count + 1,
                    'startColumnIndex': 0,
                    'endColumnIndex': column_count,
                },
                'cell': {
                    'userEnteredFormat': {
                        'backgroundColor': DEFAULT_ROW_COLOR,
                    }
                },
                'fields': 'userEnteredFormat.backgroundColor',
            }
        }
    ]
    for start, end in _collapse_row_indexes(yesterday_rows):
        requests.append(
            {
                'repeatCell': {
                    'range': {
                        'sheetId': sheet_id,
                        'startRowIndex': start,
                        'endRowIndex': end,
                        'startColumnIndex': 0,
                        'endColumnIndex': column_count,
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'backgroundColor': YESTERDAY_ROW_COLOR,
                        }
                    },
                    'fields': 'userEnteredFormat.backgroundColor',
                }
            }
        )
    for start, end in _collapse_row_indexes(today_rows):
        requests.append(
            {
                'repeatCell': {
                    'range': {
                        'sheetId': sheet_id,
                        'startRowIndex': start,
                        'endRowIndex': end,
                        'startColumnIndex': 0,
                        'endColumnIndex': column_count,
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'backgroundColor': TODAY_ROW_COLOR,
                        }
                    },
                    'fields': 'userEnteredFormat.backgroundColor',
                }
            }
        )
    _with_retry(
        f'apply recent row colors for sheet {sheet_id}',
        lambda: service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={'requests': requests},
        ).execute(),
    )


def sync_opportunities(limit: int = 5000) -> int:
    service = _build_service()

    go_rows, go_first_seen_dates, go_first_detected_dates, go_last_changed_dates = _fetch_rows_with_recent_dates(
        limit=limit,
        where_sql="WHERE COALESCE(opportunities.go_type, '') IN ('GO_BID', 'GO_CAPTURE') AND COALESCE(scores.total_score, 0) > 0",
        order_sql=GO_ORDER_SQL,
    )

    daily_go_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, SHEET_NAME)
    daily_go_values = [HEADERS] + go_rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, SHEET_NAME, daily_go_values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, daily_go_sheet_id, len(HEADERS))
    _apply_recent_row_colors(
        service,
        GOOGLE_SHEETS_SPREADSHEET_ID,
        daily_go_sheet_id,
        len(HEADERS),
        len(go_rows),
        go_last_changed_dates,
    )

    all_go_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_GO_SHEET_NAME)
    go_values = [HEADERS] + go_rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_GO_SHEET_NAME, go_values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, all_go_sheet_id, len(HEADERS))
    _apply_recent_row_colors(
        service,
        GOOGLE_SHEETS_SPREADSHEET_ID,
        all_go_sheet_id,
        len(HEADERS),
        len(go_rows),
        go_last_changed_dates,
    )

    all_opportunities_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_OPPORTUNITIES_SHEET_NAME)
    rows, first_seen_dates, _go_first_detected_dates, _go_last_changed_dates = _fetch_rows_with_recent_dates(
        limit=limit,
        where_sql="WHERE COALESCE(scores.total_score, 0) > 0",
        order_sql=ALL_OPPORTUNITIES_ORDER_SQL,
    )
    filtered_pairs = [
        (row, first_seen)
        for row, first_seen in zip(rows, first_seen_dates)
        if is_core_or_unset_naics(row[8], CORE_NAICS)
    ]
    rows = [row for row, _ in filtered_pairs]
    first_seen_dates = [first_seen for _, first_seen in filtered_pairs]
    values = [HEADERS] + rows
    _write_values(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_OPPORTUNITIES_SHEET_NAME, values)
    _format_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, all_opportunities_sheet_id, len(HEADERS))
    _apply_recent_row_colors(
        service,
        GOOGLE_SHEETS_SPREADSHEET_ID,
        all_opportunities_sheet_id,
        len(HEADERS),
        len(rows),
        first_seen_dates,
    )

    return len(rows)


if __name__ == '__main__':
    if not is_enabled():
        print('Google Sheets sync skipped: missing GOOGLE_SERVICE_ACCOUNT_FILE or GOOGLE_SHEETS_SPREADSHEET_ID')
    else:
        count = sync_opportunities()
        print(f'Synced {count} opportunity rows to Google Sheets.')
