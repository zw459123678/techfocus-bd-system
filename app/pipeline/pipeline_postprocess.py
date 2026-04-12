from app.common.types import as_mapping_dict
from app.opportunity.opportunity_model import update_model_classification, update_model_scoring
from app.scoring.score_persistence import persist_score
from app.common.types import ScoredOpportunity


def score_and_classify_opportunity(r, rule_eval, hard_eval, score, requirements, opportunity, notice_id, classify_with_policy, score_opportunity_dimensions, compute_win_probability, load_rules, normalize_win_probability_value):
    score = as_mapping_dict(score) or {}
    score = {**score, **score_opportunity_dimensions(r, rule_eval, score, requirements)}
    score = {**score, **compute_win_probability(score, load_rules().get('dimension_weights', {}))}
    opportunity = update_model_scoring(opportunity, score)
    recommendation = score.get('recommendation', 'NO-GO')
    classification = classify_with_policy(rule_eval, hard_eval, score, recommendation)
    opportunity = update_model_classification(opportunity, classification)
    win_probability_value = score.get('win_probability_value') or normalize_win_probability_value(score.get('win_probability', ''))
    rule_reason = '; '.join(rule_eval.get('reasons', []))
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
        as_mapping_dict(scored['classification']),
        scored['recommendation'],
        scored['score'],
        scored['combined_reason'],
        scored['suggested_next_step'],
        scored['win_probability_value'],
    )
