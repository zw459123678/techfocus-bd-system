from dataclasses import dataclass
from typing import Any, Dict, List, Optional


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
        }
