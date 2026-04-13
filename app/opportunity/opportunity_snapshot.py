from typing import Dict

from app.common.type_models.serialization import to_serializable
from app.opportunity.opportunity_model import build_opportunity_model, build_snapshot_from_model


def build_opportunity_snapshot(record: Dict, rule_eval: Dict, desc: str, poc_name: str, poc_email: str, deadline: str, posted_date: str, updated_date: str, contract_type: str, place_of_performance, opp_id: str) -> Dict:
    raw_desc = record.get('descriptions', [{}])[0].get('content', '') if record.get('descriptions') else ''
    opportunity = build_opportunity_model(
        record,
        rule_eval,
        raw_desc,
        desc,
        poc_name,
        poc_email,
        deadline,
        '',
        posted_date,
        updated_date,
        contract_type,
        place_of_performance,
    )
    return to_serializable(build_snapshot_from_model(opportunity))
