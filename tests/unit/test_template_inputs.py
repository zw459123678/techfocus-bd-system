from app.proposals.template_inputs import build_template_doc_inputs


def test_build_template_doc_inputs_applies_package_fallback_priorities():
    inputs = build_template_doc_inputs(
        "full_proposal",
        {
            "technical_approach": "tech approach body",
            "management_approach": "mgmt body",
            "submission_email": "email body",
            "past_performance": "pp body",
        },
    )

    assert inputs.capability_summary == "tech approach body"
    assert inputs.technical_response == "tech approach body"
    assert inputs.capture_response_package == "tech approach body"
    assert inputs.relevant_experience == "pp body"
    assert inputs.teaming_outreach == "mgmt body"
    assert inputs.capability_statement_email == "email body"


def test_build_template_doc_inputs_preserves_explicit_values():
    inputs = build_template_doc_inputs(
        "fast_bid",
        {
            "technical_response": "technical response",
            "capture_response_package": "explicit package",
            "capability_summary": "capability summary",
        },
    )

    assert inputs.capture_response_package == "explicit package"
    assert inputs.technical_response == "technical response"


def test_build_template_doc_inputs_extracts_text_from_structured_docs():
    inputs = build_template_doc_inputs(
        "capture_response",
        {
            "submission_email": {"subject": "Subject line", "body": "Submission body text."},
            "teaming_outreach": {"title": "Teaming title", "content": "Teaming body text."},
            "capability_statement_email": '{"subject":"Ignore subject","body":"Capability email body."}',
        },
    )

    assert inputs.submission_email == "Submission body text."
    assert inputs.teaming_outreach == "Teaming body text."
    assert inputs.capability_statement_email == "Capability email body."
