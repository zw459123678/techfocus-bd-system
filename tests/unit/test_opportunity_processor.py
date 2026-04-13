from app.common.type_models.pipeline import ProcessingContextResult
from app.common.type_models.rules import RuleEvaluationResult
from app.pipeline.opportunity_processor import ProcessingRuntime, process_single_opportunity


class _DummyCursor:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class _DummyConn:
    def __init__(self):
        self.cursor_obj = _DummyCursor()
        self.rollback_called = False
        self.closed = False

    def cursor(self):
        return self.cursor_obj

    def rollback(self):
        self.rollback_called = True

    def close(self):
        self.closed = True


def test_process_single_opportunity_closes_db_resources_on_exception(monkeypatch):
    conn = _DummyConn()

    monkeypatch.setattr('app.pipeline.opportunity_processor.fetch_opportunity_details', lambda headers, opp_id: None)
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.build_processing_context',
        lambda *args, **kwargs: ProcessingContextResult(
            title='Cloud Support',
            opp_id='opp-1',
            notice_id='notice-1',
            agency='Air Force',
            sub_agency='AFLCMC',
            office='AFLCMC',
            rule_eval=RuleEvaluationResult(
                passes=True,
                rule_score=0,
                score_breakdown={},
                naics_code='541519',
                set_aside='',
                agency='Air Force',
                naics_match=True,
                preferred_set_aside=False,
                preferred_agency=True,
                matched_keywords=[],
                excluded_keywords=[],
                reasons=[],
                watch_reasons=[],
                rule_disposition='GO',
                notice_type='sources_sought',
                deadline_date='2026-05-01',
                is_past_due=False,
                high_fit_capture_signal=False,
            ),
            raw_desc='desc',
            desc='desc',
            poc_name='',
            poc_email='',
            contact_details=[],
            contact_address='',
            deadline='2026-05-01',
            inactive_date='',
            posted_date='2026-04-01',
            updated_date='2026-04-01',
            contract_type='',
            place_of_performance='',
            opportunity={},
            snapshot={},
        ),
    )
    monkeypatch.setattr('app.pipeline.opportunity_processor.get_db_conn', lambda **kwargs: conn)
    monkeypatch.setattr('app.pipeline.opportunity_processor.load_existing_state', lambda cur, notice_id: {})
    monkeypatch.setattr('app.pipeline.opportunity_processor.classify_opportunity', lambda rule_eval: {})
    monkeypatch.setattr('app.pipeline.opportunity_processor.update_model_classification', lambda opportunity, classification: opportunity)
    monkeypatch.setattr('app.pipeline.opportunity_processor.persist_opportunity', lambda *args, **kwargs: None)
    monkeypatch.setattr('app.pipeline.opportunity_processor.fetch_attachment_text', lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('boom')))

    runtime = ProcessingRuntime(
        run_id='run-1',
        repo_root='/tmp',
        downloads_dir='/tmp/downloads',
        run_downloads_dir='/tmp/downloads/run',
        run_stats={'processing_errors': 0},
        headers={},
    )

    result = process_single_opportunity({'_id': 'opp-1', 'title': 'Cloud Support'}, runtime)

    assert result is None
    assert runtime.run_stats['processing_errors'] == 1
    assert conn.rollback_called is True
    assert conn.cursor_obj.closed is True
    assert conn.closed is True
