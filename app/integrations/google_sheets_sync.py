import os
import socket
import time
from dataclasses import dataclass
from datetime import date
from typing import List, Sequence, Tuple

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from app.common.config import GOOGLE_SERVICE_ACCOUNT_FILE, GOOGLE_SHEETS_SPREADSHEET_ID
from app.db.connection import get_db_conn
from app.integrations.google_sheets_support import HEADERS, column_letter, is_core_or_unset_naics, to_cell, to_hyperlink_cell
from app.rules.rule_engine import get_core_naics

SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive',
]

ALL_GO_SHEET_NAME = '所有go'
ALL_OPPORTUNITIES_SHEET_NAME = '所有机会'
CORE_NAICS = get_core_naics()
TODAY_ROW_COLOR = {'red': 0.80, 'green': 0.93, 'blue': 0.82}
YESTERDAY_ROW_COLOR = {'red': 1.0, 'green': 0.89, 'blue': 0.68}
DEFAULT_ROW_COLOR = {'red': 1.0, 'green': 1.0, 'blue': 1.0}
CRAWLED_AT_ORDER_SQL = """
ORDER BY
    opportunities.first_seen_at::date DESC NULLS LAST,
    scores.total_score DESC NULLS LAST,
    opportunities.last_processed_at DESC NULLS LAST,
    opportunities.created_at DESC NULLS LAST
"""


@dataclass(frozen=True)
class SheetSyncResult:
    sheet_name: str
    candidate_rows: int
    existing_rows: int
    inserted_rows: int
    backfilled_cells: int
    header_written: bool


@dataclass(frozen=True)
class GoogleSheetsSyncResult:
    spreadsheet_id: str
    sheet_results: Tuple[SheetSyncResult, ...]

    @property
    def candidate_rows(self) -> int:
        return sum(result.candidate_rows for result in self.sheet_results)

    @property
    def inserted_rows(self) -> int:
        return sum(result.inserted_rows for result in self.sheet_results)

    @property
    def backfilled_cells(self) -> int:
        return sum(result.backfilled_cells for result in self.sheet_results)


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
            COALESCE(opportunities.first_seen_at::date::text, ''),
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
            COALESCE(opportunities.poc2_phone, '')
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
        values[4] = to_hyperlink_cell(values[4], 'PDF')
        values[5] = to_hyperlink_cell(values[5], 'DOCX')
        normalized_rows.append(values)
    return normalized_rows


