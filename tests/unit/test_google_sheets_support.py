from pathlib import Path

from app.integrations.google_sheets_support import HEADERS, column_letter, filter_daily_go_rows, is_core_or_unset_naics, row_indexes_for_recent_dates, to_cell, to_hyperlink_cell
from app.integrations.google_sheets_sync import (
    DEFAULT_ROW_COLOR,
    GoogleSheetsSyncResult,
    SheetSyncResult,
    TODAY_ROW_COLOR,
    YESTERDAY_ROW_COLOR,
    _background_for_crawled_at,
    _column_update_values,
)


def _sheet_row(**overrides):
    row = [""] * len(HEADERS)
    for key, value in overrides.items():
        row[HEADERS.index(key)] = value
    return row


def test_to_cell_extracts_package_type_from_workflow_json():
    assert to_cell('{"package_type":"fast_bid"}') == "fast_bid"
    assert to_cell(None) == ""


def test_filter_daily_go_rows_applies_visibility_policy(monkeypatch):
    monkeypatch.setattr(
        "app.integrations.google_sheets_support.can_surface_go_today",
        lambda **kwargs: (kwargs["recommendation"] in {"GO", "GO_CAPTURE"}, "not-go"),
    )

    rows = [
        _sheet_row(notice_id="notice-1", notice_type="sources_sought", deadline="2026-05-01", go_type="GO"),
        _sheet_row(notice_id="notice-2", notice_type="sources_sought", deadline="2026-05-01", go_type="GO_CAPTURE"),
        _sheet_row(notice_id="notice-3", notice_type="sources_sought", deadline="2026-05-01", go_type="WATCH"),
    ]

    filtered = filter_daily_go_rows(rows)

    assert filtered == [rows[0], rows[1]]


def test_headers_place_crawled_at_first():
    assert HEADERS[0] == "crawled_at"
    assert HEADERS[1] == "notice_id"


def test_headers_place_pdf_link_before_docx_link():
    assert HEADERS.index("proposal_pdf_link") == HEADERS.index("proposal_docx_link") - 1


def test_headers_keep_only_external_date_fields_after_inactive_date():
    assert HEADERS.index("deadline") == HEADERS.index("inactive_date") - 1
    assert "first_seen_at" not in HEADERS
    assert "go_first_detected_at" not in HEADERS
    assert "go_last_changed_at" not in HEADERS
    assert "last_processed_at" not in HEADERS


def test_to_hyperlink_cell_returns_formula_with_label():
    assert (
        to_hyperlink_cell("https://example.com/file.pdf", "PDF")
        == '=HYPERLINK("https://example.com/file.pdf","PDF")'
    )
    assert to_hyperlink_cell("", "PDF") == ""


def test_to_hyperlink_cell_supports_sam_label():
    assert (
        to_hyperlink_cell("https://sam.gov/opp/example/view", "SAM")
        == '=HYPERLINK("https://sam.gov/opp/example/view","SAM")'
    )


def test_column_letter_converts_zero_based_indexes():
    assert column_letter(0) == "A"
    assert column_letter(25) == "Z"
    assert column_letter(26) == "AA"
    assert column_letter(29) == "AD"


def test_column_update_values_uses_explicit_sheet_range():
    values = _column_update_values(
        "所有go",
        {"notice-1": 12, "notice-2": 18},
        "proposal_pdf_link",
        {"notice-1": '=HYPERLINK("https://example.com/a.pdf","PDF")'},
    )

    assert values == [
        {
            "range": "所有go!E12",
            "values": [['=HYPERLINK("https://example.com/a.pdf","PDF")']],
        }
    ]


def test_column_update_values_only_backfills_empty_existing_cells():
    values = _column_update_values(
        "所有go",
        {"notice-1": 12, "notice-2": 18, "notice-3": 19},
        "proposal_pdf_link",
        {
            "notice-1": '=HYPERLINK("https://example.com/a.pdf","PDF")',
            "notice-2": '=HYPERLINK("https://example.com/b.pdf","PDF")',
            "notice-3": "",
        },
        {
            12: "",
            18: '=HYPERLINK("https://existing.example.com/b.pdf","PDF")',
        },
    )

    assert values == [
        {
            "range": "所有go!E12",
            "values": [['=HYPERLINK("https://example.com/a.pdf","PDF")']],
        }
    ]


def test_new_row_background_color_alternates_by_crawled_at_date():
    today_color = _background_for_crawled_at("2026-04-17")
    yesterday_color = _background_for_crawled_at("2026-04-16")

    assert today_color == TODAY_ROW_COLOR
    assert yesterday_color == YESTERDAY_ROW_COLOR
    assert today_color != yesterday_color
    assert _background_for_crawled_at("") == DEFAULT_ROW_COLOR


def test_google_sheets_sync_result_summarizes_actual_mutations():
    result = GoogleSheetsSyncResult(
        spreadsheet_id="sheet-1",
        sheet_results=(
            SheetSyncResult("所有go", candidate_rows=3, existing_rows=2, inserted_rows=1, backfilled_cells=2, header_written=False),
            SheetSyncResult("所有机会", candidate_rows=10, existing_rows=10, inserted_rows=0, backfilled_cells=1, header_written=False),
        ),
    )

    assert result.candidate_rows == 13
    assert result.inserted_rows == 1
    assert result.backfilled_cells == 3


def test_google_sheets_sync_does_not_use_destructive_sheet_operations():
    source = Path("app/integrations/google_sheets_sync.py").read_text(encoding="utf-8")

    assert "deleteSheet" not in source
    assert ".values().clear(" not in source


def test_pipeline_google_sheets_log_does_not_claim_rows_updated():
    source = Path("app/pipeline/pipeline.py").read_text(encoding="utf-8")

    assert "rows updated" not in source
    assert "new_rows" in source
    assert "proposal_cells_backfilled" in source


def test_is_core_or_unset_naics_filters_explicit_non_core_codes():
    core = ["541511", "541512", "541513", "541519", "541715", "518210"]
    assert is_core_or_unset_naics("", core) is True
    assert is_core_or_unset_naics("541519", core) is True
    assert is_core_or_unset_naics("541519, 335311", core) is True
    assert is_core_or_unset_naics("335311", core) is False


def test_row_indexes_for_recent_dates_groups_today_and_yesterday(monkeypatch):
    class _FakeDate:
        @staticmethod
        def today():
            from datetime import date
            return date(2026, 4, 15)

        @staticmethod
        def fromisoformat(value):
            from datetime import date
            return date.fromisoformat(value)

    monkeypatch.setattr("app.integrations.google_sheets_support.date", _FakeDate)
    today_rows, yesterday_rows = row_indexes_for_recent_dates(
        ["2026-04-15", "2026-04-14", "2026-04-13", "", "2026-04-15T08:00:00"],
        data_row_offset=1,
    )
    assert today_rows == [1, 5]
    assert yesterday_rows == [2]
