import json
from typing import Any, Dict, List, Tuple

from app.common.type_models.opportunity import (
    CanonicalOpportunityResult,
    OpportunityClassificationStateResult,
    OpportunityContactsResult,
    OpportunityRequirementsResult,
    OpportunityScoringSummaryResult,
    OpportunitySnapshotResult,
    OpportunityWorkflowInfoResult,
)
from app.common.type_models.pipeline import WorkflowStateResult
from app.common.type_models.rules import ClassificationResult, RuleEvaluationResult
from app.common.type_models.serialization import to_serializable
from app.common.value_normalizer import normalize_scalar


def _as_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        items = value
    else:
        items = [value]
    result = []
    for item in items:
        if item is None:
            continue
        if isinstance(item, dict):
            for v in item.values():
                if v is not None:
                    text = str(v).strip()
                    if text:
                        result.append(text)
        else:
            text = str(item).strip()
            if text:
                result.append(text)
    return result


def _normalize_status(rule_eval: RuleEvaluationResult) -> Tuple[str, str]:
    pipeline_status = 'rule_passed' if rule_eval.passes else ('rule_watch' if rule_eval.rule_disposition == 'watch' else 'rule_rejected')
    source_status = 'active'
    if rule_eval.is_past_due and rule_eval.notice_type == 'solicitation':
        source_status = 'closed'
    return source_status, pipeline_status


def _normalize_canonical_opportunity(opportunity: Dict[str, Any]) -> CanonicalOpportunityResult:
    payload = to_serializable(opportunity) or {}
    return CanonicalOpportunityResult.from_dict({
        **payload,
        'opportunity_id': normalize_scalar(payload.get('opportunity_id')),
        'source': normalize_scalar(payload.get('source') or 'sam.gov'),
        'source_record_id': normalize_scalar(payload.get('source_record_id')),
        'title': normalize_scalar(payload.get('title')),
        'agency': normalize_scalar(payload.get('agency')),
        'sub_agency': normalize_scalar(payload.get('sub_agency')),
        'office': normalize_scalar(payload.get('office')),
        'notice_type': normalize_scalar(payload.get('notice_type')),
        'solicitation_number': normalize_scalar(payload.get('solicitation_number')),
        'naics': list(payload.get('naics', []) or []),
        'psc': list(payload.get('psc', []) or []),
        'set_aside': list(payload.get('set_aside', []) or []),
        'place_of_performance': normalize_scalar(payload.get('place_of_performance')),
        'posted_date': normalize_scalar(payload.get('posted_date')),
        'updated_date': normalize_scalar(payload.get('updated_date')),
        'due_date': normalize_scalar(payload.get('due_date')),
        'inactive_date': normalize_scalar(payload.get('inactive_date')),
        'source_status': normalize_scalar(payload.get('source_status') or 'active'),
        'pipeline_status': normalize_scalar(payload.get('pipeline_status') or 'rule_passed'),
        'raw_description': normalize_scalar(payload.get('raw_description')),
        'normalized_description': normalize_scalar(payload.get('normalized_description')),
        'contacts': OpportunityContactsResult(**{
            'primary_name': normalize_scalar((payload.get('contacts') or {}).get('primary_name')),
            'primary_email': normalize_scalar((payload.get('contacts') or {}).get('primary_email')),
            'primary_phone': normalize_scalar((payload.get('contacts') or {}).get('primary_phone')),
            'secondary_name': normalize_scalar((payload.get('contacts') or {}).get('secondary_name')),
            'secondary_email': normalize_scalar((payload.get('contacts') or {}).get('secondary_email')),
            'secondary_phone': normalize_scalar((payload.get('contacts') or {}).get('secondary_phone')),
            'contact_address': normalize_scalar((payload.get('contacts') or {}).get('contact_address')),
            'all': list((payload.get('contacts') or {}).get('all', []) or []),
        }),
        'attachments': list(payload.get('attachments', []) or []),
        'links': dict(payload.get('links', {}) or {}),
        'parsed_requirements': OpportunityRequirementsResult(**{
            'capability_keywords': list((payload.get('parsed_requirements') or {}).get('capability_keywords', []) or []),
            'clearance_required': normalize_scalar((payload.get('parsed_requirements') or {}).get('clearance_required')),
            'contract_type': normalize_scalar((payload.get('parsed_requirements') or {}).get('contract_type')),
            'incumbent_risk': normalize_scalar((payload.get('parsed_requirements') or {}).get('incumbent_risk')),
            'response_type': normalize_scalar((payload.get('parsed_requirements') or {}).get('response_type')),
            'requirement_lines': list((payload.get('parsed_requirements') or {}).get('requirement_lines', []) or []),
            'requirement_parse_confidence': (payload.get('parsed_requirements') or {}).get('requirement_parse_confidence'),
        }),
        'scoring': OpportunityScoringSummaryResult(**{
            'capability_fit': int((payload.get('scoring') or {}).get('capability_fit', 0) or 0),
            'accessibility': int((payload.get('scoring') or {}).get('accessibility', 0) or 0),
            'agency_fit': int((payload.get('scoring') or {}).get('agency_fit', 0) or 0),
            'competition_risk': int((payload.get('scoring') or {}).get('competition_risk', 0) or 0),
            'timing_actionability': int((payload.get('scoring') or {}).get('timing_actionability', 0) or 0),
            'contract_type_fit': int((payload.get('scoring') or {}).get('contract_type_fit', 0) or 0),
            'strategic_value': int((payload.get('scoring') or {}).get('strategic_value', 0) or 0),
            'total_score': int((payload.get('scoring') or {}).get('total_score', 0) or 0),
            'win_probability': (payload.get('scoring') or {}).get('win_probability', 0.0),
            'model_version': normalize_scalar((payload.get('scoring') or {}).get('model_version') or 'bd_100_v1'),
        }),
        'classification': OpportunityClassificationStateResult(**{
            'tier': normalize_scalar((payload.get('classification') or {}).get('tier') or 'OPPORTUNITY'),
            'go_type': normalize_scalar((payload.get('classification') or {}).get('go_type') or 'WATCH'),
            'effort_level': normalize_scalar((payload.get('classification') or {}).get('effort_level') or 'low'),
            'classification_basis': dict((payload.get('classification') or {}).get('classification_basis', {}) or {}),
        }),
        'workflow': OpportunityWorkflowInfoResult(**{
            'assigned_to': (payload.get('workflow') or {}).get('assigned_to'),
            'proposal_status': normalize_scalar((payload.get('workflow') or {}).get('proposal_status') or 'not_started'),
            'submission_status': normalize_scalar((payload.get('workflow') or {}).get('submission_status') or 'not_submitted'),
            'workflow_status': (payload.get('workflow') or {}).get('workflow_status'),
            'submission_mode': (payload.get('workflow') or {}).get('submission_mode'),
        }),
    })


