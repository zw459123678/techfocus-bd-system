from app.opportunity.opportunity_persistence import persist_opportunity


class RecordingCur:
    def __init__(self):
        self.calls = []

    def execute(self, query, params):
        self.calls.append((query, params))


def test_persist_opportunity_uses_snapshot_defaults_without_preclassification():
    cur = RecordingCur()
    snapshot = {
        'notice_id': 'notice-1',
        'source': 'sam.gov',
        'title': 'Example',
        'agency': 'Agency',
        'subagency': 'Sub',
        'office': 'Office',
        'notice_type': 'sources_sought',
        'naics_code': '541511',
        'set_aside': '',
        'posted_date': '2026-04-14',
        'updated_date': '2026-04-14',
        'deadline': '2026-04-30',
        'description': 'desc',
        'contract_type': 'sources sought',
        'place_of_performance': 'remote',
        'contact_address': '',
        'poc_name': '',
        'poc_email': '',
        'url': 'https://sam.gov/opp/example/view',
        'status': 'Rule Passed',
        'canonical': {
            'opportunity_id': 'sam:1',
            'source_record_id': 'src-1',
            'solicitation_number': 'sol-1',
            'psc': ['R425'],
            'attachments': [],
            'links': {'sam': 'https://sam.gov/opp/example/view'},
            'parsed_requirements': {},
            'workflow': {},
            'classification': {},
            'source_status': 'active',
            'pipeline_status': 'rule_passed',
            'raw_description': 'raw',
            'normalized_description': 'desc',
        },
    }

    persist_opportunity(cur, snapshot, 'run-1')

    params = cur.calls[0][1]
    assert params[-7] == 'NO_GO'
    assert params[-6] == 'OPPORTUNITY'
    assert params[-5] == 'low'
    assert params[-4] == 'DISCOVERED'
    assert params[-3] == 'not_started'
    assert params[-2] == 'not_submitted'
