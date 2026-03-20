from typing import Dict, Tuple


def build_opportunity_snapshot(record: Dict, rule_eval: Dict, desc: str, poc_name: str, poc_email: str, deadline: str, posted_date: str, updated_date: str, contract_type: str, place_of_performance, opp_id: str) -> Dict:
    return {
        'notice_id': record.get('solicitationNumber') or opp_id,
        'source': 'sam.gov',
        'title': record.get('title'),
        'agency': record.get('department'),
        'subagency': record.get('subTier'),
        'office': record.get('office'),
        'notice_type': rule_eval.get('notice_type', 'other'),
        'naics_code': rule_eval.get('naics_code', ''),
        'set_aside': rule_eval.get('set_aside', ''),
        'posted_date': posted_date,
        'updated_date': updated_date,
        'deadline': deadline,
        'description': desc,
        'contract_type': contract_type,
        'place_of_performance': str(place_of_performance),
        'poc_name': poc_name,
        'poc_email': poc_email,
        'url': f'https://sam.gov/opp/{opp_id}/view',
        'status': 'Rule-Passed' if rule_eval.get('passes') else ('Rule-Watch' if rule_eval.get('rule_disposition') == 'watch' else 'Rule-Rejected'),
    }
