from app.opportunity.opportunity_context import build_processing_context


def test_build_processing_context_returns_expected_shape():
    context = build_processing_context(
        record={
            '_id': 'opp-1',
            'solicitationNumber': 'SOL-1',
            'title': 'Cloud Support',
            'department': 'Air Force',
            'organizationHierarchy': [
                {'level': 1, 'name': 'Air Force'},
                {'level': 2, 'name': 'AFLCMC'},
            ],
            'office': 'Hanscom',
            'descriptions': [{'content': '<p>Cloud mission support</p>'}],
            'responseDeadLine': '2026-05-01',
            'postedDate': '2026-04-01',
            'modifiedDate': '2026-04-02',
            'type': 'Sources Sought',
            'placeOfPerformanceText': 'Hanscom AFB',
            'pointOfContact': {'fullName': 'Jane Doe', 'emailAddress': 'jane@example.com'},
        },
        clean_html_text=lambda text: 'Cloud mission support',
        extract_contact=lambda record: ('Jane Doe', 'jane@example.com'),
        first_nonempty=lambda *values: next((v for v in values if v), ''),
        normalize_date=lambda value: value,
        evaluate_record=lambda record: {'passes': True, 'notice_type': 'sources_sought'},
    )

    assert context['title'] == 'Cloud Support'
    assert context['notice_id'] == 'SOL-1'
    assert context['sub_agency'] == 'AFLCMC'
    assert context['poc_email'] == 'jane@example.com'
    assert context['snapshot']['canonical']['title'] == 'Cloud Support'
