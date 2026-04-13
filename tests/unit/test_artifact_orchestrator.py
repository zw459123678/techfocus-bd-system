from app.common.type_models.pipeline import ProcessingContextResult
from app.common.type_models.proposals import SubmissionPackageResult
from app.common.type_models.rules import ClassificationResult, RuleEvaluationResult, ScoredOpportunity
from app.common.type_models.pipeline import ExistingOpportunityStateResult
from app.proposals.artifact_orchestrator import create_artifacts_bundle


class DummyCur:
    def __init__(self):
        self.calls = []

    def execute(self, query, params):
        self.calls.append((query, params))


def test_create_artifacts_bundle_for_watch_persists_history_without_go_email(tmp_path):
    events = {"generated_docs": None, "artifacts": None, "history": []}
    captured = {}

    def fake_generate_docs_and_package(*args):
        captured["sub_agency"] = args[5]
        base_dir = tmp_path / "submission"
        base_dir.mkdir()
        generated_doc = base_dir / "generated_doc.md"
        generated_doc.write_text("Summary", encoding="utf-8")
        for name in ["metadata.json", "checklist.json", "manifest.json"]:
            (base_dir / name).write_text("{}", encoding="utf-8")
        return (
            {"capability_summary": "Summary"},
            [("capability_summary", str(generated_doc))],
            SubmissionPackageResult(
                base_dir=str(base_dir),
                package_type="watch",
                review_policy={},
                email_subject="",
                email_body="",
                validation={},
                written_files=[],
                metadata_path=str(base_dir / "metadata.json"),
                checklist_path=str(base_dir / "checklist.json"),
                manifest_path=str(base_dir / "manifest.json"),
                compliance_matrix_path="",
            ),
            str(base_dir / "proposal.docx"),
        )

    result = create_artifacts_bundle(
        cur=DummyCur(),
        context=ProcessingContextResult(
            title="Cloud Support",
            opp_id="opp-1",
            notice_id="notice-1",
            agency="Air Force",
            sub_agency="AFLCMC",
            office="AFLCMC",
            rule_eval=RuleEvaluationResult(
                passes=True,
                rule_score=0,
                score_breakdown={},
                naics_code="541519",
                set_aside="WOSB",
                agency="Air Force",
                naics_match=True,
                preferred_set_aside=True,
                preferred_agency=True,
                matched_keywords=[],
                excluded_keywords=[],
                reasons=["fit"],
                watch_reasons=[],
                rule_disposition="GO",
                notice_type="sources_sought",
                deadline_date="2026-05-01",
                is_past_due=False,
                high_fit_capture_signal=False,
            ),
            raw_desc="desc",
            desc="desc",
            poc_name="",
            poc_email="",
            contact_details=[],
            contact_address="",
            deadline="2026-05-01",
            inactive_date="",
            posted_date="2026-04-01",
            updated_date="2026-04-01",
            contract_type="",
            place_of_performance="",
            opportunity={},
            snapshot={},
            requirements={},
        ),
        r={"_query_bundle": ["ai"], "_query_set_aside_variant": ["wosb"], "subTier": "Air Force"},
        scored=ScoredOpportunity(
            score={"reason": "Worth tracking"},
            opportunity={},
            recommendation="WATCH",
            classification=ClassificationResult(
                go_type="WATCH",
                tier="MONITOR",
                effort_level="low",
                workflow_status="QUALIFIED",
                classification_basis={},
            ),
            win_probability_value=None,
            combined_reason="Worth tracking",
            ai_reason="Worth tracking",
            suggested_next_step="Monitor",
        ),
        run_id="run-1",
        run_stats={
            "go_candidates": 0,
            "new_goes": 0,
            "updated_goes": 0,
            "unchanged_goes": 0,
            "watches": 0,
            "no_gos": 0,
            "processing_errors": 0,
        },
        repo_root=str(tmp_path),
        run_downloads_dir=str(tmp_path),
        generate_docs_and_package=fake_generate_docs_and_package,
        write_opportunity_description=lambda *args: None,
        build_target_dir=lambda root, recommendation, folder_name: str(tmp_path / folder_name),
        move_downloaded_files=lambda files, target_dir: None,
        compute_content_hash=lambda payload: "hash-123",
        persist_run_history=lambda *args: events["history"].append(args),
        decide_go_email_action=lambda *args: None,
        send_go_package=lambda *args: None,
        downloaded_files=[],
        existing_state=ExistingOpportunityStateResult(
            content_hash=None,
            email_hash=None,
            recommendation=None,
            workflow_status='DISCOVERED',
        ),
    )

    assert result.content_hash == "hash-123"
    assert result.submission_package.base_dir.endswith("submission")
    assert result.result is None
    assert captured["sub_agency"] == "AFLCMC"
    assert events["history"][0][2] == "notice-1"
    assert events["history"][0][3] == "WATCH"


