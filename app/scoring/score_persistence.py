import json
from typing import Dict

from app.common.type_models.rules import ClassificationResult, RuleEvaluationResult, ensure_classification_result


def persist_score(cur, notice_id: str, rule_eval: RuleEvaluationResult, classification: ClassificationResult, recommendation: str, score: Dict, combined_reason: str, suggested_next_step: str, win_probability_value):
    classification = ensure_classification_result(classification)
    cur.execute(
        '''
        INSERT INTO opportunity_scores 
        (notice_id, fit_score, access_score, agency_fit_score, timing_score, competition_score, contract_type_score, strategic_score, total_score, rule_score, ai_score, recommendation, win_probability, win_probability_value, reason, risks, missing_capabilities, suggested_next_step)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (notice_id) DO UPDATE SET
            fit_score = EXCLUDED.fit_score,
            access_score = EXCLUDED.access_score,
            agency_fit_score = EXCLUDED.agency_fit_score,
            timing_score = EXCLUDED.timing_score,
            competition_score = EXCLUDED.competition_score,
            contract_type_score = EXCLUDED.contract_type_score,
            strategic_score = EXCLUDED.strategic_score,
            total_score = EXCLUDED.total_score,
            rule_score = EXCLUDED.rule_score,
            ai_score = EXCLUDED.ai_score,
            recommendation = EXCLUDED.recommendation,
            win_probability = EXCLUDED.win_probability,
            win_probability_value = EXCLUDED.win_probability_value,
            reason = EXCLUDED.reason,
            risks = EXCLUDED.risks,
            missing_capabilities = EXCLUDED.missing_capabilities,
            suggested_next_step = EXCLUDED.suggested_next_step
        ''',
        (
            notice_id,
            score.get('capability_fit', 0),
            score.get('accessibility', 0),
            score.get('agency_fit', 0),
            score.get('timing_actionability', 0),
            score.get('competition_risk', 0),
            score.get('contract_type_fit', 0),
            score.get('strategic_value', 0),
            score.get('total_score', 0),
            rule_eval.rule_score,
            json.dumps({
                'recommendation': recommendation,
                'classification': {
                    'go_type': classification.go_type,
                    'tier': classification.tier,
                    'effort_level': classification.effort_level,
                    'workflow_status': classification.workflow_status,
                    'classification_basis': classification.classification_basis,
                },
                'score_breakdown': {
                    'capability_fit': score.get('capability_fit', 0),
                    'accessibility': score.get('accessibility', 0),
                    'agency_fit': score.get('agency_fit', 0),
                    'competition_risk': score.get('competition_risk', 0),
                    'timing_actionability': score.get('timing_actionability', 0),
                    'contract_type_fit': score.get('contract_type_fit', 0),
                    'strategic_value': score.get('strategic_value', 0),
                    'total_score': score.get('total_score', 0),
                },
                'rule_context': rule_eval.score_breakdown,
                'model_version': score.get('model_version', 'bd_100_v1'),
            }),
            recommendation,
            score.get('win_probability', ''),
            win_probability_value,
            combined_reason,
            json.dumps(score.get('risks', [])),
            json.dumps(score.get('missing_capabilities', [])),
            suggested_next_step,
        )
    )
