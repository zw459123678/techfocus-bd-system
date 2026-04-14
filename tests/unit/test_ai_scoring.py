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


def test_score_opportunity_promotes_incomplete_high_value_rfi_to_cautious_go(monkeypatch):
    monkeypatch.setattr(
        ai_scoring,
        "generate_json",
        lambda prompt: {
            "recommendation": "NO-GO",
            "win_probability": "Low",
            "reason": "RFI with minimal information and extremely vague scope - insufficient detail to assess true requirements or develop competitive positioning",
            "risks": ["No substantive SOW or requirements provided"],
            "missing_capabilities": [],
            "suggested_next_step": "Monitor for follow-on RFP",
            "core_work_type": "AI/ML services",
            "is_true_it_opportunity": True,
            "platform_dependency": "none",
            "mandatory_blockers": ["Insufficient information to make informed pursuit decision"],
        },
    )

    result = ai_scoring.score_opportunity(
        "RFI for HRD AI Tools and Automations",
        "Artificial intelligence and automation support for HRD workflows",
        "",
        ScoreContextResult(
            rule_score=3,
            score_breakdown={"fit": 1},
            notice_type="rfi",
            deadline_date="2026-05-01",
            is_past_due=False,
            rule_reasons=["fit"],
            hard_disposition="PASS",
            hard_reasons=[],
            requirements={"response_type": ""},
        ),
    )

    assert result.recommendation == "GO"
    assert result.win_probability == "Low"
    assert "manual document review" in " ".join(result.risks).lower()
    assert result.mandatory_blockers == []
    assert result.is_true_it_opportunity is True


def test_score_opportunity_promotes_no_sow_high_value_rfi_to_cautious_go(monkeypatch):
    monkeypatch.setattr(
        ai_scoring,
        "generate_json",
        lambda prompt: {
            "recommendation": "NO-GO",
            "win_probability": "Low",
            "reason": "No SOW or requirements provided despite PDF reference; cannot assess implementation approach with confidence.",
            "risks": ["No requirements provided for solution shaping"],
            "missing_capabilities": [],
            "suggested_next_step": "Wait for follow-on package",
            "core_work_type": "Unknown - insufficient data",
            "is_true_it_opportunity": True,
            "platform_dependency": "none",
            "mandatory_blockers": ["No SOW or requirements provided despite PDF reference"],
        },
    )

    result = ai_scoring.score_opportunity(
        "RFI for HRD AI Tools and Automations",
        "Artificial intelligence, automation, and workflow tooling support for a federal HR environment.",
        "",
        ScoreContextResult(
            rule_score=3,
            score_breakdown={"fit": 1},
            notice_type="rfi",
            deadline_date="2026-05-01",
            is_past_due=False,
            rule_reasons=["fit"],
            hard_disposition="PASS",
            hard_reasons=[],
            requirements={"response_type": "capability statement"},
        ),
    )

    assert result.recommendation == "GO"
    assert result.win_probability == "Low"
    assert result.mandatory_blockers == []
    assert "manual document review" in " ".join(result.risks).lower()


def test_score_opportunity_keeps_non_early_notice_incomplete_no_go(monkeypatch):
    monkeypatch.setattr(
        ai_scoring,
        "generate_json",
        lambda prompt: {
            "recommendation": "NO-GO",
            "win_probability": "Low",
            "reason": "Insufficient information provided to make informed pursuit decision",
            "risks": ["Cannot assess technical requirements"],
            "missing_capabilities": [],
            "suggested_next_step": "Obtain full details",
            "core_work_type": "Unknown - insufficient data",
            "is_true_it_opportunity": True,
            "platform_dependency": "none",
            "mandatory_blockers": ["Insufficient solicitation information to make informed decision"],
        },
    )

    result = ai_scoring.score_opportunity(
        "Maintenance Software",
        "Commercial license renewal and maintenance support",
        "",
        ScoreContextResult(
            rule_score=1,
            score_breakdown={"fit": 1},
            notice_type="other",
            deadline_date="2026-05-01",
            is_past_due=False,
            rule_reasons=["fit"],
            hard_disposition="PASS",
            hard_reasons=[],
            requirements={"response_type": ""},
        ),
    )

    assert result.recommendation == "NO-GO"


def test_fallback_score_promotes_high_fit_baa_title_to_go():
    result = ai_scoring._fallback_score(
        "Resilient Analytic Platforms for Intelligence Delivery (RAPID)",
        "Broad agency announcement for resilient analytic platforms and intelligence delivery.",
        "",
        ScoreContextResult(
            rule_score=4,
            score_breakdown={"fit": 1},
            notice_type="baa",
            deadline_date="2026-05-01",
            is_past_due=False,
            rule_reasons=["fit"],
            hard_disposition="PASS",
            hard_reasons=[],
            requirements={"response_type": "baa"},
        ),
    )

    assert result.recommendation == "GO"
    assert result.win_probability == "Low"
    assert "early research" in result.reason.lower() or "high-fit early capture" in result.reason.lower()


def test_fallback_score_keeps_hard_ai_rfi_out_of_non_it_false_positive():
    result = ai_scoring._fallback_score(
        "RFI for HRD AI Tools and Automations",
        "AI tooling for HR workflow modernization and release cadence support.",
        (
            "Mainframe-centric payroll environment seeking automation, code analysis, "
            "LLM review, regression testing, and workflow generation."
        ),
        ScoreContextResult(
            rule_score=4,
            score_breakdown={"fit": 1},
            notice_type="rfi",
            deadline_date="2026-05-01",
            is_past_due=False,
            rule_reasons=["fit"],
            hard_disposition="PASS",
            hard_reasons=[],
            requirements={"response_type": "capability statement"},
        ),
    )

    assert result.recommendation == "GO"
    assert result.win_probability == "Low"
    assert "non-core field" not in result.reason.lower()
