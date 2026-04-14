from app.common.naics_utils import extract_naics_candidates, format_naics_candidates


def test_extract_naics_candidates_accepts_direct_list_values():
    assert extract_naics_candidates(["541511", "541715"]) == ["541511", "541715"]


def test_format_naics_candidates_accepts_single_direct_code():
    assert format_naics_candidates("541512") == "541512"
