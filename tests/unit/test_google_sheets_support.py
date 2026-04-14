from app.integrations.google_sheets_support import HEADERS, filter_daily_go_rows, is_core_or_unset_naics, to_cell, to_hyperlink_cell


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
