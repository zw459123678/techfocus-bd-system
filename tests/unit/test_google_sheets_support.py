from app.integrations.google_sheets_support import filter_daily_go_rows, to_cell


def test_to_cell_extracts_package_type_from_workflow_json():
    assert to_cell('{"package_type":"fast_bid"}') == "fast_bid"
    assert to_cell(None) == ""


def test_filter_daily_go_rows_applies_visibility_policy(monkeypatch):
    monkeypatch.setattr(
        "app.integrations.google_sheets_support.can_surface_go_today",
        lambda **kwargs: (kwargs["recommendation"] in {"GO", "GO_CAPTURE"}, "not-go"),
    )

    rows = [
        ["notice-1", "", "", "", "", "sources_sought", "", "", "", "2026-05-01", "", "", "", "", "GO"],
        ["notice-2", "", "", "", "", "sources_sought", "", "", "", "2026-05-01", "", "", "", "", "GO_CAPTURE"],
        ["notice-3", "", "", "", "", "sources_sought", "", "", "", "2026-05-01", "", "", "", "", "WATCH"],
    ]

    filtered = filter_daily_go_rows(rows)

    assert filtered == [rows[0], rows[1]]
