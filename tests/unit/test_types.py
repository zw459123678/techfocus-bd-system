from app.common.types import ArtifactBundleResult, ProcessingContextResult, ScoredOpportunity


def test_scored_opportunity_as_dict_round_trip():
    payload = ScoredOpportunity(
        score={'total_score': 80},
        opportunity={'title': 'Example'},
        recommendation='GO',
        classification={'go_type': 'GO_BID'},
        win_probability_value=0.75,
        combined_reason='Rules: fit\nAI: strong fit',
        ai_reason='strong fit',
        suggested_next_step='Submit',
    ).as_dict()

    assert payload['recommendation'] == 'GO'
    assert payload['classification']['go_type'] == 'GO_BID'
    assert payload['win_probability_value'] == 0.75


def test_processing_context_result_supports_mapping_access():
    payload = ProcessingContextResult(
        title='Example',
        opp_id='opp-1',
        notice_id='n-1',
        agency='Air Force',
        sub_agency='AFLCMC',
        office='Hanscom',
        rule_eval={'passes': True},
        raw_desc='raw',
        desc='desc',
        poc_name='Jane Doe',
        poc_email='jane@example.com',
        contact_details=[],
        contact_address='Hanscom AFB',
        deadline='2026-05-01',
        inactive_date='',
        posted_date='2026-04-01',
        updated_date='2026-04-02',
        contract_type='Sources Sought',
        place_of_performance='Hanscom AFB',
        opportunity={'title': 'Example'},
        snapshot={'canonical': {'title': 'Example'}},
        requirements=None,
    )

    assert payload['sub_agency'] == 'AFLCMC'
    assert payload.get('agency') == 'Air Force'
    assert 'notice_id' in payload


def test_processing_context_result_with_updates_returns_new_instance():
    payload = ProcessingContextResult(
        title='Example',
        opp_id='opp-1',
        notice_id='n-1',
        agency='Air Force',
        sub_agency='AFLCMC',
        office='Hanscom',
        rule_eval={'passes': True},
        raw_desc='raw',
        desc='desc',
        poc_name='Jane Doe',
        poc_email='jane@example.com',
        contact_details=[],
        contact_address='Hanscom AFB',
        deadline='2026-05-01',
        inactive_date='',
        posted_date='2026-04-01',
        updated_date='2026-04-02',
        contract_type='Sources Sought',
        place_of_performance='Hanscom AFB',
        opportunity={'title': 'Example'},
        snapshot={'canonical': {'title': 'Example'}},
        requirements=None,
    )

    updated = payload.with_updates(requirements={'response_type': 'white paper'})

    assert payload.get('requirements') is None
    assert updated['requirements']['response_type'] == 'white paper'


def test_artifact_bundle_result_supports_mapping_access():
    payload = ArtifactBundleResult(
        content_hash='hash-1',
        submission_package={'base_dir': 'tmp'},
        target_dir='/tmp/out',
        result=('Cloud Support', 'Strong fit', 'https://sam.gov/opp/1/view'),
    )

    assert payload['content_hash'] == 'hash-1'
    assert payload.get('submission_package')['base_dir'] == 'tmp'
