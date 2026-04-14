import json
from pathlib import Path

from app.proposals import session_writeback_flow


SAMPLE_OPPORTUNITY = {
    'source_record_id': 'sam:abc123',
    'solicitation_number': 'ABC-123',
    'title': 'Sample Opportunity',
    'agency': 'Air Force',
    'sub_agency': 'AFLCMC',
    'office': 'Hanscom',
    'notice_type': 'sources_sought',
    'normalized_description': 'Sample description',
    'links': {'sam': 'https://sam.gov/opp/abc/view'},
    'classification': {'go_type': 'GO_CAPTURE', 'tier': 'OPPORTUNITY', 'classification_basis': {'notice_type': 'sources_sought'}},
    'parsed_requirements': {'response_type': 'capability statement'},
    'scoring': {'win_probability': 0.5},
}


def test_validate_writeback_payload_rejects_empty_docs():
    result = session_writeback_flow.validate_writeback_payload({'notice_id': 'ABC-123', 'package_type': 'capture_response', 'docs': {}})
    assert result['ok'] is False
    assert any('at least one non-empty artifact' in err for err in result['errors'])



def test_create_writeback_template_from_opportunity_json(tmp_path, monkeypatch):
    opportunity_path = tmp_path / 'opportunity.json'
    opportunity_path.write_text(json.dumps(SAMPLE_OPPORTUNITY), encoding='utf-8')
    monkeypatch.setattr(
        session_writeback_flow,
        'write_session_writeback_template',
        lambda notice_id, package_type, payload: str(tmp_path / f'{notice_id}_{package_type}.json'),
    )

    path, payload = session_writeback_flow.create_writeback_template_from_opportunity_json(str(opportunity_path))

    assert path.endswith('ABC-123_capture_response.json')
    assert payload['notice_id'] == 'ABC-123'
    assert payload['package_type'] == 'capture_response'



def test_finalize_from_writeback_requires_nonempty_docs(tmp_path, monkeypatch):
    opportunity_path = tmp_path / 'opportunity.json'
    opportunity_path.write_text(json.dumps(SAMPLE_OPPORTUNITY), encoding='utf-8')
    monkeypatch.setattr(session_writeback_flow, 'load_session_writeback_docs', lambda notice_id, package_type: {})

    try:
        session_writeback_flow.finalize_from_writeback(str(opportunity_path), str(tmp_path))
    except ValueError as exc:
        assert 'at least one non-empty artifact' in str(exc)
    else:
        raise AssertionError('Expected ValueError')
