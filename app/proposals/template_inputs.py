import json
from dataclasses import asdict, dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class TemplateDocInputs:
    executive_summary: str = ""
    technical_approach: str = ""
    technical_response: str = ""
    management_approach: str = ""
    staffing_plan: str = ""
    past_performance: str = ""
    pricing_assumptions: str = ""
    submission_email: str = ""
    capability_summary: str = ""
    relevant_experience: str = ""
    compliance_bullets: str = ""
    capture_response_package: str = ""
    sources_sought_draft: str = ""
    capability_statement_email: str = ""
    teaming_outreach: str = ""
    interest_notice: str = ""
    internal_capture_summary: str = ""
    capability_statement: str = ""

    def as_dict(self) -> Dict[str, str]:
        return asdict(self)


TEMPLATE_DOC_INPUT_FIELDS = frozenset(TemplateDocInputs.__dataclass_fields__.keys())


FIELD_PRIORITIES: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "full_proposal": {
        "capability_summary": ("capability_summary", "executive_summary", "technical_approach"),
        "technical_response": ("technical_response", "technical_approach"),
        "capture_response_package": ("capture_response_package", "technical_approach", "management_approach"),
        "relevant_experience": ("relevant_experience", "past_performance"),
        "teaming_outreach": ("teaming_outreach", "management_approach"),
        "capability_statement_email": ("capability_statement_email", "submission_email"),
        "sources_sought_draft": ("sources_sought_draft", "executive_summary", "technical_approach"),
    },
    "fast_bid": {
        "capture_response_package": ("capture_response_package", "technical_response", "capability_summary"),
        "sources_sought_draft": ("sources_sought_draft", "technical_response"),
        "teaming_outreach": ("teaming_outreach", "submission_email", "capability_summary"),
        "capability_statement_email": ("capability_statement_email", "submission_email"),
    },
    "capability_statement": {
        "capture_response_package": ("capture_response_package", "capability_statement", "capability_summary"),
        "technical_response": ("technical_response", "capability_statement", "capability_summary"),
        "teaming_outreach": ("teaming_outreach", "submission_email"),
        "capability_statement_email": ("capability_statement_email", "submission_email"),
    },
    "opportunity_light": {
        "submission_email": ("submission_email", "capability_statement_email", "interest_notice"),
        "capture_response_package": ("capture_response_package", "capability_summary", "interest_notice"),
        "technical_response": ("technical_response", "capability_summary", "interest_notice"),
        "relevant_experience": ("relevant_experience", "capability_summary"),
        "sources_sought_draft": ("sources_sought_draft", "interest_notice"),
    },
    "intel_only": {
        "submission_email": ("submission_email", "interest_notice", "internal_capture_summary"),
        "capture_response_package": ("capture_response_package", "internal_capture_summary"),
        "capability_summary": ("capability_summary", "internal_capture_summary"),
        "technical_response": ("technical_response", "internal_capture_summary"),
        "relevant_experience": ("relevant_experience", "interest_notice"),
        "teaming_outreach": ("teaming_outreach", "interest_notice"),
        "sources_sought_draft": ("sources_sought_draft", "interest_notice"),
    },
}


def _coerce_structured_payload(value):
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                return json.loads(stripped)
            except json.JSONDecodeError:
                return value
    return value


def _normalize_text(value) -> str:
    value = _coerce_structured_payload(value)
    if value is None:
        return ""
    if isinstance(value, dict):
        for key in ("body", "content", "text", "title", "subject"):
            nested = _normalize_text(value.get(key))
            if nested:
                return nested
        return ""
    if isinstance(value, (list, tuple)):
        parts = [_normalize_text(item) for item in value]
        return "\n\n".join(part for part in parts if part)
    return str(value).strip()


def build_template_doc_inputs(package_type: str, docs: Dict[str, object]) -> TemplateDocInputs:
    normalized = {
        field_name: _normalize_text(value)
        for field_name, value in (docs or {}).items()
        if field_name in TemplateDocInputs.__dataclass_fields__
    }
    priorities = FIELD_PRIORITIES.get(package_type, {})
    for target_field, candidates in priorities.items():
        if normalized.get(target_field):
            continue
        for candidate in candidates:
            candidate_value = normalized.get(candidate, "")
            if candidate_value:
                normalized[target_field] = candidate_value
                break
    return TemplateDocInputs(**normalized)
