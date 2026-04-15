from app.integrations.google_sheets_support import HEADERS, filter_daily_go_rows, is_core_or_unset_naics, row_indexes_for_recent_dates, to_cell, to_hyperlink_cell


def test_to_cell_extracts_package_type_from_workflow_json():
    assert to_cell('{"package_type":"fast_bid"}') == "fast_bid"
    assert to_cell(None) == ""


def test_filter_daily_go_rows_applies_visibility_policy(monkeypatch):
    monkeypatch.setattr(
        "app.integrations.google_sheets_support.can_surface_go_today",
        lambda **kwargs: (kwargs["recommendation"] in {"GO", "GO_CAPTURE"}, "not-go"),
    )

    rows = [
        ["notice-1", "", "", "", "", "", "", "sources_sought", "", "", "", "2026-05-01", "", "", "", "", "GO"],
        ["notice-2", "", "", "", "", "", "", "sources_sought", "", "", "", "2026-05-01", "", "", "", "", "GO_CAPTURE"],
        ["notice-3", "", "", "", "", "", "", "sources_sought", "", "", "", "2026-05-01", "", "", "", "", "WATCH"],
    ]

    filtered = filter_daily_go_rows(rows)

    assert filtered == [rows[0], rows[1]]


def test_headers_place_pdf_link_before_docx_link():
    assert HEADERS.index("proposal_pdf_link") == HEADERS.index("proposal_docx_link") - 1


def test_headers_place_recent_dates_to_the_right_of_inactive_date():
    assert HEADERS.index("deadline") == HEADERS.index("inactive_date") - 1
    assert HEADERS.index("first_seen_at") == HEADERS.index("inactive_date") + 1
    assert HEADERS.index("go_first_detected_at") == HEADERS.index("first_seen_at") + 1
    assert HEADERS.index("go_last_changed_at") == HEADERS.index("go_first_detected_at") + 1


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
