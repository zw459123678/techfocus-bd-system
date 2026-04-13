import re
from typing import Dict, List


MARKDOWN_RE = re.compile(r"(\*\*|__|`|^#)", re.MULTILINE)


class ProposalQualityError(ValueError):
    pass


def validate_template_payload_quality(payload: Dict) -> List[str]:
    issues: List[str] = []
    sections = {
        str(section.get('key')): section
        for section in payload.get('sections', [])
        if isinstance(section, dict) and section.get('key')
    }

    executive_blocks = (sections.get('executive_summary') or {}).get('blocks') or []
    executive_paragraphs = [
        str(block.get('text', '')).strip()
        for block in executive_blocks
        if isinstance(block, dict) and block.get('type') == 'paragraph'
    ]
    if not any(executive_paragraphs):
        issues.append('Executive summary is empty.')

    for section_key in ('technical_capability_matrix', 'key_personnel', 'past_performance', 'teaming_strategy'):
        table = (sections.get(section_key) or {}).get('table') or {}
        rows = table.get('rows') or []
        normalized_rows = [tuple(str(cell).strip() for cell in row) for row in rows if isinstance(row, list)]
        if normalized_rows and len(set(normalized_rows)) != len(normalized_rows):
            issues.append(f"Section '{section_key}' contains duplicate table rows.")
        if any(not any(cell for cell in row) for row in normalized_rows):
            issues.append(f"Section '{section_key}' contains an empty table row.")

    for section_key, section in sections.items():
        blocks = section.get('blocks') or []
        for block in blocks:
            text = block.get('text') if isinstance(block, dict) else ''
            if isinstance(text, str) and MARKDOWN_RE.search(text):
                issues.append(f"Section '{section_key}' contains markdown formatting residues.")
            if isinstance(text, list):
                for item in text:
                    if isinstance(item, str) and MARKDOWN_RE.search(item):
                        issues.append(f"Section '{section_key}' contains markdown formatting residues.")

    return issues


def assert_template_payload_quality(payload: Dict) -> None:
    issues = validate_template_payload_quality(payload)
    if issues:
        raise ProposalQualityError('; '.join(issues))
