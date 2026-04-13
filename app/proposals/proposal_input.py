from typing import Any, Dict

from app.common.type_models.proposals import ProposalOpportunityResult, ProposalScorePayloadResult
from app.common.type_models.rules import ensure_classification_result
from app.proposals.notice_id import canonical_notice_id
from app.proposals.proposal_cleanup import enrich_opportunity_header_fields


def _first_list_value(value: Any) -> str:
    if isinstance(value, list):
        return str(value[0]) if value else ""
    return str(value or "")


def build_proposal_opportunity(base_fields: Dict[str, Any], requirements: Dict[str, Any] = None, notice_type: str = "") -> ProposalOpportunityResult:
    requirements = requirements or {}
    payload = {
        **base_fields,
        "notice_type": notice_type or base_fields.get("notice_type", ""),
        "clearance_required": requirements.get("clearance_required", ""),
        "response_type": requirements.get("response_type", ""),
        "contract_type": requirements.get("contract_type", ""),
        "contract_vehicle": requirements.get("contract_vehicle", ""),
    }
    return ProposalOpportunityResult(enrich_opportunity_header_fields(payload, requirements))


def build_proposal_opportunity_from_exported_json(opportunity: Dict[str, Any]) -> ProposalOpportunityResult:
    requirements = opportunity.get("parsed_requirements", {}) or {}
    return build_proposal_opportunity(
        {
            "title": opportunity.get("title", ""),
            "notice_id": canonical_notice_id(opportunity),
            "agency": opportunity.get("agency") or "",
            "subagency": opportunity.get("sub_agency") or "",
            "office": opportunity.get("office") or "",
            "naics_code": _first_list_value(opportunity.get("naics")),
            "set_aside": _first_list_value(opportunity.get("set_aside")),
            "deadline": opportunity.get("due_date") or "",
            "url": (opportunity.get("links") or {}).get("sam", ""),
            "description": opportunity.get("normalized_description") or opportunity.get("raw_description") or "",
            "notice_type": opportunity.get("notice_type", ""),
        },
        requirements,
        notice_type=opportunity.get("notice_type", ""),
    )


def build_proposal_score_payload(
    recommendation: str = "",
    score: Dict[str, Any] = None,
    ai_reason: str = "",
    suggested_next_step: str = "",
    classification: Dict[str, Any] = None,
    requirements: Dict[str, Any] = None,
) -> ProposalScorePayloadResult:
    score = score or {}
    classification = ensure_classification_result(classification or {})
    return ProposalScorePayloadResult({
        "recommendation": recommendation,
        "win_probability": score.get("win_probability", ""),
        "reason": ai_reason,
        "risks": score.get("risks", []) or [],
        "missing_capabilities": score.get("missing_capabilities", []) or [],
        "suggested_next_step": suggested_next_step,
        "classification": {
            "go_type": classification.go_type,
            "tier": classification.tier,
            "effort_level": classification.effort_level,
            "workflow_status": classification.workflow_status,
            "classification_basis": classification.classification_basis,
        },
        "requirements": requirements or {},
    })
