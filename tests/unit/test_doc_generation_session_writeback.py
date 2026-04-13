from app.common.type_models.proposals import ProposalOpportunityResult, ProposalScorePayloadResult
from app.common.type_models.rules import ClassificationResult
from app.proposals import doc_generation


def test_generate_go_docs_applies_session_writeback_overrides_without_skipping_generation(monkeypatch):
    monkeypatch.setattr(doc_generation, "DOC_GEN_MODE", "session_writeback")
    monkeypatch.setattr(doc_generation, "SESSION_WRITEBACK_STRICT", False)
    monkeypatch.setattr(
        doc_generation,
        "_build_proposal_assets",
        lambda opportunity, ai_score: {
            "strategy": {"package_type": "capture_response", "artifacts": []},
            "normalized_opportunity": {"notice_id": "N-1"},
            "classification": {"go_type": "GO_CAPTURE"},
            "requirements": {},
        },
    )
    monkeypatch.setattr(doc_generation, "_generate_common_docs", lambda proposal_assets, ai_score: {"submission_email": "generated email"})
    monkeypatch.setattr(doc_generation, "_generate_bid_docs", lambda proposal_assets, package_type: {"technical_response": "generated tech"})
    monkeypatch.setattr(doc_generation, "_build_capture_response_package", lambda proposal_assets, docs: "generated package")
    captured = {}

    def _resolve(notice_id, package_type, docs, *, enabled=False, strict=False):
        captured["args"] = (notice_id, package_type, dict(docs), enabled, strict)
        merged = dict(docs)
        merged["submission_email"] = "manual email"
        return merged

    monkeypatch.setattr(doc_generation, "resolve_docs_source", _resolve)

    docs = doc_generation.generate_go_docs(
        ProposalOpportunityResult({"notice_id": "N-1", "notice_type": "sources_sought"}),
        ProposalScorePayloadResult(
            classification=ClassificationResult(
                go_type="",
                tier="",
                effort_level="",
                workflow_status="",
                classification_basis={"notice_type": "sources_sought"},
            ),
            requirements={},
        ),
    )

    assert captured["args"][0] == "N-1"
    assert captured["args"][1] == "capture_response"
    assert captured["args"][2]["technical_response"] == "generated tech"
    assert captured["args"][2]["capture_response_package"] == "generated package"
    assert captured["args"][3] is True
    assert docs["submission_email"] == "manual email"
