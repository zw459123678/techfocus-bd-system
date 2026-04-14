from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.common.type_models.rules import ClassificationResult
from app.common.type_models.serialization import normalized_payload


@dataclass(frozen=True)
class ProposalOpportunityResult:
    title: str = ""
    notice_id: str = ""
    agency: str = ""
    subagency: str = ""
    office: str = ""
    naics_code: str = ""
    set_aside: str = ""
    deadline: str = ""
    url: str = ""
    description: str = ""
    notice_type: str = ""
    clearance_required: str = ""
    response_type: str = ""
    contract_type: str = ""
    contract_vehicle: str = ""

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ProposalOpportunityResult":
        payload = normalized_payload(payload)
        return cls(
            title=str(payload.get("title", "") or ""),
            notice_id=str(payload.get("notice_id", "") or ""),
            agency=str(payload.get("agency", "") or ""),
            subagency=str(payload.get("subagency", "") or ""),
            office=str(payload.get("office", "") or ""),
            naics_code=str(payload.get("naics_code", "") or ""),
            set_aside=str(payload.get("set_aside", "") or ""),
            deadline=str(payload.get("deadline", "") or ""),
            url=str(payload.get("url", "") or ""),
            description=str(payload.get("description", "") or ""),
            notice_type=str(payload.get("notice_type", "") or ""),
            clearance_required=str(payload.get("clearance_required", "") or ""),
            response_type=str(payload.get("response_type", "") or ""),
            contract_type=str(payload.get("contract_type", "") or ""),
            contract_vehicle=str(payload.get("contract_vehicle", "") or ""),
        )


@dataclass(frozen=True)
class ProposalScorePayloadResult:
    recommendation: str = ""
    win_probability: Any = ""
    reason: str = ""
    risks: List[str] = field(default_factory=list)
    missing_capabilities: List[str] = field(default_factory=list)
    suggested_next_step: str = ""
    classification: ClassificationResult = field(
        default_factory=lambda: ClassificationResult(
            go_type="",
            tier="",
            effort_level="",
            workflow_status="",
            classification_basis={},
        )
    )
    requirements: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ProposalScorePayloadResult":
        payload = normalized_payload(payload)
        return cls(
            recommendation=str(payload.get("recommendation", "") or ""),
            win_probability=payload.get("win_probability", ""),
            reason=str(payload.get("reason", "") or ""),
            risks=list(payload.get("risks", []) or []),
            missing_capabilities=list(payload.get("missing_capabilities", []) or []),
            suggested_next_step=str(payload.get("suggested_next_step", "") or ""),
            classification=ClassificationResult.from_dict(payload.get("classification", {}) or {}),
            requirements=dict(payload.get("requirements", {}) or {}),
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
    proposal_pdf_path: Optional[str] = None
    proposal_storage_provider: Optional[str] = None
    proposal_storage_path: Optional[str] = None
    proposal_remote_storage_provider: Optional[str] = None
    proposal_remote_storage_path: Optional[str] = None
    proposal_remote_storage_url: Optional[str] = None
    proposal_pdf_storage_path: Optional[str] = None
    proposal_pdf_remote_storage_path: Optional[str] = None
    proposal_pdf_remote_storage_url: Optional[str] = None

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "SubmissionPackageResult":
        payload = normalized_payload(payload)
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
            proposal_pdf_path=payload.get('proposal_pdf_path'),
            proposal_storage_provider=payload.get('proposal_storage_provider'),
            proposal_storage_path=payload.get('proposal_storage_path'),
            proposal_remote_storage_provider=payload.get('proposal_remote_storage_provider'),
            proposal_remote_storage_path=payload.get('proposal_remote_storage_path'),
            proposal_remote_storage_url=payload.get('proposal_remote_storage_url'),
            proposal_pdf_storage_path=payload.get('proposal_pdf_storage_path'),
            proposal_pdf_remote_storage_path=payload.get('proposal_pdf_remote_storage_path'),
            proposal_pdf_remote_storage_url=payload.get('proposal_pdf_remote_storage_url'),
        )


@dataclass(frozen=True)
class ArtifactBundleResult:
    content_hash: str
    submission_package: Optional[Any]
    target_dir: str
    result: Any
    artifacts_reused: bool = False


def ensure_proposal_opportunity_result(value: Any) -> ProposalOpportunityResult:
    if isinstance(value, ProposalOpportunityResult):
        return value
    return ProposalOpportunityResult.from_dict(value or {})


def ensure_proposal_score_payload_result(value: Any) -> ProposalScorePayloadResult:
    if isinstance(value, ProposalScorePayloadResult):
        return value
    return ProposalScorePayloadResult.from_dict(value or {})


def ensure_submission_package_result(value: Any) -> SubmissionPackageResult:
    if isinstance(value, SubmissionPackageResult):
        return value
    return SubmissionPackageResult.from_dict(value or {})
