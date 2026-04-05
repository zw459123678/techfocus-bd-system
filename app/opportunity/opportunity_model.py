import json
from typing import Any, Dict, List, Tuple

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


def _normalize_status(rule_eval: Dict[str, Any]) -> Tuple[str, str]:
    pipeline_status = 'rule_passed' if rule_eval.get('passes') else ('rule_watch' if rule_eval.get('rule_disposition') == 'watch' else 'rule_rejected')
    source_status = 'active'
    if rule_eval.get('is_past_due') and rule_eval.get('notice_type') == 'solicitation':
        source_status = 'closed'
    return source_status, pipeline_status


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
    opp_id = record.get('_id')
    solicitation_number = normalize_scalar(record.get('solicitationNumber'))
    opportunity_id = f"sam:{opp_id}"
    sam_url = f"https://sam.gov/opp/{opp_id}/view"
    source_status, pipeline_status = _normalize_status(rule_eval)
    contact_details = contact_details or []
    primary_contact = contact_details[0] if len(contact_details) > 0 else {}
    secondary_contact = contact_details[1] if len(contact_details) > 1 else {}

    return {
        'opportunity_id': opportunity_id,
        'source': 'sam.gov',
        'source_record_id': normalize_scalar(opp_id),
        'title': normalize_scalar(record.get('title')),
        'agency': normalize_scalar(record.get('_extracted_agency') or record.get('department')),
        'sub_agency': normalize_scalar(record.get('_extracted_sub_agency') or record.get('subTier')),
        'office': normalize_scalar(record.get('_extracted_office') or record.get('office')),
        'notice_type': normalize_scalar(rule_eval.get('notice_type', 'other')),
        'solicitation_number': solicitation_number,
        'naics': _as_list(rule_eval.get('naics_code') or record.get('naicsCode') or record.get('naics')),
        'psc': _as_list(record.get('classificationCode') or record.get('psc')),
        'set_aside': _as_list(rule_eval.get('set_aside') or record.get('typeOfSetAsideDescription') or record.get('setAside') or record.get('typeOfSetAside')),
        'place_of_performance': normalize_scalar(place_of_performance),
        'posted_date': normalize_scalar(posted_date),
        'updated_date': normalize_scalar(updated_date),
        'due_date': normalize_scalar(due_date),
        'inactive_date': normalize_scalar(inactive_date),
        'source_status': source_status,
        'pipeline_status': pipeline_status,
        'raw_description': normalize_scalar(raw_description),
        'normalized_description': normalize_scalar(normalized_description),
        'contacts': {
            'primary_name': normalize_scalar(poc_name),
            'primary_email': normalize_scalar(poc_email),
            'primary_phone': normalize_scalar(primary_contact.get('phone')),
            'secondary_name': normalize_scalar(secondary_contact.get('name')),
            'secondary_email': normalize_scalar(secondary_contact.get('email')),
            'secondary_phone': normalize_scalar(secondary_contact.get('phone')),
            'contact_address': normalize_scalar(contact_address),
            'all': contact_details,
        },
        'attachments': [],
        'links': {
            'sam': sam_url,
        },
        'parsed_requirements': {
            'capability_keywords': [],
            'clearance_required': '',
            'contract_type': normalize_scalar(contract_type),
            'incumbent_risk': '',
            'response_type': '',
        },
        'scoring': {
            'capability_fit': 0,
            'accessibility': 0,
            'agency_fit': 0,
            'competition_risk': 0,
            'timing_actionability': 0,
            'contract_type_fit': 0,
            'strategic_value': 0,
            'total_score': 0,
            'win_probability': 0.0,
            'model_version': 'bd_100_v1',
        },
        'classification': {
            'tier': 'OPPORTUNITY',
            'go_type': 'WATCH',
            'effort_level': 'low',
        },
        'workflow': {
            'assigned_to': None,
            'proposal_status': 'not_started',
            'submission_status': 'not_submitted',
        },
    }


def update_model_requirements(opportunity: Dict[str, Any], requirements: Dict[str, Any]) -> Dict[str, Any]:
    opportunity['parsed_requirements'] = {
        'capability_keywords': requirements.get('capability_keywords', []),
        'clearance_required': requirements.get('clearance_required', ''),
        'contract_type': requirements.get('contract_type', '') or opportunity.get('parsed_requirements', {}).get('contract_type', ''),
        'incumbent_risk': requirements.get('incumbent_risk', ''),
        'response_type': requirements.get('response_type', ''),
        'requirement_lines': requirements.get('requirement_lines', []),
        'requirement_parse_confidence': requirements.get('requirement_parse_confidence'),
    }
    return opportunity


def update_model_attachments(opportunity: Dict[str, Any], attachments: List[Dict[str, Any]]) -> Dict[str, Any]:
    opportunity['attachments'] = attachments or []
    return opportunity


def update_model_scoring(opportunity: Dict[str, Any], score: Dict[str, Any]) -> Dict[str, Any]:
    opportunity['scoring'] = {
        'capability_fit': score.get('capability_fit', 0),
        'accessibility': score.get('accessibility', 0),
        'agency_fit': score.get('agency_fit', 0),
        'competition_risk': score.get('competition_risk', 0),
        'timing_actionability': score.get('timing_actionability', 0),
        'contract_type_fit': score.get('contract_type_fit', 0),
        'strategic_value': score.get('strategic_value', 0),
        'total_score': score.get('total_score', 0),
        'win_probability': score.get('win_probability_value', score.get('win_probability', 0.0)),
        'model_version': score.get('model_version', 'bd_100_v1'),
    }
    return opportunity


def update_model_classification(opportunity: Dict[str, Any], classification: Dict[str, Any]) -> Dict[str, Any]:
    opportunity['classification'] = {
        'tier': classification.get('tier', 'OPPORTUNITY'),
        'go_type': classification.get('go_type', 'WATCH'),
        'effort_level': classification.get('effort_level', 'low'),
        'classification_basis': classification.get('classification_basis', {}),
    }
    return opportunity


def update_model_workflow(opportunity: Dict[str, Any], workflow_state: Dict[str, Any]) -> Dict[str, Any]:
    opportunity['workflow'] = {
        'assigned_to': opportunity.get('workflow', {}).get('assigned_to'),
        'proposal_status': workflow_state.get('proposal_status', 'not_started'),
        'submission_status': workflow_state.get('submission_status', 'not_submitted'),
        'workflow_status': workflow_state.get('workflow_status', 'DISCOVERED'),
        'submission_mode': workflow_state.get('submission_mode'),
    }
    return opportunity


def build_snapshot_from_model(opportunity: Dict[str, Any]) -> Dict[str, Any]:
    return {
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
        'canonical': opportunity,
    }


def write_canonical_opportunity_json(path: str, opportunity: Dict[str, Any]):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(opportunity, f, ensure_ascii=False, indent=2)
