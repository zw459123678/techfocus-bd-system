from app.common.type_models.pipeline import ScoreContextResult
from app.scoring import ai_scoring


def test_score_opportunity_serializes_typed_rule_context(monkeypatch):
    captured = {}

    def _fake_generate_json(prompt):
        captured["prompt"] = prompt
        return {
            "recommendation": "GO",
            "win_probability": "High",
            "reason": "Strong fit",
            "risks": [],
            "missing_capabilities": [],
            "suggested_next_step": "Submit",
            "core_work_type": "it_services_capture",
            "is_true_it_opportunity": True,
            "platform_dependency": "none",
            "mandatory_blockers": [],
        }

    monkeypatch.setattr(
        ai_scoring,
        "generate_json",
        _fake_generate_json,
    )

    result = ai_scoring.score_opportunity(
        "Cloud Support",
        "Mission IT support",
        "",
        ScoreContextResult(
            rule_score=3,
            score_breakdown={"fit": 1},
            notice_type="sources_sought",
            deadline_date="2026-05-01",
            is_past_due=False,
            rule_reasons=["fit"],
            hard_disposition="PASS",
            hard_reasons=[],
            requirements={"response_type": "white paper"},
        ),
    )

    assert '"hard_disposition": "PASS"' in captured["prompt"]
    assert result.recommendation == "GO"