def build_opportunity_model(
    record: Dict[str, Any],
    rule_eval: Dict[str, Any],
    raw_description: str,
    normalized_description: str,
    poc_name: str,
    poc_email: str,
    due_date: str,
    inactive_date: str,
    posted_date: str,
    updated_date: str,
    contract_type: str,
    place_of_performance: Any,
    contact_address: str = '',
    contact_details: List[Dict[str, Any]] = None,
):
    if not isinstance(rule_eval, RuleEvaluationResult):
        rule_eval = RuleEvaluationResult.from_dict(rule_eval)
    opp_id = record.get('_id')
    solicitation_number = normalize_scalar(record.get('solicitationNumber'))
    opportunity_id = f"sam:{opp_id}"
    sam_url = f"https://sam.gov/opp/{opp_id}/view"
    source_status, pipeline_status = _normalize_status(rule_eval)
    contact_details = contact_details or []
    primary_contact = contact_details[0] if len(contact_details) > 0 else {}
    secondary_contact = contact_details[1] if len(contact_details) > 1 else {}

    return CanonicalOpportunityResult(
        opportunity_id=opportunity_id,
        source='sam.gov',
        source_record_id=normalize_scalar(opp_id),
        title=normalize_scalar(record.get('title')),
        agency=normalize_scalar(record.get('_extracted_agency') or record.get('department')),
        sub_agency=normalize_scalar(record.get('_extracted_sub_agency') or record.get('subTier')),
        office=normalize_scalar(record.get('_extracted_office') or record.get('office')),
        notice_type=normalize_scalar(rule_eval.notice_type or 'other'),
        solicitation_number=solicitation_number,
        naics=_as_list(rule_eval.naics_code or record.get('naicsCode') or record.get('naics')),
        psc=_as_list(record.get('classificationCode') or record.get('psc')),
        set_aside=_as_list(rule_eval.set_aside or record.get('typeOfSetAsideDescription') or record.get('setAside') or record.get('typeOfSetAside')),
        place_of_performance=normalize_scalar(place_of_performance),
        posted_date=normalize_scalar(posted_date),
        updated_date=normalize_scalar(updated_date),
        due_date=normalize_scalar(due_date),
        inactive_date=normalize_scalar(inactive_date),
        source_status=source_status,
        pipeline_status=pipeline_status,
        raw_description=normalize_scalar(raw_description),
        normalized_description=normalize_scalar(normalized_description),
        contacts=OpportunityContactsResult(
            primary_name=normalize_scalar(poc_name),
            primary_email=normalize_scalar(poc_email),
            primary_phone=normalize_scalar(primary_contact.get('phone')),
            secondary_name=normalize_scalar(secondary_contact.get('name')),
            secondary_email=normalize_scalar(secondary_contact.get('email')),
            secondary_phone=normalize_scalar(secondary_contact.get('phone')),
            contact_address=normalize_scalar(contact_address),
            all=contact_details,
        ),
        attachments=[],
        links={'sam': sam_url},
        parsed_requirements=OpportunityRequirementsResult(
            capability_keywords=[],
            clearance_required='',
            contract_type=normalize_scalar(contract_type),
            incumbent_risk='',
            response_type='',
            requirement_lines=[],
            requirement_parse_confidence=None,
        ),
        scoring=OpportunityScoringSummaryResult(
            capability_fit=0,
            accessibility=0,
            agency_fit=0,
            competition_risk=0,
            timing_actionability=0,
            contract_type_fit=0,
            strategic_value=0,
            total_score=0,
            win_probability=0.0,
            model_version='bd_100_v1',
        ),
        classification=OpportunityClassificationStateResult(
            tier='OPPORTUNITY',
            go_type='WATCH',
            effort_level='low',
            classification_basis={},
        ),
        workflow=OpportunityWorkflowInfoResult(
            assigned_to=None,
            proposal_status='not_started',
            submission_status='not_submitted',
            workflow_status=None,
            submission_mode=None,
        ),
    )