def _fetch_rows_with_recent_dates(limit: int = 5000, where_sql: str = '', params: tuple = (), order_sql: str = '') -> Tuple[List[List[str]], List[str], List[str], List[str]]:
    conn = get_db_conn()
    cur = conn.cursor()
    query = f'''
        SELECT
            COALESCE(opportunities.first_seen_at::date::text, ''),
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
        values[4] = to_hyperlink_cell(values[4], 'PDF')
        values[5] = to_hyperlink_cell(values[5], 'DOCX')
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


def _ensure_headers(service, spreadsheet_id: str, sheet_name: str):
    resp = _with_retry(
        f'read header for {sheet_name}',
        lambda: service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!1:1',
        ).execute(),
    )
    values = resp.get('values', [])
    current = values[0] if values else []
    if current[:len(HEADERS)] == HEADERS:
        return False
    _with_retry(
        f'write header for {sheet_name}',
        lambda: service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!A1',
            valueInputOption='USER_ENTERED',
            body={'values': [HEADERS]},
        ).execute(),
    )
    return True


def _existing_notice_rows(service, spreadsheet_id: str, sheet_name: str) -> dict:
    notice_column = column_letter(HEADERS.index('notice_id'))
    resp = _with_retry(
        f'read existing notice ids for {sheet_name}',
        lambda: service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!{notice_column}2:{notice_column}',
        ).execute(),
    )
    rows = {}
    for offset, row in enumerate(resp.get('values', []), start=2):
        if row and row[0]:
            rows[str(row[0]).strip()] = offset
    return rows


def _insert_rows_after_header(service, spreadsheet_id: str, sheet_id: int, sheet_name: str, rows: Sequence[Sequence[str]]):
    if not rows:
        return
    _with_retry(
        f'insert new rows for {sheet_name}',
        lambda: service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={
                'requests': [
                    {
                        'insertDimension': {
                            'range': {
                                'sheetId': sheet_id,
                                'dimension': 'ROWS',
                                'startIndex': 1,
                                'endIndex': 1 + len(rows),
                            },
                            'inheritFromBefore': False,
                        }
                    }
                ]
            },
        ).execute(),
    )
    _apply_new_row_colors(service, spreadsheet_id, sheet_id, len(HEADERS), rows)
    end_column = column_letter(len(HEADERS) - 1)
    _with_retry(
        f'write new rows for {sheet_name}',
        lambda: service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!A2:{end_column}{1 + len(rows)}',
            valueInputOption='USER_ENTERED',
            body={'values': rows},
        ).execute(),
    )


def _read_existing_column_values_by_row(service, spreadsheet_id: str, sheet_name: str, column_name: str) -> dict:
    column = column_letter(HEADERS.index(column_name))
    resp = _with_retry(
        f'read existing {column_name} cells for {sheet_name}',
        lambda: service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=f'{sheet_name}!{column}2:{column}',
        ).execute(),
    )
    return {
        row_number: (row[0] if row else '')
        for row_number, row in enumerate(resp.get('values', []), start=2)
    }


def _column_update_values(sheet_name: str, rows_by_number: dict, column_name: str, row_values: dict, existing_values_by_row: dict = None):
    column = column_letter(HEADERS.index(column_name))
    data = []
    existing_values_by_row = existing_values_by_row or {}
    for notice_id, row_number in rows_by_number.items():
        if notice_id not in row_values:
            continue
        if not str(row_values[notice_id] or '').strip():
            continue
        if str(existing_values_by_row.get(row_number) or '').strip():
            continue
        data.append({
            'range': f'{sheet_name}!{column}{row_number}',
            'values': [[row_values[notice_id]]],
        })
    return data


def _backfill_existing_cells(service, spreadsheet_id: str, sheet_name: str, rows_by_number: dict, rows_by_notice_id: dict) -> int:
    if not rows_by_number:
        return 0
    value_ranges = []
    columns_to_backfill = [
        ('proposal_pdf_link', 4),
        ('proposal_docx_link', 5),
    ]
    for column_name, row_index in columns_to_backfill:
        existing_values_by_row = _read_existing_column_values_by_row(service, spreadsheet_id, sheet_name, column_name)
        row_values = {
            notice_id: row[row_index]
            for notice_id, row in rows_by_notice_id.items()
            if notice_id in rows_by_number
        }
        value_ranges.extend(_column_update_values(sheet_name, rows_by_number, column_name, row_values, existing_values_by_row))
    if not value_ranges:
        return 0
    _with_retry(
        f'backfill existing cells for {sheet_name}',
        lambda: service.spreadsheets().values().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={
                'valueInputOption': 'USER_ENTERED',
                'data': value_ranges,
            },
        ).execute(),
    )
    return len(value_ranges)


def _sync_incremental_sheet(service, spreadsheet_id: str, sheet_id: int, sheet_name: str, rows: Sequence[Sequence[str]], recent_dates: List[str]) -> SheetSyncResult:
    header_written = _ensure_headers(service, spreadsheet_id, sheet_name)
    existing_rows = _existing_notice_rows(service, spreadsheet_id, sheet_name)
    rows_by_notice_id = {str(row[1]).strip(): row for row in rows if len(row) > 1 and str(row[1]).strip()}
    new_rows = [row for row in rows if len(row) > 1 and str(row[1]).strip() not in existing_rows]
    _insert_rows_after_header(service, spreadsheet_id, sheet_id, sheet_name, new_rows)

    adjusted_existing_rows = {
        notice_id: row_number + len(new_rows)
        for notice_id, row_number in existing_rows.items()
    }
    backfilled_cells = _backfill_existing_cells(service, spreadsheet_id, sheet_name, adjusted_existing_rows, rows_by_notice_id)
    if header_written:
        _format_sheet(service, spreadsheet_id, sheet_id, len(HEADERS))
    return SheetSyncResult(
        sheet_name=sheet_name,
        candidate_rows=len(rows),
        existing_rows=len(existing_rows),
        inserted_rows=len(new_rows),
        backfilled_cells=backfilled_cells,
        header_written=header_written,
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


def _background_for_crawled_at(crawled_at: str) -> dict:
    try:
        crawled_date = date.fromisoformat((crawled_at or '').strip()[:10])
    except Exception:
        return DEFAULT_ROW_COLOR
    if crawled_date.toordinal() % 2 == 1:
        return TODAY_ROW_COLOR
    return YESTERDAY_ROW_COLOR


def _apply_new_row_colors(service, spreadsheet_id: str, sheet_id: int, column_count: int, rows: Sequence[Sequence[str]]):
    if sheet_id is None or not rows:
        return
    requests = []
    for offset, row in enumerate(rows):
        color = _background_for_crawled_at(row[HEADERS.index('crawled_at')] if row else '')
        start = 1 + offset
        requests.append(
            {
                'repeatCell': {
                    'range': {
                        'sheetId': sheet_id,
                        'startRowIndex': start,
                        'endRowIndex': start + 1,
                        'startColumnIndex': 0,
                        'endColumnIndex': column_count,
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'backgroundColor': color,
                        }
                    },
                    'fields': 'userEnteredFormat.backgroundColor',
                }
            }
        )
    if not requests:
        return
    _with_retry(
        f'apply new row colors for sheet {sheet_id}',
        lambda: service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={'requests': requests},
        ).execute(),
    )


def sync_opportunities(limit: int = 5000) -> GoogleSheetsSyncResult:
    service = _build_service()

    go_rows, go_first_seen_dates, go_first_detected_dates, go_last_changed_dates = _fetch_rows_with_recent_dates(
        limit=limit,
        where_sql="WHERE COALESCE(opportunities.go_type, '') IN ('GO_BID', 'GO_CAPTURE') AND COALESCE(scores.total_score, 0) > 0",
        order_sql=CRAWLED_AT_ORDER_SQL,
    )

    all_go_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_GO_SHEET_NAME)
    all_go_result = _sync_incremental_sheet(
        service,
        GOOGLE_SHEETS_SPREADSHEET_ID,
        all_go_sheet_id,
        ALL_GO_SHEET_NAME,
        go_rows,
        go_first_seen_dates,
    )

    all_opportunities_sheet_id = _ensure_sheet(service, GOOGLE_SHEETS_SPREADSHEET_ID, ALL_OPPORTUNITIES_SHEET_NAME)
    rows, first_seen_dates, _go_first_detected_dates, _go_last_changed_dates = _fetch_rows_with_recent_dates(
        limit=limit,
        where_sql="WHERE COALESCE(scores.total_score, 0) > 0",
        order_sql=CRAWLED_AT_ORDER_SQL,
    )
    filtered_pairs = [
        (row, first_seen)
        for row, first_seen in zip(rows, first_seen_dates)
        if is_core_or_unset_naics(row[9], CORE_NAICS)
    ]
    rows = [row for row, _ in filtered_pairs]
    first_seen_dates = [first_seen for _, first_seen in filtered_pairs]
    all_opportunities_result = _sync_incremental_sheet(
        service,
        GOOGLE_SHEETS_SPREADSHEET_ID,
        all_opportunities_sheet_id,
        ALL_OPPORTUNITIES_SHEET_NAME,
        rows,
        first_seen_dates,
    )

    return GoogleSheetsSyncResult(
        spreadsheet_id=GOOGLE_SHEETS_SPREADSHEET_ID,
        sheet_results=(all_go_result, all_opportunities_result),
    )


if __name__ == '__main__':
    if not is_enabled():
        print('Google Sheets sync skipped: missing GOOGLE_SERVICE_ACCOUNT_FILE or GOOGLE_SHEETS_SPREADSHEET_ID')
    else:
        result = sync_opportunities()
        sheet_parts = [
            (
                f'{sheet.sheet_name}: checked={sheet.candidate_rows}, '
                f'new_rows={sheet.inserted_rows}, proposal_cells_backfilled={sheet.backfilled_cells}'
            )
            for sheet in result.sheet_results
        ]
        print(f'Google Sheets sync complete: {"; ".join(sheet_parts)}.')
