from dataclasses import replace

from app.common.types import (
    AIScoreResult,
    ArtifactBundleResult,
    ClassificationResult,
    ExistingOpportunityStateResult,
    HardRuleEvaluationResult,
    OpportunitySnapshotResult,
    ProcessingContextResult,
    ProposalOpportunityResult,
    ProposalScorePayloadResult,
    RuleEvaluationResult,
    ScoreContextResult,
    ScoredOpportunity,
    SubmissionPackageResult,
    WorkflowStateResult,
    to_serializable,
)


def test_scored_opportunity_as_dict_round_trip():
    payload = ScoredOpportunity(
        score={'total_score': 80},
        opportunity={'title': 'Example'},
        recommendation='GO',
        classification=ClassificationResult(
            go_type='GO_BID',
            tier='FAST_BID',
            effort_level='medium',
            workflow_status='QUALIFIED',
            classification_basis={},
        ),
        win_probability_value=0.75,
        combined_reason='Rules: fit\nAI: strong fit',
        ai_reason='strong fit',
        suggested_next_step='Submit',
    )

    assert payload.recommendation == 'GO'
    assert payload.classification.go_type == 'GO_BID'
    assert payload.win_probability_value == 0.75


def test_processing_context_result_exposes_fields():
    payload = ProcessingContextResult(
        title='Example',
        opp_id='opp-1',
        notice_id='n-1',
        agency='Air Force',
        sub_agency='AFLCMC',
        office='Hanscom',
        rule_eval=RuleEvaluationResult.from_dict({'passes': True}),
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

    assert payload.sub_agency == 'AFLCMC'
    assert payload.agency == 'Air Force'
    assert payload.notice_id == 'n-1'


def test_processing_context_result_with_updates_returns_new_instance():
    payload = ProcessingContextResult(
        title='Example',
        opp_id='opp-1',
        notice_id='n-1',
        agency='Air Force',
        sub_agency='AFLCMC',
        office='Hanscom',
        rule_eval=RuleEvaluationResult.from_dict({'passes': True}),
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

    updated = replace(payload, requirements={'response_type': 'white paper'})

    assert payload.requirements is None
    assert updated.requirements['response_type'] == 'white paper'


def test_artifact_bundle_result_exposes_fields():
    payload = ArtifactBundleResult(
        content_hash='hash-1',
        submission_package={'base_dir': 'tmp'},
        target_dir='/tmp/out',
        result=('Cloud Support', 'Strong fit', 'https://sam.gov/opp/1/view'),
    )

    assert payload.content_hash == 'hash-1'
    assert payload.submission_package['base_dir'] == 'tmp'


def test_submission_package_serializes_through_helper():
    payload = SubmissionPackageResult(
        base_dir='outputs/submissions/notice-1',
        package_type='fast_bid',
        review_policy={'policy': 'light'},
        email_subject='Subject',
        email_body='Body',
        validation={'ok': True},
        written_files=['a.md'],
        metadata_path='meta.json',
        checklist_path='check.json',
        manifest_path='manifest.json',
        compliance_matrix_path='matrix.xlsx',
    )

    serialized = to_serializable(payload)
    assert serialized['package_type'] == 'fast_bid'
    assert serialized['compliance_matrix_path'] == 'matrix.xlsx'


def test_existing_state_and_score_context_results_support_mapping_access():
    existing_state = ExistingOpportunityStateResult(
        content_hash='content',
        rules_hash='rules',
        email_hash='email',
        recommendation='GO',
        workflow_status='QUALIFIED',
        proposal_status='package_ready',
        submission_status='not_submitted',
    )
    score_context = ScoreContextResult(
        rule_score=3,
        score_breakdown={'fit': 1},
        notice_type='sources_sought',
        deadline_date='2026-04-30',
        is_past_due=False,
        rule_reasons=['fit'],
        hard_disposition='WATCH',
        hard_reasons=['platform'],
        requirements={'response_type': 'white paper'},
    )

    assert existing_state.workflow_status == 'QUALIFIED'
    assert existing_state.rules_hash == 'rules'
    assert existing_state.proposal_status == 'package_ready'
    assert score_context.hard_disposition == 'WATCH'
    assert score_context.requirements['response_type'] == 'white paper'


def test_rule_and_ai_result_types_expose_stable_fields():
    rule_eval = RuleEvaluationResult(
        passes=True,
        rule_score=5,
        score_breakdown={'naics_match': 3},
        naics_code=['541519'],
        set_aside='WOSB',
        agency='Air Force',
        naics_match=True,
        preferred_set_aside=True,
        preferred_agency=True,
        matched_keywords=['cloud'],
        excluded_keywords=[],
        reasons=['Keyword match: cloud'],
        watch_reasons=[],
        rule_disposition='pass',
        notice_type='sources_sought',
        deadline_date='2026-05-01',
        is_past_due=False,
        high_fit_capture_signal=False,
    )
    hard_eval = HardRuleEvaluationResult(
        hard_disposition='WATCH',
        hard_reasons=['Platform dependency'],
        watch_reasons=['Platform dependency'],
        hard_flags={'product_dependency': {'named_products': ['UiPath']}},
    )
    ai_score = AIScoreResult(
        recommendation='WATCH',
        win_probability='Low',
        reason='Needs review',
        risks=['Platform-specific delivery risk'],
        missing_capabilities=['UiPath-certified personnel'],
        suggested_next_step='Review the attachments.',
        core_work_type='it_services_capture',
        is_true_it_opportunity=True,
        platform_dependency='mandatory_named_platform',
        mandatory_blockers=['No UiPath-certified personnel'],
    )

    assert rule_eval.matched_keywords == ['cloud']
    assert hard_eval.hard_flags['product_dependency']['named_products'] == ['UiPath']
    assert ai_score.platform_dependency == 'mandatory_named_platform'
    assert to_serializable(ai_score)['reason'] == 'Needs review'


def test_snapshot_and_proposal_payload_results_expose_fields():
    snapshot = OpportunitySnapshotResult({"notice_id": "n-1", "canonical": {"title": "Example"}})
    proposal = ProposalOpportunityResult(notice_id="n-1", title="Example")
    score_payload = ProposalScorePayloadResult(
        recommendation="WATCH",
        classification=ClassificationResult(
            go_type="WATCH",
            tier="",
            effort_level="",
            workflow_status="",
            classification_basis={},
        ),
    )
    workflow_state = WorkflowStateResult(
        proposal_status="draft_generated",
        submission_mode="email_only",
        submission_status="not_submitted",
        workflow_status="UNDER_REVIEW",
    )

    assert snapshot.payload["canonical"]["title"] == "Example"
    assert proposal.notice_id == "n-1"
    assert score_payload.classification.go_type == "WATCH"
    assert workflow_state.workflow_status == "UNDER_REVIEW"
