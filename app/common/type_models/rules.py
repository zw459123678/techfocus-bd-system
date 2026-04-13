from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.common.type_models.serialization import normalized_payload


@dataclass(frozen=True)
class ClassificationResult:
    go_type: str
    tier: str
    effort_level: str
    workflow_status: str
    classification_basis: Dict[str, Any]

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ClassificationResult":
        payload = normalized_payload(payload)
        return cls(
            go_type=str(payload.get('go_type', '') or ''),
            tier=str(payload.get('tier', '') or ''),
            effort_level=str(payload.get('effort_level', '') or ''),
            workflow_status=str(payload.get('workflow_status', '') or ''),
            classification_basis=dict(payload.get('classification_basis', {}) or {}),
        )


@dataclass(frozen=True)
class RuleEvaluationResult:
    passes: bool
    rule_score: int
    score_breakdown: Dict[str, int]
    naics_code: Any
    set_aside: Any
    agency: str
    naics_match: bool
    preferred_set_aside: bool
    preferred_agency: bool
    matched_keywords: List[str]
    excluded_keywords: List[str]
    reasons: List[str]
    watch_reasons: List[str]
    rule_disposition: str
    notice_type: str
    deadline_date: Optional[str]
    is_past_due: bool
    high_fit_capture_signal: bool

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "RuleEvaluationResult":
        payload = normalized_payload(payload)
        return cls(
            passes=bool(payload.get('passes')),
            rule_score=int(payload.get('rule_score', 0) or 0),
            score_breakdown=dict(payload.get('score_breakdown', {}) or {}),
            naics_code=payload.get('naics_code'),
            set_aside=payload.get('set_aside'),
            agency=str(payload.get('agency', '') or ''),
            naics_match=bool(payload.get('naics_match')),
            preferred_set_aside=bool(payload.get('preferred_set_aside')),
            preferred_agency=bool(payload.get('preferred_agency')),
            matched_keywords=list(payload.get('matched_keywords', []) or []),
            excluded_keywords=list(payload.get('excluded_keywords', []) or []),
            reasons=list(payload.get('reasons', []) or []),
            watch_reasons=list(payload.get('watch_reasons', []) or []),
            rule_disposition=str(payload.get('rule_disposition', '') or ''),
            notice_type=str(payload.get('notice_type', '') or ''),
            deadline_date=payload.get('deadline_date'),
            is_past_due=bool(payload.get('is_past_due')),
            high_fit_capture_signal=bool(payload.get('high_fit_capture_signal')),
        )


@dataclass(frozen=True)
class HardRuleEvaluationResult:
    hard_disposition: str
    hard_reasons: List[str]
    watch_reasons: List[str]
    hard_flags: Dict[str, Any]

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "HardRuleEvaluationResult":
        payload = normalized_payload(payload)
        return cls(
            hard_disposition=str(payload.get('hard_disposition', '') or ''),
            hard_reasons=list(payload.get('hard_reasons', []) or []),
            watch_reasons=list(payload.get('watch_reasons', []) or []),
            hard_flags=dict(payload.get('hard_flags', {}) or {}),
        )


@dataclass(frozen=True)
class AIScoreResult:
    recommendation: str
    win_probability: str
    reason: str
    risks: List[str]
    missing_capabilities: List[str]
    suggested_next_step: str
    core_work_type: str
    is_true_it_opportunity: bool
    platform_dependency: str
    mandatory_blockers: List[str]


@dataclass(frozen=True)
class ScoredOpportunity:
    score: Dict[str, Any]
    opportunity: Dict[str, Any]
    recommendation: str
    classification: ClassificationResult
    win_probability_value: Optional[float]
    combined_reason: str
    ai_reason: str
    suggested_next_step: str


def ensure_classification_result(value: Any) -> ClassificationResult:
    if isinstance(value, ClassificationResult):
        return value
    return ClassificationResult.from_dict(value or {})


def ensure_rule_evaluation_result(value: Any) -> RuleEvaluationResult:
    if isinstance(value, RuleEvaluationResult):
        return value
    return RuleEvaluationResult.from_dict(value or {})


def ensure_hard_rule_evaluation_result(value: Any) -> HardRuleEvaluationResult:
    if isinstance(value, HardRuleEvaluationResult):
        return value
    return HardRuleEvaluationResult.from_dict(value or {})