def update_model_requirements(opportunity: Dict[str, Any], requirements: Dict[str, Any]) -> CanonicalOpportunityResult:
    opportunity_payload = to_serializable(_normalize_canonical_opportunity(opportunity))
    prior_requirements = opportunity_payload.get('parsed_requirements', {}) or {}
    opportunity_payload['parsed_requirements'] = OpportunityRequirementsResult(
        capability_keywords=requirements.get('capability_keywords', []),
        clearance_required=requirements.get('clearance_required', ''),
        contract_type=requirements.get('contract_type', '') or prior_requirements.get('contract_type', ''),
        incumbent_risk=requirements.get('incumbent_risk', ''),
        response_type=requirements.get('response_type', ''),
        requirement_lines=requirements.get('requirement_lines', []),
        requirement_parse_confidence=requirements.get('requirement_parse_confidence'),
    )
    return _normalize_canonical_opportunity({
        **opportunity_payload,
        'parsed_requirements': opportunity_payload['parsed_requirements'],
    })


def update_model_attachments(opportunity: Dict[str, Any], attachments: List[Dict[str, Any]]) -> CanonicalOpportunityResult:
    opportunity_payload = to_serializable(_normalize_canonical_opportunity(opportunity))
    return _normalize_canonical_opportunity({
        **opportunity_payload,
        'attachments': attachments or [],
    })


def update_model_scoring(opportunity: Dict[str, Any], score: Dict[str, Any]) -> CanonicalOpportunityResult:
    opportunity_payload = to_serializable(_normalize_canonical_opportunity(opportunity))
    return _normalize_canonical_opportunity({
        **opportunity_payload,
        'scoring': OpportunityScoringSummaryResult(
            capability_fit=score.get('capability_fit', 0),
            accessibility=score.get('accessibility', 0),
            agency_fit=score.get('agency_fit', 0),
            competition_risk=score.get('competition_risk', 0),
            timing_actionability=score.get('timing_actionability', 0),
            contract_type_fit=score.get('contract_type_fit', 0),
            strategic_value=score.get('strategic_value', 0),
            total_score=score.get('total_score', 0),
            win_probability=score.get('win_probability_value', score.get('win_probability', 0.0)),
            model_version=score.get('model_version', 'bd_100_v1'),
        ),
    })


