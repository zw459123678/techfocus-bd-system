from app.common.type_models.pipeline import ProcessingContextResult
from app.common.type_models.pipeline import ExistingOpportunityStateResult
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
        self.commit_called = False
        self.closed = False

    def cursor(self):
        return self.cursor_obj

    def commit(self):
        self.commit_called = True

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
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.load_existing_state',
        lambda cur, notice_id: ExistingOpportunityStateResult(
            content_hash=None,
            rules_hash=None,
            email_hash=None,
            recommendation=None,
            workflow_status='DISCOVERED',
        ),
    )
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


def test_process_single_opportunity_skips_explicit_non_core_naics_before_persistence(monkeypatch):
    conn = _DummyConn()
    persisted = {"called": False}

    monkeypatch.setattr('app.pipeline.opportunity_processor.fetch_opportunity_details', lambda headers, opp_id: None)
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.build_processing_context',
        lambda *args, **kwargs: ProcessingContextResult(
            title='Cable Assembly',
            opp_id='opp-2',
            notice_id='notice-2',
            agency='Navy',
            sub_agency=None,
            office='NAVSUP',
            rule_eval=RuleEvaluationResult(
                passes=True,
                rule_score=0,
                score_breakdown={},
                naics_code='335311',
                set_aside='',
                agency='Navy',
                naics_match=False,
                preferred_set_aside=False,
                preferred_agency=False,
                matched_keywords=[],
                excluded_keywords=[],
                reasons=[],
                watch_reasons=[],
                rule_disposition='NO_GO',
                notice_type='solicitation',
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
            opportunity=type('Opp', (), {'naics': ['335311']})(),
            snapshot={},
        ),
    )
    monkeypatch.setattr('app.pipeline.opportunity_processor.get_db_conn', lambda **kwargs: conn)
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.load_existing_state',
        lambda cur, notice_id: ExistingOpportunityStateResult(
            content_hash=None,
            rules_hash=None,
            email_hash=None,
            recommendation=None,
            workflow_status='DISCOVERED',
        ),
    )
    monkeypatch.setattr('app.pipeline.opportunity_processor.get_core_naics', lambda: ['541511', '541512', '541513', '541519', '541715', '518210'])
    monkeypatch.setattr('app.pipeline.opportunity_processor.persist_opportunity', lambda *args, **kwargs: persisted.__setitem__('called', True))

    runtime = ProcessingRuntime(
        run_id='run-2',
        repo_root='/tmp',
        downloads_dir='/tmp/downloads',
        run_downloads_dir='/tmp/downloads/run',
        run_stats={'processing_errors': 0},
        headers={},
    )

    result = process_single_opportunity({'_id': 'opp-2', 'title': 'Cable Assembly'}, runtime)

    assert result is None
    assert persisted['called'] is False
    assert conn.cursor_obj.closed is True
    assert conn.closed is True


def test_process_single_opportunity_skips_unchanged_evaluation_when_content_and_rules_match(monkeypatch):
    conn = _DummyConn()
    persisted = {"called": False, "reused": False, "stats": None}

    monkeypatch.setattr('app.pipeline.opportunity_processor.fetch_opportunity_details', lambda headers, opp_id: None)
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.build_processing_context',
        lambda *args, **kwargs: ProcessingContextResult(
            title='Cloud Support',
            opp_id='opp-3',
            notice_id='notice-3',
            agency='Air Force',
            sub_agency='AFLCMC',
            office='AFLCMC',
            rule_eval=RuleEvaluationResult(
                passes=True,
                rule_score=0,
                score_breakdown={},
                naics_code='541519',
                set_aside='WOSB',
                agency='Air Force',
                naics_match=True,
                preferred_set_aside=True,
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
            opportunity=type('Opp', (), {'naics': ['541519']})(),
            snapshot={},
        ),
    )
    monkeypatch.setattr('app.pipeline.opportunity_processor.get_db_conn', lambda **kwargs: conn)
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.load_existing_state',
        lambda cur, notice_id: ExistingOpportunityStateResult(
            content_hash='same-hash',
            rules_hash='same-rules',
            email_hash='email',
            recommendation='GO',
            workflow_status='QUALIFIED',
            proposal_status='package_ready',
            submission_status='not_submitted',
        ),
    )
    monkeypatch.setattr('app.pipeline.opportunity_processor.get_core_naics', lambda: ['541519'])
    monkeypatch.setattr('app.pipeline.opportunity_processor.get_rules_fingerprint', lambda: 'same-rules')
    monkeypatch.setattr('app.pipeline.opportunity_processor.compute_content_hash', lambda payload: 'same-hash')
    monkeypatch.setattr('app.pipeline.opportunity_processor.persist_opportunity', lambda *args, **kwargs: persisted.__setitem__('called', True))
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.persist_unchanged_evaluation_result',
        lambda cur, notice_id, content_hash, rules_hash, recommendation, run_id: persisted.__setitem__('reused', True),
    )
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.update_run_stats_for_unchanged_evaluation',
        lambda run_stats, recommendation: persisted.__setitem__('stats', recommendation),
    )
    monkeypatch.setattr(
        'app.pipeline.opportunity_processor.fetch_attachment_text',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('should not fetch attachments')),
    )

    runtime = ProcessingRuntime(
        run_id='run-3',
        repo_root='/tmp',
        downloads_dir='/tmp/downloads',
        run_downloads_dir='/tmp/downloads/run',
        run_stats={'processing_errors': 0},
        headers={},
    )

    result = process_single_opportunity({'_id': 'opp-3', 'title': 'Cloud Support'}, runtime)

    assert result is None
    assert persisted['called'] is False
    assert persisted['reused'] is True
    assert persisted['stats'] == 'GO'
