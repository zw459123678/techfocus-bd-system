from dataclasses import dataclass, replace
from typing import Any, Dict, Iterator, List, Optional, Tuple


class MappingBackedResult:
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
    if isinstance(value, MappingBackedResult):
        return value.as_dict()
    return value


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

    def as_dict(self) -> Dict[str, Any]:
        return {
            'score': as_mapping_dict(self.score),
            'opportunity': self.opportunity,
            'recommendation': self.recommendation,
            'classification': as_mapping_dict(self.classification),
            'win_probability_value': self.win_probability_value,
            'combined_reason': self.combined_reason,
            'ai_reason': self.ai_reason,
            'suggested_next_step': self.suggested_next_step,
        }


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

    def as_dict(self) -> Dict[str, Any]:
        return {
            'base_dir': self.base_dir,
            'package_type': self.package_type,
            'review_policy': self.review_policy,
            'email_subject': self.email_subject,
            'email_body': self.email_body,
            'validation': self.validation,
            'written_files': self.written_files,
            'metadata_path': self.metadata_path,
            'checklist_path': self.checklist_path,
            'manifest_path': self.manifest_path,
            'compliance_matrix_path': self.compliance_matrix_path,
            'proposal_docx_path': self.proposal_docx_path,
        }


@dataclass(frozen=True)
class ClassificationResult(MappingBackedResult):
    go_type: str
    tier: str
    effort_level: str
    workflow_status: str
    classification_basis: Dict[str, Any]

    def as_dict(self) -> Dict[str, Any]:
        return {
            'go_type': self.go_type,
            'tier': self.tier,
            'effort_level': self.effort_level,
            'workflow_status': self.workflow_status,
            'classification_basis': self.classification_basis,
        }


@dataclass(frozen=True)
class OpportunitySnapshotResult(MappingBackedResult):
    payload: Dict[str, Any]

    def as_dict(self) -> Dict[str, Any]:
        return dict(self.payload)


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
    opportunity: Dict[str, Any]
    snapshot: Dict[str, Any]
    requirements: Optional[Dict[str, Any]] = None

    def as_dict(self) -> Dict[str, Any]:
        return {
            'title': self.title,
            'opp_id': self.opp_id,
            'notice_id': self.notice_id,
            'agency': self.agency,
            'sub_agency': self.sub_agency,
            'office': self.office,
            'rule_eval': self.rule_eval,
            'raw_desc': self.raw_desc,
            'desc': self.desc,
            'poc_name': self.poc_name,
            'poc_email': self.poc_email,
            'contact_details': self.contact_details,
            'contact_address': self.contact_address,
            'deadline': self.deadline,
            'inactive_date': self.inactive_date,
            'posted_date': self.posted_date,
            'updated_date': self.updated_date,
            'contract_type': self.contract_type,
            'place_of_performance': self.place_of_performance,
            'requirements': self.requirements,
            'opportunity': self.opportunity,
            'snapshot': self.snapshot,
        }


@dataclass(frozen=True)
class ExistingOpportunityStateResult(MappingBackedResult):
    content_hash: Optional[str]
    email_hash: Optional[str]
    recommendation: Optional[str]
    workflow_status: str

    def as_dict(self) -> Dict[str, Any]:
        return {
            'content_hash': self.content_hash,
            'email_hash': self.email_hash,
            'recommendation': self.recommendation,
            'workflow_status': self.workflow_status,
        }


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

    def as_dict(self) -> Dict[str, Any]:
        return {
            'rule_score': self.rule_score,
            'score_breakdown': self.score_breakdown,
            'notice_type': self.notice_type,
            'deadline_date': self.deadline_date,
            'is_past_due': self.is_past_due,
            'rule_reasons': self.rule_reasons,
            'hard_disposition': self.hard_disposition,
            'hard_reasons': self.hard_reasons,
            'requirements': self.requirements,
        }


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

    def as_dict(self) -> Dict[str, Any]:
        return {
            'passes': self.passes,
            'rule_score': self.rule_score,
            'score_breakdown': self.score_breakdown,
            'naics_code': self.naics_code,
            'set_aside': self.set_aside,
            'agency': self.agency,
            'naics_match': self.naics_match,
            'preferred_set_aside': self.preferred_set_aside,
            'preferred_agency': self.preferred_agency,
            'matched_keywords': self.matched_keywords,
            'excluded_keywords': self.excluded_keywords,
            'reasons': self.reasons,
            'watch_reasons': self.watch_reasons,
            'rule_disposition': self.rule_disposition,
            'notice_type': self.notice_type,
            'deadline_date': self.deadline_date,
            'is_past_due': self.is_past_due,
            'high_fit_capture_signal': self.high_fit_capture_signal,
        }


@dataclass(frozen=True)
class HardRuleEvaluationResult(MappingBackedResult):
    hard_disposition: str
    hard_reasons: List[str]
    watch_reasons: List[str]
    hard_flags: Dict[str, Any]

    def as_dict(self) -> Dict[str, Any]:
        return {
            'hard_disposition': self.hard_disposition,
            'hard_reasons': self.hard_reasons,
            'watch_reasons': self.watch_reasons,
            'hard_flags': self.hard_flags,
        }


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

    def as_dict(self) -> Dict[str, Any]:
        return {
            'recommendation': self.recommendation,
            'win_probability': self.win_probability,
            'reason': self.reason,
            'risks': self.risks,
            'missing_capabilities': self.missing_capabilities,
            'suggested_next_step': self.suggested_next_step,
            'core_work_type': self.core_work_type,
            'is_true_it_opportunity': self.is_true_it_opportunity,
            'platform_dependency': self.platform_dependency,
            'mandatory_blockers': self.mandatory_blockers,
        }


@dataclass(frozen=True)
class ArtifactBundleResult(MappingBackedResult):
    content_hash: str
    submission_package: Optional[Any]
    target_dir: str
    result: Any

    def as_dict(self) -> Dict[str, Any]:
        return {
            'content_hash': self.content_hash,
            'submission_package': self.submission_package,
            'target_dir': self.target_dir,
            'result': self.result,
        }
