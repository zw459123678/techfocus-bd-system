from app.proposals.proposal_cleanup import clean_generated_docs, clean_generated_text, enrich_opportunity_header_fields


def test_enrich_opportunity_header_fields_backfills_core_metadata():
    enriched = enrich_opportunity_header_fields(
        {
            "description": "This DNFSB opportunity supports mission operations and asks for WOSB participation.",
            "agency": "",
            "naics_code": "",
            "set_aside": "",
        },
        {"contract_type": "IDIQ"},
    )

    assert enriched["agency"].startswith("Defense Nuclear Facilities Safety Board")
    assert enriched["naics_code"] == "See notice / attachment"
    assert enriched["set_aside"] == "WOSB"


def test_clean_generated_text_replaces_placeholders_and_none_values():
    cleaned = clean_generated_text(
        "Dear [Contact Name],\nHi [Partner Name],\nAgency value: None\n[Government Point of Contact]",
        {"agency": "Air Force", "office": "AFLCMC"},
    )

    assert "Hello AFLCMC," in cleaned
    assert "Hello Partner Team," in cleaned
    assert "N/A" in cleaned
    assert "[Government Point of Contact]" not in cleaned


def test_clean_generated_docs_applies_cleanup_to_each_document():
    cleaned = clean_generated_docs(
        {
            "submission_email": "Dear Contracting Team,\nNone",
            "interest_notice": "Hi [Partner Name],",
        },
        {"agency": "Navy", "office": "NAVWAR"},
    )

    assert cleaned["submission_email"].startswith("Hello NAVWAR,")
    assert cleaned["submission_email"].endswith("N/A")
    assert cleaned["interest_notice"] == "Hello Partner Team,"


def test_clean_generated_docs_handles_structured_documents():
    cleaned = clean_generated_docs(
        {
            "submission_email": {"subject": "Dear Contracting Team,", "body": "Dear Contracting Team,\nNone"},
            "sources_sought_draft": {"title": "Hi [Partner Name],", "content": "[Government Point of Contact]"},
        },
        {"agency": "Navy", "office": "NAVWAR"},
    )

    assert cleaned["submission_email"]["body"].startswith("Hello NAVWAR,")
    assert cleaned["submission_email"]["body"].endswith("N/A")
    assert cleaned["sources_sought_draft"]["content"] == "Contracting Team"
