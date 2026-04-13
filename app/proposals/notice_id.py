from typing import Any, Dict


def canonical_notice_id(opportunity: Dict[str, Any], fallback: str = "unknown_notice") -> str:
    return str(
        opportunity.get("notice_id")
        or opportunity.get("solicitation_number")
        or opportunity.get("source_record_id")
        or opportunity.get("opp_id")
        or opportunity.get("opportunity_id")
        or fallback
    )


def canonical_notice_id_for_path(opportunity: Dict[str, Any], folder_name: str, fallback: str = "unknown_notice") -> str:
    return canonical_notice_id(opportunity, fallback=folder_name.split("_")[0] if folder_name else fallback)
