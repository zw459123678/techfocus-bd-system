from dataclasses import asdict, dataclass, field, fields, is_dataclass
from typing import Any, Dict, List, Optional


def _normalized_payload(payload: Any) -> Dict[str, Any]:
    serialized = to_serializable(payload)
    return serialized if isinstance(serialized, dict) else {}


def to_serializable(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        model_fields = fields(value)
        if len(model_fields) == 1 and model_fields[0].metadata.get('serialize_unwrap'):
            return to_serializable(getattr(value, model_fields[0].name))
        return asdict(value)
    if isinstance(value, dict):
        return {key: to_serializable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_serializable(item) for item in value]
    if isinstance(value, tuple):
        return tuple(to_serializable(item) for item in value)
    return value


@dataclass(frozen=True)
class ClassificationResult:
    go_type: str
    tier: str
    effort_level: str
    workflow_status: str
    classification_basis: Dict[str, Any]

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ClassificationResult":
        payload = _normalized_payload(payload)
        return cls(
            go_type=str(payload.get('go_type', '') or ''),
            tier=str(payload.get('tier', '') or ''),
            effort_level=str(payload.get('effort_level', '') or ''),
            workflow_status=str(payload.get('workflow_status', '') or ''),
            classification_basis=dict(payload.get('classification_basis', {}) or {}),
        )


@dataclass(frozen=True)
class WorkflowStateResult:
    proposal_status: str
    submission_mode: Optional[str]
    submission_status: str
    workflow_status: str

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "WorkflowStateResult":
        payload = _normalized_payload(payload)
        return cls(
            proposal_status=str(payload.get('proposal_status', '') or ''),
            submission_mode=payload.get('submission_mode'),
            submission_status=str(payload.get('submission_status', '') or ''),
            workflow_status=str(payload.get('workflow_status', '') or ''),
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
        payload = _normalized_payload(payload)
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
        payload = _normalized_payload(payload)
        return cls(
            hard_disposition=str(payload.get('hard_disposition', '') or ''),
            hard_reasons=list(payload.get('hard_reasons', []) or []),
            watch_reasons=list(payload.get('watch_reasons', []) or []),
            hard_flags=dict(payload.get('hard_flags', {}) or {}),
        )


@dataclass(frozen=True)
class SubmissionPackageResult:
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

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "SubmissionPackageResult":
        payload = _normalized_payload(payload)
        return cls(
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
class ScoredOpportunity:
    score: Dict[str, Any]
    opportunity: Dict[str, Any]
    recommendation: str
    classification: ClassificationResult
    win_probability_value: Optional[float]
    combined_reason: str
    ai_reason: str
    suggested_next_step: str


@dataclass(frozen=True)
class OpportunitySnapshotResult:
    payload: Dict[str, Any] = field(metadata={"serialize_unwrap": True})


@dataclass(frozen=True)
class ProposalOpportunityResult:
    payload: Dict[str, Any] = field(metadata={"serialize_unwrap": True})


@dataclass(frozen=True)
class ProposalScorePayloadResult:
    payload: Dict[str, Any] = field(metadata={"serialize_unwrap": True})


@dataclass(frozen=True)
class OpportunityContactsResult:
    primary_name: str
    primary_email: str
    primary_phone: str
    secondary_name: str
    secondary_email: str
    secondary_phone: str
    contact_address: str
    all: List[Dict[str, Any]]


@dataclass(frozen=True)
class OpportunityRequirementsResult:
    capability_keywords: List[str]
    clearance_required: str
    contract_type: str
    incumbent_risk: str
    response_type: str
    requirement_lines: List[str]
    requirement_parse_confidence: Optional[Any] = None


@dataclass(frozen=True)
class OpportunityScoringSummaryResult:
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
class OpportunityClassificationStateResult:
    tier: str
    go_type: str
    effort_level: str
    classification_basis: Dict[str, Any]


@dataclass(frozen=True)
class OpportunityWorkflowInfoResult:
    assigned_to: Optional[str]
    proposal_status: str
    submission_status: str
    workflow_status: Optional[str] = None
    submission_mode: Optional[str] = None


@dataclass(frozen=True)
class CanonicalOpportunityResult:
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

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "CanonicalOpportunityResult":
        payload = _normalized_payload(payload)
        contacts = payload.get('contacts') or {}
        requirements = payload.get('parsed_requirements') or {}
        scoring = payload.get('scoring') or {}
        classification = payload.get('classification') or {}
        workflow = payload.get('workflow') or {}
        return cls(
            opportunity_id=str(payload.get('opportunity_id', '') or ''),
            source=str(payload.get('source', '') or 'sam.gov'),
            source_record_id=str(payload.get('source_record_id', '') or ''),
            title=str(payload.get('title', '') or ''),
            agency=str(payload.get('agency', '') or ''),
            sub_agency=str(payload.get('sub_agency', '') or ''),
            office=str(payload.get('office', '') or ''),
            notice_type=str(payload.get('notice_type', '') or ''),
            solicitation_number=str(payload.get('solicitation_number', '') or ''),
            naics=list(payload.get('naics', []) or []),
            psc=list(payload.get('psc', []) or []),
            set_aside=list(payload.get('set_aside', []) or []),
            place_of_performance=str(payload.get('place_of_performance', '') or ''),
            posted_date=str(payload.get('posted_date', '') or ''),
            updated_date=str(payload.get('updated_date', '') or ''),
            due_date=str(payload.get('due_date', '') or ''),
            inactive_date=str(payload.get('inactive_date', '') or ''),
            source_status=str(payload.get('source_status', '') or 'active'),
            pipeline_status=str(payload.get('pipeline_status', '') or 'rule_passed'),
            raw_description=str(payload.get('raw_description', '') or ''),
            normalized_description=str(payload.get('normalized_description', '') or ''),
            contacts=OpportunityContactsResult(
                primary_name=str(contacts.get('primary_name', '') or ''),
                primary_email=str(contacts.get('primary_email', '') or ''),
                primary_phone=str(contacts.get('primary_phone', '') or ''),
                secondary_name=str(contacts.get('secondary_name', '') or ''),
                secondary_email=str(contacts.get('secondary_email', '') or ''),
                secondary_phone=str(contacts.get('secondary_phone', '') or ''),
                contact_address=str(contacts.get('contact_address', '') or ''),
                all=list(contacts.get('all', []) or []),
            ),
            attachments=list(payload.get('attachments', []) or []),
            links=dict(payload.get('links', {}) or {}),
            parsed_requirements=OpportunityRequirementsResult(
                capability_keywords=list(requirements.get('capability_keywords', []) or []),
                clearance_required=str(requirements.get('clearance_required', '') or ''),
                contract_type=str(requirements.get('contract_type', '') or ''),
                incumbent_risk=str(requirements.get('incumbent_risk', '') or ''),
                response_type=str(requirements.get('response_type', '') or ''),
                requirement_lines=list(requirements.get('requirement_lines', []) or []),
                requirement_parse_confidence=requirements.get('requirement_parse_confidence'),
            ),
            scoring=OpportunityScoringSummaryResult(
                capability_fit=int(scoring.get('capability_fit', 0) or 0),
                accessibility=int(scoring.get('accessibility', 0) or 0),
                agency_fit=int(scoring.get('agency_fit', 0) or 0),
                competition_risk=int(scoring.get('competition_risk', 0) or 0),
                timing_actionability=int(scoring.get('timing_actionability', 0) or 0),
                contract_type_fit=int(scoring.get('contract_type_fit', 0) or 0),
                strategic_value=int(scoring.get('strategic_value', 0) or 0),
                total_score=int(scoring.get('total_score', 0) or 0),
                win_probability=scoring.get('win_probability', 0.0),
                model_version=str(scoring.get('model_version', '') or 'bd_100_v1'),
            ),
            classification=OpportunityClassificationStateResult(
                tier=str(classification.get('tier', '') or 'OPPORTUNITY'),
                go_type=str(classification.get('go_type', '') or 'WATCH'),
                effort_level=str(classification.get('effort_level', '') or 'low'),
                classification_basis=dict(classification.get('classification_basis', {}) or {}),
            ),
            workflow=OpportunityWorkflowInfoResult(
                assigned_to=workflow.get('assigned_to'),
                proposal_status=str(workflow.get('proposal_status', '') or 'not_started'),
                submission_status=str(workflow.get('submission_status', '') or 'not_submitted'),
                workflow_status=workflow.get('workflow_status'),
                submission_mode=workflow.get('submission_mode'),
            ),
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
    email_hash: Optional[str]
    recommendation: Optional[str]
    workflow_status: str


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
class ArtifactBundleResult:
    content_hash: str
    submission_package: Optional[Any]
    target_dir: str
    result: Any
