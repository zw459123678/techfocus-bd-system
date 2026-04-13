import json
from pathlib import Path

from app.proposals.external_template_renderer import render_payload_using_template


def render_using_template(
    json_path: str,
    output_path: str,
    template_path: str,
) -> str:
    payload = json.loads(Path(json_path).read_text(encoding="utf-8"))
    return render_payload_using_template(payload, output_path, template_path)
