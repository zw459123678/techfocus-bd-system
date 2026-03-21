from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class ScoredOpportunity:
    score: Dict[str, Any]
    opportunity: Dict[str, Any]
    recommendation: str
    classification: Dict[str, Any]
    win_probability_value: Optional[float]
    combined_reason: str
    ai_reason: str
    suggested_next_step: str

    def as_dict(self) -> Dict[str, Any]:
        return {
            'score': self.score,
            'opportunity': self.opportunity,
            'recommendation': self.recommendation,
            'classification': self.classification,
            'win_probability_value': self.win_probability_value,
            'combined_reason': self.combined_reason,
            'ai_reason': self.ai_reason,
            'suggested_next_step': self.suggested_next_step,
        }
