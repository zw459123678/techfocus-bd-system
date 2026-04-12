import os
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List


XML_NAMESPACES = {
    'a': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'pr': 'http://schemas.openxmlformats.org/package/2006/relationships',
}


def _load_shared_strings(workbook: zipfile.ZipFile) -> List[str]:
    shared_strings = []
    if 'xl/sharedStrings.xml' not in workbook.namelist():
        return shared_strings
    root = ET.fromstring(workbook.read('xl/sharedStrings.xml'))
    for entry in root.findall('a:si', XML_NAMESPACES):
        shared_strings.append(''.join(node.text or '' for node in entry.iterfind('.//a:t', XML_NAMESPACES)))
    return shared_strings


def _load_relationship_map(workbook: zipfile.ZipFile) -> Dict[str, str]:
    rel_root = ET.fromstring(workbook.read('xl/_rels/workbook.xml.rels'))
    return {
        relationship.attrib['Id']: relationship.attrib['Target']
        for relationship in rel_root.findall('pr:Relationship', XML_NAMESPACES)
    }


def parse_xlsx_summary(path: str) -> Dict:
    summary = {'source_file': os.path.basename(path), 'sheets': {}}
    with zipfile.ZipFile(path) as workbook:
        shared_strings = _load_shared_strings(workbook)
        rel_map = _load_relationship_map(workbook)
        workbook_root = ET.fromstring(workbook.read('xl/workbook.xml'))

        for sheet in workbook_root.find('a:sheets', XML_NAMESPACES):
            name = sheet.attrib['name']
            rel_id = sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
            target = f"xl/{rel_map[rel_id]}"
            sheet_root = ET.fromstring(workbook.read(target))
            rows = []
            for row in sheet_root.findall('.//a:sheetData/a:row', XML_NAMESPACES):
                values = []
                for cell in row.findall('a:c', XML_NAMESPACES):
                    cell_type = cell.attrib.get('t')
                    value_node = cell.find('a:v', XML_NAMESPACES)
                    if value_node is None:
                        values.append('')
                        continue
                    value = value_node.text or ''
                    if cell_type == 's' and value.isdigit():
                        value = shared_strings[int(value)]
                    values.append(value)
                if any(values):
                    rows.append(values)
            summary['sheets'][name] = rows[:20]
    return summary


def parse_xlsx_text_cells(path: str) -> Dict[str, List[List[str]]]:
    with zipfile.ZipFile(path) as workbook:
        shared_strings = _load_shared_strings(workbook)
        rel_map = _load_relationship_map(workbook)
        workbook_root = ET.fromstring(workbook.read('xl/workbook.xml'))
        sheet_rows: Dict[str, List[List[str]]] = {}

        for sheet in workbook_root.find('a:sheets', XML_NAMESPACES):
            name = sheet.attrib['name']
            rel_id = sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']
            target = rel_map[rel_id]
            if not target.startswith('xl/'):
                target = f"xl/{target}"
            sheet_root = ET.fromstring(workbook.read(target))
            rows = []
            for row in sheet_root.findall('.//a:sheetData/a:row', XML_NAMESPACES):
                values = []
                for cell in row.findall('a:c', XML_NAMESPACES):
                    cell_type = cell.attrib.get('t')
                    value_node = cell.find('a:v', XML_NAMESPACES)
                    if value_node is None:
                        values.append('')
                        continue
                    value = value_node.text or ''
                    if cell_type == 's':
                        value = shared_strings[int(value)]
                    values.append(value)
                rows.append(values)
            sheet_rows[name] = rows
    return sheet_rows


def build_financial_summary(raw_resume_dir: str) -> Dict:
    workbook_path = os.path.join(raw_resume_dir, 'Paragon Financials_Expanded Summaries.xlsx')
    if not os.path.exists(workbook_path):
        return {}

    sheets = parse_xlsx_text_cells(workbook_path)
    summary = {'source_file': os.path.basename(workbook_path), 'sheets': {}}
    for sheet_name, rows in sheets.items():
        summary['sheets'][sheet_name] = rows[:12]

    contract_rows = sheets.get('Contract Financials', [])
    summary['contract_highlights'] = contract_rows[1:8] if len(contract_rows) > 1 else []
    if len(sheets.get('P&L Summary', [])) > 6:
        summary['revenue_summary'] = sheets['P&L Summary'][5:8]
    return summary
