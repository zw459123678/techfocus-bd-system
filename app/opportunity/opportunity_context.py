from typing import Dict


def _extract_detail_naics(detail_record):
    if not isinstance(detail_record, dict):
        return None
    naics = detail_record.get('naics')
    if not isinstance(naics, list):
        return None
    values = []
    for item in naics:
        if isinstance(item, dict):
            code = item.get('code')
            if isinstance(code, list):
                values.extend([str(v).strip() for v in code if str(v).strip()])
            elif code:
                values.append(str(code).strip())
            elif item.get('id'):
                values.append(str(item.get('id')).strip())
        elif item:
            values.append(str(item).strip())
    return values or None


def _extract_detail_set_aside(detail_record):
    if not isinstance(detail_record, dict):
        return None
    solicitation = detail_record.get('solicitation')
    if isinstance(solicitation, dict):
        for key in ('typeOfSetAsideDescription', 'setAside', 'typeOfSetAside', 'setAsideCode'):
            value = solicitation.get(key)
            if value:
                return value
    for key in ('typeOfSetAsideDescription', 'setAside', 'typeOfSetAside', 'setAsideCode'):
        value = detail_record.get(key)
        if value:
            return value
    return None

from app.opportunity.opportunity_model import build_opportunity_model, build_snapshot_from_model
from app.common.type_models.pipeline import ProcessingContextResult
from app.common.type_models.rules import RuleEvaluationResult


def build_processing_context(
    record: Dict,
    clean_html_text,
    extract_contact,
    extract_contact_details=None,
    extract_contact_address=None,
    first_nonempty=None,
    normalize_date=None,
    evaluate_record=None,
):
    opp_id = record.get('_id')
    notice_id = record.get('solicitationNumber') or opp_id

    detail_record = record.get('_detail_record') if isinstance(record.get('_detail_record'), dict) else None
    if detail_record:
        detail_naics = _extract_detail_naics(detail_record)
        if detail_naics and not record.get('naicsCode') and not record.get('naics'):
            record['naics'] = detail_naics
        detail_set_aside = _extract_detail_set_aside(detail_record)
        if detail_set_aside and not any(record.get(k) for k in ('typeOfSetAsideDescription', 'setAside', 'typeOfSetAside', 'setAsideCode')):
            record['typeOfSetAsideDescription'] = detail_set_aside
        if detail_record.get('description') and not record.get('description') and not record.get('descriptions'):
            record['description'] = detail_record.get('description')
        if detail_record.get('pointOfContact') and not record.get('pointOfContact') and not record.get('pointOfContacts'):
            record['pointOfContact'] = detail_record.get('pointOfContact')
        if detail_record.get('pointOfContacts') and not record.get('pointOfContacts') and not record.get('pointOfContact'):
            record['pointOfContacts'] = detail_record.get('pointOfContacts')
        if detail_record.get('placeOfPerformance') and not record.get('placeOfPerformance'):
            record['placeOfPerformance'] = detail_record.get('placeOfPerformance')
        if detail_record.get('placeOfPerformanceText') and not record.get('placeOfPerformanceText'):
            record['placeOfPerformanceText'] = detail_record.get('placeOfPerformanceText')
    
    orgs = record.get('organizationHierarchy') or []
    agency = next((o.get('name') for o in orgs if o.get('level') == 1), record.get('department'))
    sub_agency = next((o.get('name') for o in orgs if o.get('level') == 2), None)
    office = next((o.get('name') for o in orgs if o.get('level') in (3, 4, 5, 6)), record.get('office'))
    
    record['_extracted_agency'] = agency
    record['_extracted_sub_agency'] = sub_agency
    record['_extracted_office'] = office
    
    rule_eval = evaluate_record(record)
    if not isinstance(rule_eval, RuleEvaluationResult):
        rule_eval = RuleEvaluationResult.from_dict(rule_eval)
    raw_desc = record.get('descriptions', [{}])[0].get('content', '') if record.get('descriptions') else ''
    if not raw_desc and detail_record:
        raw_desc = detail_record.get('description', '') or ''
    desc = clean_html_text(raw_desc)
    poc_name, poc_email = extract_contact(record)
    contact_details = extract_contact_details(record) if callable(extract_contact_details) else []
    contact_address = extract_contact_address(record) if callable(extract_contact_address) else ''
    
    deadline = normalize_date(first_nonempty(record.get('responseDate'), record.get('responseDeadLine'), record.get('responseDeadline')))
    inactive_date = normalize_date(first_nonempty(record.get('archiveDate')))
    detail_record = record.get('_detail_record') if isinstance(record.get('_detail_record'), dict) else detail_record
    if not inactive_date and detail_record:
        solicitation = detail_record.get('solicitation') if isinstance(detail_record.get('solicitation'), dict) else {}
        deadlines = solicitation.get('deadlines') if isinstance(solicitation.get('deadlines'), dict) else {}
        archive = detail_record.get('archive') if isinstance(detail_record.get('archive'), dict) else {}
        inactive_date = normalize_date(first_nonempty(record.get('archiveDate'), archive.get('date'), deadlines.get('archiveDate')))
    posted_date = normalize_date(first_nonempty(record.get('publishDate'), record.get('postedDate')))
    updated_date = normalize_date(first_nonempty(record.get('modifiedDate'), record.get('lastModifiedDate')))
    contract_type = first_nonempty(record.get('type'), record.get('noticeType'))
    place_of_performance = first_nonempty(record.get('placeOfPerformanceText'), record.get('placeOfPerformance'))
    opportunity = build_opportunity_model(
        record,
        rule_eval,
        raw_desc,
        desc,
        poc_name,
        poc_email,
        deadline,
        inactive_date,
        posted_date,
        updated_date,
        contract_type,
        place_of_performance,
        contact_address,
        contact_details,
    )
    return ProcessingContextResult(
        title=record.get('title'),
        opp_id=opp_id,
        notice_id=notice_id,
        agency=agency,
        sub_agency=sub_agency,
        office=office,
        rule_eval=rule_eval,
        raw_desc=raw_desc,
        desc=desc,
        poc_name=poc_name,
        poc_email=poc_email,
        contact_details=contact_details,
        contact_address=contact_address,
        deadline=deadline,
        inactive_date=inactive_date,
        posted_date=posted_date,
        updated_date=updated_date,
        contract_type=contract_type,
        place_of_performance=place_of_performance,
        opportunity=opportunity,
        snapshot=build_snapshot_from_model(opportunity),
        requirements=None,
    )
