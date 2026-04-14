import json
from copy import deepcopy
from typing import Any, Dict, List


TEMPLATE_FIELDS_SCHEMA: Dict[str, Any] = {
    "executive_summary": {
        "paragraphs": ["", "", ""],
        "core_advantages_label": "",
        "bullets": ["", "", "", "", "", ""],
    },
    "technical_capability_matrix": {
        "intro": "",
        "rows": [["", "", ""]],
        "section_pairs": [
            {"heading": "", "body": ""},
            {"heading": "", "body": ""},
            {"heading": "", "body": ""},
            {"heading": "", "body": ""},
        ],
    },
    "key_personnel": {
        "intro": "",
        "rows": [["", "", ""]],
        "section_pairs": [
            {"heading": "", "body": ""},
            {"heading": "", "body": ""},
        ],
    },
    "past_performance": {
        "intro": "",
        "rows": [["", "", "", ""]],
        "highlight_pairs": [
            {"title": "", "detail": ""},
            {"title": "", "detail": ""},
            {"title": "", "detail": ""},
        ],
    },
    "teaming_strategy": {
        "intro": "",
        "rows": [["", "", ""]],
        "block_items": [
            {"type": "subheading", "text": ""},
            {"type": "paragraph", "text": ""},
            {"type": "bullet", "text": ""},
        ],
    },
    "key_differentiators": {
        "intro": "",
        "items": [
            {"title": "", "detail": ""},
            {"title": "", "detail": ""},
            {"title": "", "detail": ""},
            {"title": "", "detail": ""},
            {"title": "", "detail": ""},
        ],
    },
    "market_capacity_confirmation": {
        "opening": "",
        "criteria": [
            {"label": "", "text": ""},
            {"label": "", "text": ""},
            {"label": "", "text": ""},
            {"label": "", "text": ""},
        ],
        "readiness_label": "",
        "readiness_bullets": ["", "", "", ""],
    },
    "points_of_contact_and_closing": {
        "paragraphs": ["", ""],
    },
}

REQUIRED_TEMPLATE_SECTION_KEYS = tuple(TEMPLATE_FIELDS_SCHEMA.keys())


class TemplatePayloadContractError(ValueError):
    pass


def template_fields_prompt_fragment() -> str:
    return json.dumps(TEMPLATE_FIELDS_SCHEMA, ensure_ascii=False, separators=(",", ":"))


def template_section_prompt_fragment(section_key: str) -> str:
    return json.dumps(TEMPLATE_FIELDS_SCHEMA[section_key], ensure_ascii=False, separators=(",", ":"))


