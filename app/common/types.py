from dataclasses import dataclass, fields, is_dataclass, replace
from typing import Any, Dict, Iterator, List, Optional, Tuple


def _serialize_value(value: Any) -> Any:
    if isinstance(value, MappingBackedResult):
        return value.as_dict()
    if is_dataclass(value):
        return {
            field.name: _serialize_value(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, dict):
        return {key: _serialize_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_serialize_value(item) for item in value)
    return value


class MappingBackedResult:
    __serialize_unwrap_field__: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        unwrap_field = self.__serialize_unwrap_field__
        if unwrap_field:
            return _serialize_value(getattr(self, unwrap_field))
        return {
            field.name: _serialize_value(getattr(self, field.name))
            for field in fields(self)
        }

    def __getitem__(self, key: str) -> Any:
        return self.as_dict()[key]

    def get(self, key: str, default: Any = None) -> Any:
        return self.as_dict().get(key, default)

    def __contains__(self, key: str) -> bool:
        return key in self.as_dict()

    def __iter__(self) -> Iterator[str]:
        return iter(self.as_dict())

    def __len__(self) -> int:
        return len(self.as_dict())

    def keys(self):
        return self.as_dict().keys()

    def items(self):
        return self.as_dict().items()

    def values(self):
        return self.as_dict().values()

    def with_updates(self, **changes):
        return replace(self, **changes)


def as_mapping_dict(value: Any) -> Any:
    return _serialize_value(value)


def coerce_classification_result(value: Any) -> "ClassificationResult":
    if isinstance(value, ClassificationResult):
        return value
    payload = as_mapping_dict(value) or {}
    return ClassificationResult(
        go_type=str(payload.get('go_type', '') or ''),
        tier=str(payload.get('tier', '') or ''),
        effort_level=str(payload.get('effort_level', '') or ''),
        workflow_status=str(payload.get('workflow_status', '') or ''),
        classification_basis=dict(payload.get('classification_basis', {}) or {}),
    )


def coerce_workflow_state_result(value: Any) -> "WorkflowStateResult":
    if isinstance(value, WorkflowStateResult):
        return value
    payload = as_mapping_dict(value) or {}
    return WorkflowStateResult(
        proposal_status=str(payload.get('proposal_status', '') or ''),
        submission_mode=payload.get('submission_mode'),
        submission_status=str(payload.get('submission_status', '') or ''),
        workflow_status=str(payload.get('workflow_status', '') or ''),
    )


def coerce_rule_evaluation_result(value: Any) -> "RuleEvaluationResult":
    if isinstance(value, RuleEvaluationResult):
        return value
    payload = as_mapping_dict(value) or {}
    return RuleEvaluationResult(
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


def coerce_hard_rule_evaluation_result(value: Any) -> "HardRuleEvaluationResult":
    if isinstance(value, HardRuleEvaluationResult):
        return value
    payload = as_mapping_dict(value) or {}
    return HardRuleEvaluationResult(
        hard_disposition=str(payload.get('hard_disposition', '') or ''),
        hard_reasons=list(payload.get('hard_reasons', []) or []),
        watch_reasons=list(payload.get('watch_reasons', []) or []),
        hard_flags=dict(payload.get('hard_flags', {}) or {}),
    )


def coerce_submission_package_result(value: Any) -> "SubmissionPackageResult":
    if isinstance(value, SubmissionPackageResult):
        return value
    payload = as_mapping_dict(value) or {}
    return SubmissionPackageResult(
        base_dir=str(payload.get('base_dir', '') or ''),
        package_type=str(payload.get('package_type', '') or ''),
        review_policy=dict(payload.get('review_policy', {}) or {}),
        email_subject=str(payload.get('email_subject', '') or ''),
        email_body=str(payload.get('email_body', '') or ''),
        validation=dict(payload.get('validation', {}) or {}),
        written_files=list(payload.get('written_files', []) or []),
        metadata_path=str(payload.get('metadata_path', '') or ''),
        checklist_path=str(payload.get('checklist_path', '') or ''),
        manifest_path=str(payload.get('manifest_path', '') or ''),
        compliance_matrix_path=str(payload.get('compliance_matrix_path', '') or ''),
        proposal_docx_path=payload.get('proposal_docx_path'),
    )


@dataclass(frozen=True)
class ScoredOpportunity(MappingBackedResult):
    score: Dict[str, Any]
    opportunity: Dict[str, Any]
    recommendation: str
    classification: Dict[str, Any]
    win_probability_value: Optional[float]
    combined_reason: str
    ai_reason: str
    suggested_next_step: str

@dataclass(frozen=True)
class SubmissionPackageResult(MappingBackedResult):
    base_dir: str
    package_type: str
    review_policy: Dict[str, Any]
    email_subject: str
    email_body: str
    validation: Dict[str, Any]
    written_files: List[str]
    metadata_path: str
    checklist_path: str
    manifest_path: str
    compliance_matrix_path: str
    proposal_docx_path: Optional[str] = None

@dataclass(frozen=True)
class ClassificationResult(MappingBackedResult):
    go_type: str
    tier: str
    effort_level: str
    workflow_status: str
    classification_basis: Dict[str, Any]

@dataclass(frozen=True)
class OpportunitySnapshotResult(MappingBackedResult):
    __serialize_unwrap_field__ = 'payload'
    payload: Dict[str, Any]


@dataclass(frozen=True)
class ProposalOpportunityResult(MappingBackedResult):
    __serialize_unwrap_field__ = 'payload'
    payload: Dict[str, Any]


@dataclass(frozen=True)
class ProposalScorePayloadResult(MappingBackedResult):
    __serialize_unwrap_field__ = 'payload'
    payload: Dict[str, Any]


@dataclass(frozen=True)
class OpportunityContactsResult(MappingBackedResult):
    primary_name: str
    primary_email: str
    primary_phone: str
    secondary_name: str
    secondary_email: str
    secondary_phone: str
    contact_address: str
    all: List[Dict[str, Any]]

@dataclass(frozen=True)
class OpportunityRequirementsResult(MappingBackedResult):
    capability_keywords: List[str]
    clearance_required: str
    contract_type: str
    incumbent_risk: str
    response_type: str
    requirement_lines: List[str]
    requirement_parse_confidence: Optional[Any] = None

@dataclass(frozen=True)
class OpportunityScoringSummaryResult(MappingBackedResult):
    capability_fit: int
    accessibility: int
    agency_fit: int
    competition_risk: int
    timing_actionability: int
    contract_type_fit: int
    strategic_value: int
    total_score: int
    win_probability: Any
    model_version: str

@dataclass(frozen=True)
class OpportunityClassificationStateResult(MappingBackedResult):
    tier: str
    go_type: str
    effort_level: str
    classification_basis: Dict[str, Any]

@dataclass(frozen=True)
class OpportunityWorkflowInfoResult(MappingBackedResult):
    assigned_to: Optional[str]
    proposal_status: str
    submission_status: str
    workflow_status: Optional[str] = None
    submission_mode: Optional[str] = None

@dataclass(frozen=True)
class CanonicalOpportunityResult(MappingBackedResult):
    opportunity_id: str
    source: str
    source_record_id: str
    title: str
    agency: str
    sub_agency: str
    office: str
    notice_type: str
    solicitation_number: str
    naics: List[str]
    psc: List[str]
    set_aside: List[str]
    place_of_performance: str
    posted_date: str
    updated_date: str
    due_date: str
    inactive_date: str
    source_status: str
    pipeline_status: str
    raw_description: str
    normalized_description: str
    contacts: OpportunityContactsResult
    attachments: List[Dict[str, Any]]
    links: Dict[str, Any]
    parsed_requirements: OpportunityRequirementsResult
    scoring: OpportunityScoringSummaryResult
    classification: OpportunityClassificationStateResult
    workflow: OpportunityWorkflowInfoResult

@dataclass(frozen=True)
class ProcessingContextResult(MappingBackedResult):
    title: str
    opp_id: str
    notice_id: str
    agency: str
    sub_agency: Optional[str]
    office: str
    rule_eval: Dict[str, Any]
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
class ExistingOpportunityStateResult(MappingBackedResult):
    content_hash: Optional[str]
    email_hash: Optional[str]
    recommendation: Optional[str]
    workflow_status: str

@dataclass(frozen=True)
class ScoreContextResult(MappingBackedResult):
    rule_score: int
    score_breakdown: Dict[str, Any]
    notice_type: Optional[str]
    deadline_date: Optional[str]
    is_past_due: bool
    rule_reasons: List[str]
    hard_disposition: Optional[str]
    hard_reasons: List[str]
    requirements: Dict[str, Any]

@dataclass(frozen=True)
class WorkflowStateResult(MappingBackedResult):
    proposal_status: str
    submission_mode: Optional[str]
    submission_status: str
    workflow_status: str

@dataclass(frozen=True)
class RuleEvaluationResult(MappingBackedResult):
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

@dataclass(frozen=True)
class HardRuleEvaluationResult(MappingBackedResult):
    hard_disposition: str
    hard_reasons: List[str]
    watch_reasons: List[str]
    hard_flags: Dict[str, Any]

@dataclass(frozen=True)
class AIScoreResult(MappingBackedResult):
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
class ArtifactBundleResult(MappingBackedResult):
    content_hash: str
    submission_package: Optional[Any]
    target_dir: str
    result: Any
