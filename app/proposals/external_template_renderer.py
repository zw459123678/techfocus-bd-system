import re
from copy import deepcopy
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from docx import Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.text.paragraph import Paragraph

from app.proposals.template_schema import assert_template_payload_contract


TOKEN_RE = re.compile(r"{{[^{}]+}}")
TABLE_ROW_TOKEN_RE = re.compile(r"{{sections\.([^.]+)\.table\.rows\.(\d+)\.(\d+)}}")
BLOCK_TOKEN_RE = re.compile(r"{{sections\.([^.]+)\.blocks\.(\d+)\.text}}")
FRAMED_BLOCK_TOKEN_RE = re.compile(r"{{sections\.([^.]+)\.blocks\.(\d+)\.text\.(\d+)}}")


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


def _xml_text_nodes(element):
    for node in element.iter():
        if isinstance(getattr(node, "tag", None), str) and node.tag.endswith("}t"):
            yield node


def _retokenize_block_paragraph(paragraph_element, section_key: str, block_index: int) -> None:
    replacement = f"{{{{sections.{section_key}.blocks.{block_index}.text}}}}"
    for node in _xml_text_nodes(paragraph_element):
        node.text = BLOCK_TOKEN_RE.sub(replacement, node.text or "")


def _style_name_for_block_type(block_type: str) -> str:
    return {
        "subheading": "Heading 2",
        "paragraph": "Normal",
        "bullet": "List Bullet",
        "highlight": "Normal",
        "framed_item": "Normal",
    }.get(block_type or "", "Normal")


def _expand_dynamic_block_paragraphs(document: Document, data: Dict) -> None:
    sections = _section_lookup(data)
    paragraph_groups: Dict[str, List[Paragraph]] = {}
    for paragraph in document.paragraphs:
        matches = BLOCK_TOKEN_RE.findall(paragraph.text or "")
        if not matches:
            continue
        section_key = matches[0][0]
        paragraph_groups.setdefault(section_key, []).append(paragraph)

    for section_key, paragraphs in paragraph_groups.items():
        blocks = (sections.get(section_key) or {}).get("blocks") or []
        if not paragraphs:
            continue

        template_by_style = {}
        for paragraph in paragraphs:
            template_by_style.setdefault(paragraph.style.name, deepcopy(paragraph._p))
        fallback_template = deepcopy(paragraphs[0]._p)

        parent = paragraphs[0]._p.getparent()
        next_sibling = paragraphs[-1]._p.getnext()
        for paragraph in paragraphs:
            parent.remove(paragraph._p)

        for block_index, block in enumerate(blocks):
            block_type = str((block or {}).get("type") or "")
            if block_type in {"framed_item", "table"}:
                continue
            style_name = _style_name_for_block_type(block_type)
            source_template = template_by_style.get(style_name)
            template = deepcopy(source_template if source_template is not None else fallback_template)
            _retokenize_block_paragraph(template, section_key, block_index)
            if next_sibling is not None:
                parent.insert(parent.index(next_sibling), template)
            else:
                parent.append(template)


def _retokenize_framed_table(table, section_key: str, block_index: int) -> None:
    replacements = {
        0: f"{{{{sections.{section_key}.blocks.{block_index}.text.0}}}}",
        1: f"{{{{sections.{section_key}.blocks.{block_index}.text.1}}}}",
    }
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    text = run.text or ""
                    matches = FRAMED_BLOCK_TOKEN_RE.findall(text)
                    for match_section, _match_block, match_field in matches:
                        if match_section != section_key:
                            continue
                        field_idx = int(match_field)
                        text = FRAMED_BLOCK_TOKEN_RE.sub(
                            lambda m: replacements.get(int(m.group(3)), m.group(0)) if m.group(1) == section_key else m.group(0),
                            text,
                        )
                    run.text = text


def _expand_dynamic_framed_item_tables(document: Document, data: Dict) -> None:
    sections = _section_lookup(data)
    groups: Dict[str, List[int]] = {}
    for table_index, table in enumerate(document.tables):
        section_key = None
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    matches = FRAMED_BLOCK_TOKEN_RE.findall(paragraph.text or "")
                    if matches:
                        section_key = matches[0][0]
                        break
                if section_key:
                    break
            if section_key:
                break
        if section_key:
            groups.setdefault(section_key, []).append(table_index)

    for section_key, table_indexes in groups.items():
        blocks = (sections.get(section_key) or {}).get("blocks") or []
        framed_blocks = [block for block in blocks if isinstance(block, dict) and block.get("type") == "framed_item"]
        if not table_indexes:
            continue
        template_tables = [document.tables[idx] for idx in table_indexes]
        parent = template_tables[0]._tbl.getparent()
        next_sibling = template_tables[-1]._tbl.getnext()
        fallback_tbl = deepcopy(template_tables[-1]._tbl)
        for table in template_tables:
            parent.remove(table._tbl)

        if not framed_blocks:
            continue

        for block_offset, _block in enumerate(framed_blocks, start=1):
            source_tbl = deepcopy(template_tables[block_offset - 1]._tbl) if block_offset - 1 < len(template_tables) else deepcopy(fallback_tbl)
            temp_doc = Document()
            temp_doc._body._element.append(source_tbl)
            temp_table = temp_doc.tables[0]
            _retokenize_framed_table(temp_table, section_key, block_offset)
            if next_sibling is not None:
                parent.insert(parent.index(next_sibling), temp_table._tbl)
            else:
                parent.append(temp_table._tbl)


def _paragraph_text(element) -> str:
    return "".join(node.text or "" for node in _xml_text_nodes(element)).strip()


def _remove_empty_paragraphs_before_tables(document: Document) -> None:
    body = document.element.body
    children = list(body.iterchildren())
    for child in children:
        if not isinstance(child, CT_Tbl):
            continue
        previous = child.getprevious()
        while isinstance(previous, CT_P) and not _paragraph_text(previous):
            to_remove = previous
            previous = previous.getprevious()
            body.remove(to_remove)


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
    _expand_dynamic_block_paragraphs(document, payload)
    _expand_dynamic_framed_item_tables(document, payload)
    _remove_empty_paragraphs_before_tables(document)
    for paragraph in _iter_all_paragraphs(document):
        _replace_tokens_in_paragraph(paragraph, token_map)
    _remove_empty_paragraphs_before_tables(document)
    document.save(output_path)
    return output_path
