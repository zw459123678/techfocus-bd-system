from typing import Dict


def _norm(value: float, max_value: float) -> float:
    if max_value <= 0:
        return 0.0
    return max(0.0, min(1.0, float(value) / float(max_value)))


def compute_win_probability(score: Dict, dimension_weights: Dict) -> Dict:
    capability_fit = _norm(score.get('capability_fit', 0), dimension_weights.get('capability_fit', 25))
    accessibility = _norm(score.get('accessibility', 0), dimension_weights.get('accessibility', 20))
    agency_fit = _norm(score.get('agency_fit', 0), dimension_weights.get('agency_fit', 15))
    competition_inverse = 1.0 - _norm(score.get('competition_risk', 0), dimension_weights.get('competition_risk', 10))
    timing = _norm(score.get('timing_actionability', 0), dimension_weights.get('timing_actionability', 10))
    compliance_feasibility = score.get('compliance_feasibility', 0.5)
    past_performance_match = score.get('past_performance_match', 0.5)

    probability = (
        0.30 * capability_fit +
        0.20 * accessibility +
        0.15 * agency_fit +
        0.10 * competition_inverse +
        0.10 * timing +
        0.05 * compliance_feasibility +
        0.10 * past_performance_match
    )
    probability = max(0.0, min(1.0, probability))

    if probability >= 0.67:
        label = 'High'
    elif probability >= 0.45:
        label = 'Medium'
    else:
        label = 'Low'

    return {
        'win_probability_value': round(probability, 4),
        'win_probability': label,
    }
