from app.common.type_models.opportunity import ensure_canonical_opportunity_result
from app.common.type_models.serialization import to_serializable
from app.opportunity.opportunity_model import update_model_classification, update_model_scoring
from app.scoring.score_persistence import persist_score
from app.common.type_models.rules import ScoredOpportunity


def score_and_classify_opportunity(r, rule_eval, hard_eval, score, requirements, opportunity, notice_id, classify_with_policy, score_opportunity_dimensions, compute_win_probability, load_rules, normalize_win_probability_value):
    score = to_serializable(score) or {}
    opportunity = ensure_canonical_opportunity_result(opportunity)
    score = {**score, **score_opportunity_dimensions(r, rule_eval, score, requirements)}
    score = {**score, **compute_win_probability(score, load_rules().get('dimension_weights', {}))}
    opportunity = update_model_scoring(opportunity, score)
    recommendation = score.get('recommendation', 'NO-GO')
    classification = classify_with_policy(rule_eval, hard_eval, score, recommendation)
    opportunity = update_model_classification(opportunity, classification)
    win_probability_value = score.get('win_probability_value') or normalize_win_probability_value(score.get('win_probability', ''))
    rule_reason = '; '.join(rule_eval.reasons)
    ai_reason = score.get('reason', '')
    combined_reason = f"Rules: {rule_reason}\nAI: {ai_reason}" if rule_reason else ai_reason
    suggested_next_step = score.get('suggested_next_step', '')
    return ScoredOpportunity(
        score=score,
        opportunity=opportunity,
        recommendation=recommendation,
        classification=classification,
        win_probability_value=win_probability_value,
        combined_reason=combined_reason,
        ai_reason=ai_reason,
        suggested_next_step=suggested_next_step,
    )


def persist_scored_opportunity(cur, notice_id, rule_eval, scored):
    persist_score(
        cur,
        notice_id,
        rule_eval,
        scored.classification,
        scored.recommendation,
        scored.score,
        scored.combined_reason,
        scored.suggested_next_step,
        scored.win_probability_value,
    )
