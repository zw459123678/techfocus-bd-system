from app.proposals.doc_generation import _build_capture_response_package


def test_build_capture_response_package_handles_structured_outreach_docs():
    proposal_assets = {
        'normalized_opportunity': {
            'title': 'Example opportunity',
            'agency': 'Example Agency',
            'notice_type': 'sources_sought',
            'solicitation_number': 'ABC-123',
            'description': 'Example description',
            'set_aside': '8(a)',
        },
        'requirements': {},
    }
    docs = {
        'capability_summary': 'Capability summary text',
        'sources_sought_draft': {'title': 'Draft title', 'content': 'Draft content'},
        'compliance_bullets': 'Compliance bullets',
        'relevant_experience': 'Relevant experience text',
        'teaming_outreach': {'subject': 'Hello', 'body': 'Teaming body'},
        'submission_email': {'subject': 'Submit', 'body': 'Submission body'},
    }

    payload = _build_capture_response_package(proposal_assets, docs)

    assert 'Draft content' in payload
    assert 'Teaming body' in payload
    assert 'Submission body' in payload
