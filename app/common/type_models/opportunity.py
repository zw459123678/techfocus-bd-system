from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.common.type_models.serialization import normalized_payload


@dataclass(frozen=True)
class OpportunitySnapshotResult:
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
        payload = normalized_payload(payload)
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
                go_type=str(classification.get('go_type', '') or 'NO_GO'),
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


def ensure_canonical_opportunity_result(value: Any) -> CanonicalOpportunityResult:
    if isinstance(value, CanonicalOpportunityResult):
        return value
    return CanonicalOpportunityResult.from_dict(value or {})
