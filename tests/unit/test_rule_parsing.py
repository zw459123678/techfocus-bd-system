from app.rules.rule_parsing import collect_text, extract_deadline, extract_notice_type, keyword_matches


def test_collect_text_normalizes_and_merges_description_fields():
    record = {
        "title": "AI Support",
        "department": "DoD",
        "descriptions": [{"content": "Cloud\nEngineering"}],
    }
    assert collect_text(record) == "ai support dod cloud engineering"


def test_keyword_matches_respects_word_boundaries():
    assert keyword_matches("zero trust cloud support", "cloud") is True
    assert keyword_matches("cloudnative engineering", "cloud") is False


def test_extract_notice_type_prefers_sources_sought_signal():
    assert extract_notice_type({"title": "Sources Sought for Cyber Support"}) == "sources_sought"
    assert extract_notice_type({"title": "Request for Proposal for Cyber Support"}) == "solicitation"


def test_extract_deadline_reads_nested_solicitation_deadlines():
    record = {"solicitation": {"deadlines": {"response": "2026-05-10T12:00:00Z"}}}
    deadline = extract_deadline(record)
    assert deadline is not None
    assert deadline.isoformat() == "2026-05-10"
