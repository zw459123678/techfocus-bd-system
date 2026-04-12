from app.proposals import session_writeback


def test_resolve_docs_source_defaults_to_generated(monkeypatch):
    monkeypatch.setattr(session_writeback, 'DOC_GEN_MODE', 'provider')
    docs = session_writeback.resolve_docs_source('N-1', 'opportunity_light', {'capability_summary': 'generated'})
    assert docs == {'capability_summary': 'generated'}



def test_resolve_docs_source_merges_session_docs(monkeypatch):
    monkeypatch.setattr(session_writeback, 'DOC_GEN_MODE', 'session_writeback')
    monkeypatch.setattr(session_writeback, 'SESSION_WRITEBACK_STRICT', False)
    monkeypatch.setattr(session_writeback, 'load_session_writeback_docs', lambda notice_id, package_type: {'capability_summary': 'manual'})
    docs = session_writeback.resolve_docs_source('N-1', 'opportunity_light', {'interest_notice': 'generated'})
    assert docs['interest_notice'] == 'generated'
    assert docs['capability_summary'] == 'manual'



def test_resolve_docs_source_strict_mode_raises(monkeypatch):
    monkeypatch.setattr(session_writeback, 'DOC_GEN_MODE', 'session_writeback')
    monkeypatch.setattr(session_writeback, 'SESSION_WRITEBACK_STRICT', True)
    monkeypatch.setattr(session_writeback, 'load_session_writeback_docs', lambda notice_id, package_type: None)
    try:
        session_writeback.resolve_docs_source('N-1', 'opportunity_light', {'interest_notice': 'generated'})
    except FileNotFoundError as exc:
        assert 'Session writeback docs not found' in str(exc)
    else:
        raise AssertionError('Expected FileNotFoundError')