def test_create_artifacts_bundle_reuses_existing_artifacts_when_content_unchanged(tmp_path):
    history = []

    result = create_artifacts_bundle(
        cur=DummyCur(),
        context=ProcessingContextResult(
            title="Cloud Support",
            opp_id="opp-1",
            notice_id="notice-1",
            agency="Air Force",
            sub_agency="AFLCMC",
            office="AFLCMC",
            rule_eval=RuleEvaluationResult(
                passes=True,
                rule_score=0,
                score_breakdown={},
                naics_code="541519",
                set_aside="WOSB",
                agency="Air Force",
                naics_match=True,
                preferred_set_aside=True,
                preferred_agency=True,
                matched_keywords=[],
                excluded_keywords=[],
                reasons=["fit"],
                watch_reasons=[],
                rule_disposition="GO",
                notice_type="sources_sought",
                deadline_date="2026-05-01",
                is_past_due=False,
                high_fit_capture_signal=False,
            ),
            raw_desc="desc",
            desc="desc",
            poc_name="",
            poc_email="",
            contact_details=[],
            contact_address="",
            deadline="2026-05-01",
            inactive_date="",
            posted_date="2026-04-01",
            updated_date="2026-04-01",
            contract_type="",
            place_of_performance="",
            opportunity={},
            snapshot={},
            requirements={},
        ),
        r={"_query_bundle": ["ai"], "_query_set_aside_variant": ["wosb"], "subTier": "Air Force"},
        scored=ScoredOpportunity(
            score={"reason": "Strong fit"},
            opportunity={},
            recommendation="GO",
            classification=ClassificationResult(
                go_type="GO_CAPTURE",
                tier="OPPORTUNITY",
                effort_level="low",
                workflow_status="QUALIFIED",
                classification_basis={},
            ),
            win_probability_value=None,
            combined_reason="Strong fit",
            ai_reason="Strong fit",
            suggested_next_step="Engage",
        ),
        run_id="run-1",
        run_stats={
            "go_candidates": 0,
            "new_goes": 0,
            "updated_goes": 0,
            "unchanged_goes": 0,
            "watches": 0,
            "no_gos": 0,
            "processing_errors": 0,
        },
        repo_root=str(tmp_path),
        run_downloads_dir=str(tmp_path),
        generate_docs_and_package=lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("should not regenerate")),
        write_opportunity_description=lambda *args: None,
        build_target_dir=lambda root, recommendation, folder_name: str(tmp_path / folder_name),
        move_downloaded_files=lambda files, target_dir: None,
        compute_content_hash=lambda payload: "hash-123",
        persist_run_history=lambda *args: history.append(args),
        decide_go_email_action=lambda *args: None,
        send_go_package=lambda *args: None,
        downloaded_files=[],
        existing_state=ExistingOpportunityStateResult(
            content_hash="hash-123",
            email_hash="email-123",
            recommendation="GO",
            workflow_status="UNDER_REVIEW",
            proposal_status="package_ready",
            submission_status="not_submitted",
        ),
    )

    assert result.artifacts_reused is True
    assert result.submission_package is None
    assert history[0][5] is False
    assert history[0][6] == "artifacts-reused"
