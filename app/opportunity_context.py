from typing import Dict

from app.opportunity_model import build_opportunity_model, build_snapshot_from_model
from app.types import ProcessingContextResult


def build_processing_context(record: Dict, clean_html_text, extract_contact, first_nonempty, normalize_date, evaluate_record):
    opp_id = record.get('_id')
    notice_id = record.get('solicitationNumber') or opp_id
    
    orgs = record.get('organizationHierarchy') or []
    agency = next((o.get('name') for o in orgs if o.get('level') == 1), record.get('department'))
    sub_agency = next((o.get('name') for o in orgs if o.get('level') == 2), None)
    office = next((o.get('name') for o in orgs if o.get('level') in (3, 4, 5, 6)), record.get('office'))
    
    record['_extracted_agency'] = agency
    record['_extracted_sub_agency'] = sub_agency
    record['_extracted_office'] = office
    
    rule_eval = evaluate_record(record)
    raw_desc = record.get('descriptions', [{}])[0].get('content', '') if record.get('descriptions') else ''
    desc = clean_html_text(raw_desc)
    poc_name, poc_email = extract_contact(record)
    
    deadline = normalize_date(first_nonempty(record.get('responseDate'), record.get('responseDeadLine'), record.get('responseDeadline'), record.get('archiveDate')))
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
        posted_date,
        updated_date,
        contract_type,
        place_of_performance,
    )
    return ProcessingContextResult({
        'title': record.get('title'),
        'opp_id': opp_id,
        'notice_id': notice_id,
        'agency': agency,
        'office': office,
        'rule_eval': rule_eval,
        'raw_desc': raw_desc,
        'desc': desc,
        'poc_name': poc_name,
        'poc_email': poc_email,
        'deadline': deadline,
        'posted_date': posted_date,
        'updated_date': updated_date,
        'contract_type': contract_type,
        'place_of_performance': place_of_performance,
        'opportunity': opportunity,
        'snapshot': build_snapshot_from_model(opportunity),
    }).as_dict()
