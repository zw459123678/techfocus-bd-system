import re
from copy import deepcopy
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from docx import Document
from docx.text.paragraph import Paragraph

from app.proposals.template_schema import assert_template_payload_contract


TOKEN_RE = re.compile(r"{{[^{}]+}}")
TABLE_ROW_TOKEN_RE = re.compile(r"{{sections\.([^.]+)\.table\.rows\.(\d+)\.(\d+)}}")


def _stringify(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def flatten_template_tokens(data: Dict) -> Dict[str, str]:
    token_map: Dict[str, str] = {}

    def walk(value, parts: List[str]):
        if isinstance(value, dict):
            for key, child in value.items():
                walk(child, parts + [key])
            return
        if isinstance(value, list):
            if parts and parts[-1] == "sections":
                for idx, item in enumerate(value):
                    label = str(idx)
                    if isinstance(item, dict) and item.get("key"):
                        label = str(item["key"])
                    walk(item, parts + [label])
                return
            for idx, item in enumerate(value):
                walk(item, parts + [str(idx)])
            return
        token_map["{{" + ".".join(parts) + "}}"] = _stringify(value)

    walk(data, [])
    return token_map


def _replace_tokens_in_text(text: str, token_map: Dict[str, str]) -> str:
    result = text
    for token, value in token_map.items():
        if token in result:
            result = result.replace(token, value)
    return TOKEN_RE.sub("", result)


def _replace_tokens_in_paragraph(paragraph: Paragraph, token_map: Dict[str, str]) -> None:
    if not paragraph.text:
        return
    for run in paragraph.runs:
        run.text = _replace_tokens_in_text(run.text, token_map)


def _iter_all_paragraphs(document: Document) -> Iterable[Paragraph]:
    for paragraph in document.paragraphs:
        yield paragraph
    for section in document.sections:
        for paragraph in section.header.paragraphs:
            yield paragraph
        for paragraph in section.footer.paragraphs:
            yield paragraph
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    yield paragraph


def _section_lookup(data: Dict) -> Dict[str, Dict]:
    return {
        str(section.get("key") or idx): section
        for idx, section in enumerate(data.get("sections", []))
        if isinstance(section, dict)
    }


def _row_token_matches_for_row(row) -> List[Tuple[str, int, int]]:
    matches: List[Tuple[str, int, int]] = []
    for cell in row.cells:
        for paragraph in cell.paragraphs:
            for token in TOKEN_RE.findall(paragraph.text):
                match = TABLE_ROW_TOKEN_RE.fullmatch(token)
                if match:
                    matches.append((match.group(1), int(match.group(2)), int(match.group(3))))
    return matches


def _set_cell_text(cell, text: str) -> None:
    if cell.paragraphs:
        first = cell.paragraphs[0]
        if first.runs:
            first.runs[0].text = text
            for run in first.runs[1:]:
                run.text = ""
        else:
            first.text = text
        for extra in cell.paragraphs[1:]:
            for run in extra.runs:
                run.text = ""
            extra.text = ""
        return
    cell.text = text


def _fill_dynamic_table_rows(document: Document, data: Dict) -> None:
    sections = _section_lookup(data)
    for table in document.tables:
        template_row_indexes: Dict[int, int] = {}
        section_key = None
        for physical_row_index, row in enumerate(table.rows):
            matches = _row_token_matches_for_row(row)
            if not matches:
                continue
            if section_key is None:
                section_key = matches[0][0]
            template_row_index = matches[0][1]
            template_row_indexes[template_row_index] = physical_row_index

        if not section_key or section_key not in sections:
            continue

        actual_rows = ((sections[section_key].get("table") or {}).get("rows") or [])
        if not actual_rows:
            for physical_row_index in sorted(template_row_indexes.values(), reverse=True):
                table._tbl.remove(table.rows[physical_row_index]._tr)
            continue

        ordered_template_indexes = sorted(template_row_indexes.keys())
        last_template_index = ordered_template_indexes[-1]
        base_row = table.rows[template_row_indexes[last_template_index]]

        while len(ordered_template_indexes) < len(actual_rows):
            new_tr = deepcopy(base_row._tr)
            table._tbl.append(new_tr)
            new_template_index = ordered_template_indexes[-1] + 1
            template_row_indexes[new_template_index] = len(table.rows) - 1
            ordered_template_indexes.append(new_template_index)

        ordered_physical_indexes = [template_row_indexes[idx] for idx in ordered_template_indexes]
        for data_idx, values in enumerate(actual_rows):
            row = table.rows[ordered_physical_indexes[data_idx]]
            for cell_idx, cell in enumerate(row.cells):
                _set_cell_text(cell, _stringify(values[cell_idx] if cell_idx < len(values) else ""))

        for physical_row_index in sorted(ordered_physical_indexes[len(actual_rows):], reverse=True):
            row = table.rows[physical_row_index]
            table._tbl.remove(row._tr)


def render_payload_using_template(payload: Dict, output_path: str, template_path: str) -> str:
    assert_template_payload_contract(payload)
    token_map = flatten_template_tokens(payload)
    document = Document(template_path)
    _fill_dynamic_table_rows(document, payload)
    for paragraph in _iter_all_paragraphs(document):
        _replace_tokens_in_paragraph(paragraph, token_map)
    document.save(output_path)
    return output_path
