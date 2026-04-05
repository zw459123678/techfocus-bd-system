from app.pipeline.pipeline_text import clean_html_text, compute_content_hash, extract_contact, normalize_win_probability_value


def test_clean_html_text_strips_basic_html_and_entities():
    raw = "<p>Hello&nbsp;world</p><br><div>Line &amp; more</div>"
    assert clean_html_text(raw) == "Hello world\n\nLine & more"


def test_extract_contact_handles_dict_and_variants():
    name, email = extract_contact({"pointOfContact": {"fullName": "Jane Doe", "emailAddress": "jane@example.com"}})
    assert name == "Jane Doe"
    assert email == "jane@example.com"


def test_compute_content_hash_is_stable_for_key_order():
    left = compute_content_hash({"a": 1, "b": 2})
    right = compute_content_hash({"b": 2, "a": 1})
    assert left == right


def test_normalize_win_probability_value_handles_strings_and_percentages():
    assert normalize_win_probability_value("high") == 0.75
    assert normalize_win_probability_value("80") == 0.8
