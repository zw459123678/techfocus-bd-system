from typing import Dict


DEFAULT_HEADER = "Compliance Response Bullets"


def generate_compliance_bullets(assets: Dict) -> str:
    requirements = assets.get('requirements', {}) or {}
    lines = [f"# {DEFAULT_HEADER}"]
    requirement_lines = requirements.get('requirement_lines', [])[:12]
    if not requirement_lines:
        lines.append('- Manual review required: no structured requirement lines were parsed.')
        return '\n'.join(lines)

    for line in requirement_lines:
        lines.append(f"- Requirement: {line}")
        lines.append("  - Response: TechFocus can align a targeted response package to this requirement using its AI, cybersecurity, data, cloud, and systems integration capabilities as applicable.")
        lines.append("  - Evidence Path: requirement mapping / capability summary / technical response")
    return '\n'.join(lines)
