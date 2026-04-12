from pathlib import Path

from app.opportunity.final_state_persistence import write_final_opportunity_json
from app.pipeline.pipeline_postprocess import score_and_classify_opportunity


def test_score_and_classify_opportunity_merges_scores_and_builds_reasoning():
    scored = score_and_classify_opportunity(
        r={},
        rule_eval={"reasons": ["NAICS match", "Preferred agency"]},
        hard_eval={"hard_disposition": "PASS"},
        score={"recommendation": "GO", "reason": "Strong fit", "win_probability": "high"},
        requirements={},
        opportunity={"classification": {}, "scoring": {}},
        notice_id="notice-1",
        classify_with_policy=lambda rule_eval, hard_eval, score, recommendation: {"go_type": "GO_BID", "tier": "MUST_BID", "effort_level": "high"},
        score_opportunity_dimensions=lambda r, rule_eval, score, requirements: {"total_score": 88, "competition_risk": 7, "timing_actionability": 8, "strategic_value": 5},
        compute_win_probability=lambda score, weights: {"win_probability_value": 0.75},
        load_rules=lambda: {"dimension_weights": {}},
        normalize_win_probability_value=lambda value: 0.75,
    )

    assert scored["recommendation"] == "GO"
    assert scored["classification"]["go_type"] == "GO_BID"
    assert scored["score"]["total_score"] == 88
    assert scored["win_probability_value"] == 0.75
    assert scored["combined_reason"] == "Rules: NAICS match; Preferred agency\nAI: Strong fit"


def test_write_final_opportunity_json_writes_file(tmp_path: Path):
    write_final_opportunity_json(str(tmp_path), {"notice_id": "n-1", "title": "Example"})
    content = (tmp_path / "opportunity.json").read_text(encoding="utf-8")
    assert '"title": "Example"' in content
