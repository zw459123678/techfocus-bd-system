from typing import Dict, Tuple

from app.value_normalizer import normalize_scalar


def build_opportunity_snapshot(record: Dict, rule_eval: Dict, desc: str, poc_name: str, poc_email: str, deadline: str, posted_date: str, updated_date: str, contract_type: str, place_of_performance, opp_id: str) -> Dict:
    return {
        'notice_id': normalize_scalar(record.get('solicitationNumber') or opp_id),
        'source': 'sam.gov',
        'title': normalize_scalar(record.get('title')),
        'agency': normalize_scalar(record.get('department')),
        'subagency': normalize_scalar(record.get('subTier')),
        'office': normalize_scalar(record.get('office')),
        'notice_type': normalize_scalar(rule_eval.get('notice_type', 'other')),
        'naics_code': normalize_scalar(rule_eval.get('naics_code', '')),
        'set_aside': normalize_scalar(rule_eval.get('set_aside', '')),
        'posted_date': normalize_scalar(posted_date),
        'updated_date': normalize_scalar(updated_date),
        'deadline': normalize_scalar(deadline),
        'description': normalize_scalar(desc),
        'contract_type': normalize_scalar(contract_type),
        'place_of_performance': normalize_scalar(str(place_of_performance)),
        'poc_name': normalize_scalar(poc_name),
        'poc_email': normalize_scalar(poc_email),
        'url': f'https://sam.gov/opp/{opp_id}/view',
        'status': 'Rule-Passed' if rule_eval.get('passes') else ('Rule-Watch' if rule_eval.get('rule_disposition') == 'watch' else 'Rule-Rejected'),
    }
