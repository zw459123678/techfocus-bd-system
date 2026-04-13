from dataclasses import asdict, fields, is_dataclass
from typing import Any, Dict


def to_serializable(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        model_fields = fields(value)
        if len(model_fields) == 1 and model_fields[0].metadata.get('serialize_unwrap'):
            return to_serializable(getattr(value, model_fields[0].name))
        return asdict(value)
    if isinstance(value, dict):
        return {key: to_serializable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_serializable(item) for item in value]
    if isinstance(value, tuple):
        return tuple(to_serializable(item) for item in value)
    return value


def normalized_payload(payload: Any) -> Dict[str, Any]:
    serialized = to_serializable(payload)
    return serialized if isinstance(serialized, dict) else {}
