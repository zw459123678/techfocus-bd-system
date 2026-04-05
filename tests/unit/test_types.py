from app.common.types import ScoredOpportunity


def test_scored_opportunity_as_dict_round_trip():
    payload = ScoredOpportunity(
        score={'total_score': 80},
        opportunity={'title': 'Example'},
        recommendation='GO',
        classification={'go_type': 'GO_BID'},
        win_probability_value=0.75,
        combined_reason='Rules: fit\nAI: strong fit',
        ai_reason='strong fit',
        suggested_next_step='Submit',
    ).as_dict()

    assert payload['recommendation'] == 'GO'
    assert payload['classification']['go_type'] == 'GO_BID'
    assert payload['win_probability_value'] == 0.75
