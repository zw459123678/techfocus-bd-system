from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.common.type_models.rules import RuleEvaluationResult
from app.common.type_models.serialization import normalized_payload


@dataclass(frozen=True)
class WorkflowStateResult:
    proposal_status: str
    submission_mode: Optional[str]
    submission_status: str
    workflow_status: str

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "WorkflowStateResult":
        payload = normalized_payload(payload)
        return cls(
            proposal_status=str(payload.get('proposal_status', '') or ''),
            submission_mode=payload.get('submission_mode'),
            submission_status=str(payload.get('submission_status', '') or ''),
            workflow_status=str(payload.get('workflow_status', '') or ''),
        )


@dataclass(frozen=True)
class ProcessingContextResult:
    title: str
    opp_id: str
    notice_id: str
    agency: str
    sub_agency: Optional[str]
    office: str
    rule_eval: RuleEvaluationResult
    raw_desc: str
    desc: str
    poc_name: str
    poc_email: str
    contact_details: List[Dict[str, Any]]
    contact_address: str
    deadline: str
    inactive_date: str
    posted_date: str
    updated_date: str
    contract_type: str
    place_of_performance: str
    opportunity: Any
    snapshot: Any
    requirements: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class ExistingOpportunityStateResult:
    content_hash: Optional[str]
    rules_hash: Optional[str]
    email_hash: Optional[str]
    recommendation: Optional[str]
    workflow_status: str
    proposal_status: str = 'not_started'
    submission_status: str = 'not_submitted'


@dataclass(frozen=True)
class ScoreContextResult:
    rule_score: int
    score_breakdown: Dict[str, Any]
    notice_type: Optional[str]
    deadline_date: Optional[str]
    is_past_due: bool
    rule_reasons: List[str]
    hard_disposition: Optional[str]
    hard_reasons: List[str]
    requirements: Dict[str, Any]


def ensure_workflow_state_result(value: Any) -> WorkflowStateResult:
    if isinstance(value, WorkflowStateResult):
        return value
    return WorkflowStateResult.from_dict(value or {})
