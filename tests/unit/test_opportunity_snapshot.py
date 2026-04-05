from app.opportunity.opportunity_snapshot import build_opportunity_snapshot


def test_build_opportunity_snapshot_returns_expected_shape():
    snapshot = build_opportunity_snapshot(
        record={
            '_id': 'opp-1',
            'title': 'Cloud Support',
            'department': 'Air Force',
            'subTier': 'AFLCMC',
            'office': 'Hanscom',
            'descriptions': [{'content': '<p>Support cloud systems</p>'}],
        },
        rule_eval={'naics_code': '541519', 'set_aside': 'WOSB', 'notice_type': 'sources_sought', 'passes': True},
        desc='Support cloud systems',
        poc_name='Jane Doe',
        poc_email='jane@example.com',
        deadline='2026-05-01',
        posted_date='2026-04-01',
        updated_date='2026-04-02',
        contract_type='Sources Sought',
        place_of_performance='Hanscom AFB',
        opp_id='opp-1',
    )

    assert snapshot['title'] == 'Cloud Support'
    assert snapshot['agency'] == 'Air Force'
    assert snapshot['canonical']['contacts']['primary_email'] == 'jane@example.com'