def _string(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalize_rows(value: Any, width: int) -> List[List[str]]:
    rows = value if isinstance(value, list) else []
    normalized: List[List[str]] = []
    for row in rows:
        if not isinstance(row, list):
            continue
        cells = [_string(cell) for cell in row[:width]]
        if len(cells) < width:
            cells.extend([""] * (width - len(cells)))
        normalized.append(cells)
    return normalized


def _normalize_pairs(value: Any, count: int, keys: List[str]) -> List[Dict[str, str]]:
    items = value if isinstance(value, list) else []
    normalized: List[Dict[str, str]] = []
    for idx in range(count):
        item = items[idx] if idx < len(items) and isinstance(items[idx], dict) else {}
        normalized.append({key: _string(item.get(key)) for key in keys})
    return normalized


def _normalize_pairs_variable(value: Any, minimum_count: int, keys: List[str]) -> List[Dict[str, str]]:
    items = value if isinstance(value, list) else []
    target_count = max(minimum_count, len(items))
    return _normalize_pairs(items, target_count, keys)


def _normalize_strings(value: Any, count: int) -> List[str]:
    items = value if isinstance(value, list) else []
    normalized = [_string(items[idx]) if idx < len(items) else "" for idx in range(count)]
    return normalized


def _normalize_strings_variable(value: Any, minimum_count: int) -> List[str]:
    items = value if isinstance(value, list) else []
    target_count = max(minimum_count, len(items))
    return _normalize_strings(items, target_count)


def normalize_template_fields(payload: Dict[str, Any]) -> Dict[str, Any]:
    data = payload if isinstance(payload, dict) else {}
    normalized = deepcopy(TEMPLATE_FIELDS_SCHEMA)

    section = data.get("executive_summary", {}) or {}
    normalized["executive_summary"]["paragraphs"] = _normalize_strings(section.get("paragraphs"), 3)
    normalized["executive_summary"]["core_advantages_label"] = _string(section.get("core_advantages_label"))
    normalized["executive_summary"]["bullets"] = _normalize_strings(section.get("bullets"), 6)

    section = data.get("technical_capability_matrix", {}) or {}
    normalized["technical_capability_matrix"]["intro"] = _string(section.get("intro"))
    rows = _normalize_rows(section.get("rows"), 3)
    if rows:
        normalized["technical_capability_matrix"]["rows"] = rows
    normalized["technical_capability_matrix"]["section_pairs"] = _normalize_pairs_variable(
        section.get("section_pairs"), 1, ["heading", "body"]
    )

    section = data.get("key_personnel", {}) or {}
    normalized["key_personnel"]["intro"] = _string(section.get("intro"))
    rows = _normalize_rows(section.get("rows"), 3)
    if rows:
        normalized["key_personnel"]["rows"] = rows
    normalized["key_personnel"]["section_pairs"] = _normalize_pairs_variable(
        section.get("section_pairs"), 1, ["heading", "body"]
    )

    section = data.get("past_performance", {}) or {}
    normalized["past_performance"]["intro"] = _string(section.get("intro"))
    rows = _normalize_rows(section.get("rows"), 4)
    if rows:
        normalized["past_performance"]["rows"] = rows
    normalized["past_performance"]["highlight_pairs"] = _normalize_pairs_variable(
        section.get("highlight_pairs"), 1, ["title", "detail"]
    )

    section = data.get("teaming_strategy", {}) or {}
    normalized["teaming_strategy"]["intro"] = _string(section.get("intro"))
    rows = _normalize_rows(section.get("rows"), 3)
    if rows:
        normalized["teaming_strategy"]["rows"] = rows
    block_items = section.get("block_items")
    items = block_items if isinstance(block_items, list) else []
    normalized["teaming_strategy"]["block_items"] = [
        {
            "type": _string(item.get("type")) or "paragraph",
            "text": _string(item.get("text")),
        }
        for item in items
        if isinstance(item, dict) and (_string(item.get("text")) or _string(item.get("type")))
    ] or [{"type": "paragraph", "text": ""}]

    section = data.get("key_differentiators", {}) or {}
    normalized["key_differentiators"]["intro"] = _string(section.get("intro"))
    normalized["key_differentiators"]["items"] = _normalize_pairs_variable(
        section.get("items"), 1, ["title", "detail"]
    )

    section = data.get("market_capacity_confirmation", {}) or {}
    normalized["market_capacity_confirmation"]["opening"] = _string(section.get("opening"))
    normalized["market_capacity_confirmation"]["criteria"] = _normalize_pairs_variable(
        section.get("criteria"), 1, ["label", "text"]
    )
    normalized["market_capacity_confirmation"]["readiness_label"] = _string(section.get("readiness_label"))
    normalized["market_capacity_confirmation"]["readiness_bullets"] = _normalize_strings_variable(
        section.get("readiness_bullets"), 1
    )

    section = data.get("points_of_contact_and_closing", {}) or {}
    normalized["points_of_contact_and_closing"]["paragraphs"] = _normalize_strings(section.get("paragraphs"), 2)

    return normalized


def normalize_template_section(section_key: str, payload: Any) -> Dict[str, Any]:
    if section_key not in TEMPLATE_FIELDS_SCHEMA:
        raise KeyError(f"Unknown template section: {section_key}")
    return normalize_template_fields({section_key: payload})[section_key]


def assert_template_payload_contract(payload: Dict[str, Any]) -> None:
    if not isinstance(payload, dict):
        raise TemplatePayloadContractError("Template payload must be a JSON object.")

    meta = payload.get("meta")
    if not isinstance(meta, dict):
        raise TemplatePayloadContractError("Template payload must include a 'meta' object.")

    sections = payload.get("sections")
    if not isinstance(sections, list):
        raise TemplatePayloadContractError("Template payload must include a 'sections' array.")

    section_map = {
        str(section.get("key")): section
        for section in sections
        if isinstance(section, dict) and section.get("key")
    }
    missing_keys = [key for key in REQUIRED_TEMPLATE_SECTION_KEYS if key not in section_map]
    if missing_keys:
        raise TemplatePayloadContractError(
            "Template payload is missing required sections: " + ", ".join(missing_keys)
        )

    for section_key, schema in TEMPLATE_FIELDS_SCHEMA.items():
        section = section_map[section_key]
        if not isinstance(section.get("blocks", []), list):
            raise TemplatePayloadContractError(f"Section '{section_key}' must contain a block list.")
        if "rows" in schema and "table" not in section:
            raise TemplatePayloadContractError(f"Section '{section_key}' must include a table payload.")
        if "table" in section:
            table = section.get("table") or {}
            if not isinstance(table.get("rows", []), list):
                raise TemplatePayloadContractError(f"Section '{section_key}' table rows must be a list.")