def update_model_classification(opportunity: Dict[str, Any], classification: ClassificationResult) -> CanonicalOpportunityResult:
    opportunity_payload = to_serializable(_normalize_canonical_opportunity(opportunity))
    return _normalize_canonical_opportunity({
        **opportunity_payload,
        'classification': OpportunityClassificationStateResult(
            tier=classification.tier or 'OPPORTUNITY',
            go_type=classification.go_type or 'WATCH',
            effort_level=classification.effort_level or 'low',
            classification_basis=classification.classification_basis or {},
        ),
    })


def update_model_workflow(opportunity: Dict[str, Any], workflow_state: WorkflowStateResult) -> CanonicalOpportunityResult:
    opportunity_payload = to_serializable(_normalize_canonical_opportunity(opportunity))
    current_workflow = opportunity_payload.get('workflow', {}) or {}
    return _normalize_canonical_opportunity({
        **opportunity_payload,
        'workflow': OpportunityWorkflowInfoResult(
            assigned_to=current_workflow.get('assigned_to'),
            proposal_status=workflow_state.proposal_status or 'not_started',
            submission_status=workflow_state.submission_status or 'not_submitted',
            workflow_status=workflow_state.workflow_status or 'DISCOVERED',
            submission_mode=workflow_state.submission_mode,
        ),
    })


def build_snapshot_from_model(opportunity: Dict[str, Any]) -> OpportunitySnapshotResult:
    opportunity = to_serializable(opportunity) or {}
    return OpportunitySnapshotResult({
        'notice_id': normalize_scalar(opportunity.get('solicitation_number') or opportunity.get('source_record_id')),
        'source': opportunity.get('source', 'sam.gov'),
        'title': normalize_scalar(opportunity.get('title')),
        'agency': normalize_scalar(opportunity.get('agency')),
        'subagency': normalize_scalar(opportunity.get('sub_agency')),
        'office': normalize_scalar(opportunity.get('office')),
        'notice_type': normalize_scalar(opportunity.get('notice_type')),
        'naics_code': ', '.join(opportunity.get('naics', [])),
        'set_aside': ', '.join(opportunity.get('set_aside', [])),
        'posted_date': normalize_scalar(opportunity.get('posted_date')),
        'updated_date': normalize_scalar(opportunity.get('updated_date')),
        'deadline': normalize_scalar(opportunity.get('due_date')),
        'inactive_date': normalize_scalar(opportunity.get('inactive_date')),
        'description': normalize_scalar(opportunity.get('normalized_description')),
        'contract_type': normalize_scalar(opportunity.get('parsed_requirements', {}).get('contract_type')),
        'place_of_performance': normalize_scalar(opportunity.get('place_of_performance')),
        'contact_address': normalize_scalar(opportunity.get('contacts', {}).get('contact_address')),
        'poc_name': normalize_scalar(opportunity.get('contacts', {}).get('primary_name')),
        'poc_email': normalize_scalar(opportunity.get('contacts', {}).get('primary_email')),
        'poc_phone': normalize_scalar(opportunity.get('contacts', {}).get('primary_phone')),
        'poc2_name': normalize_scalar(opportunity.get('contacts', {}).get('secondary_name')),
        'poc2_email': normalize_scalar(opportunity.get('contacts', {}).get('secondary_email')),
        'poc2_phone': normalize_scalar(opportunity.get('contacts', {}).get('secondary_phone')),
        'url': normalize_scalar(opportunity.get('links', {}).get('sam')),
        'status': opportunity.get('pipeline_status', 'rule_passed').replace('_', '-').title(),
        'canonical': to_serializable(opportunity),
    })


def write_canonical_opportunity_json(path: str, opportunity: Dict[str, Any]):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(to_serializable(opportunity), f, ensure_ascii=False, indent=2)
