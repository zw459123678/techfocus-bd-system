import json
from typing import Dict


def persist_score(cur, notice_id: str, rule_eval: Dict, classification: Dict, recommendation: str, score: Dict, combined_reason: str, suggested_next_step: str, win_probability_value):
    cur.execute(
        '''
        INSERT INTO opportunity_scores 
        (notice_id, fit_score, access_score, timing_score, competition_score, strategic_score, total_score, rule_score, ai_score, recommendation, win_probability, win_probability_value, reason, risks, missing_capabilities, suggested_next_step)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (notice_id) DO UPDATE SET
            fit_score = EXCLUDED.fit_score,
            access_score = EXCLUDED.access_score,
            timing_score = EXCLUDED.timing_score,
            competition_score = EXCLUDED.competition_score,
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
            rule_eval.get('score_breakdown', {}).get('include_keywords', 0),
            (rule_eval.get('score_breakdown', {}).get('preferred_set_aside', 0) + rule_eval.get('score_breakdown', {}).get('preferred_agency', 0)),
            max(0, 10 + int(rule_eval.get('score_breakdown', {}).get('time_filter', 0))),
            max(0, 10 - abs(int(rule_eval.get('score_breakdown', {}).get('exclude_penalty', 0)))),
            max(0, int(rule_eval.get('score_breakdown', {}).get('notice_type_adjustment', 0)) + int(rule_eval.get('score_breakdown', {}).get('preferred_agency', 0))),
            rule_eval.get('rule_score', 0),
            rule_eval.get('rule_score', 0),
            json.dumps({
                'recommendation': recommendation,
                'classification': classification,
                'score_breakdown': rule_eval.get('score_breakdown', {}),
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
