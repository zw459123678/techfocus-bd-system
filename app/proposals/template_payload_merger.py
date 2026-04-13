from typing import Dict


def _section_map(payload: Dict) -> Dict[str, Dict]:
    return {str(section.get('key')): section for section in payload.get('sections', []) if isinstance(section, dict)}


def _set_block_text(section: Dict, block_index: int, text: str) -> None:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        blocks[block_index]['text'] = text


def _block_text(section: Dict, block_index: int, default: str = '') -> str:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        return str(blocks[block_index].get('text', default))
    return default


def _set_framed_text(section: Dict, block_index: int, detail_text: str) -> None:
    blocks = section.get('blocks') or []
    if 0 <= block_index < len(blocks):
        current = blocks[block_index].get('text')
        if isinstance(current, list) and len(current) >= 2:
            current[1] = detail_text


def _truncate(text: str, limit: int = 220) -> str:
    compact = ' '.join(str(text or '').split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + '…'


def merge_template_sections(payload: Dict, structured: Dict[str, Dict]) -> Dict:
    sections = _section_map(payload)

    executive_summary = sections.get('executive_summary', {})
    exec_struct = structured['executive_summary']
    paragraphs = exec_struct['paragraphs']
    _set_block_text(executive_summary, 0, paragraphs[0] if len(paragraphs) > 0 else _block_text(executive_summary, 0, ''))
    _set_block_text(executive_summary, 1, paragraphs[1] if len(paragraphs) > 1 else _block_text(executive_summary, 1, ''))
    _set_block_text(executive_summary, 2, paragraphs[2] if len(paragraphs) > 2 else _block_text(executive_summary, 2, ''))
    _set_block_text(executive_summary, 3, exec_struct.get('core_advantages_label') or _block_text(executive_summary, 3, 'Core Advantages'))
    bullet_values = exec_struct['bullets']
    for idx in range(6):
        _set_block_text(executive_summary, 4 + idx, bullet_values[idx] if len(bullet_values) > idx else _block_text(executive_summary, 4 + idx, ''))

    technical = sections.get('technical_capability_matrix', {})
    if technical:
        tech_struct = structured['technical_capability_matrix']
        technical['intro'] = tech_struct.get('intro') or technical.get('intro', '')
        technical['table']['rows'] = tech_struct['rows']
        section_pairs = tech_struct['section_pairs']
        for idx in range(4):
            pair = section_pairs[idx] if len(section_pairs) > idx and isinstance(section_pairs[idx], dict) else {}
            _set_block_text(technical, idx * 2, pair.get('heading') or _block_text(technical, idx * 2, ''))
            _set_block_text(technical, idx * 2 + 1, pair.get('body') or _block_text(technical, idx * 2 + 1, ''))

    key_personnel = sections.get('key_personnel', {})
    if key_personnel:
        personnel_struct = structured['key_personnel']
        key_personnel['table']['rows'] = personnel_struct['rows']
        key_personnel['intro'] = personnel_struct.get('intro') or key_personnel.get('intro', '')
        _set_block_text(key_personnel, 0, personnel_struct.get('designation_heading') or _block_text(key_personnel, 0, ''))
        designation_paragraphs = personnel_struct['designation_paragraphs']
        for idx in range(3):
            _set_block_text(key_personnel, idx + 1, designation_paragraphs[idx] if len(designation_paragraphs) > idx else _block_text(key_personnel, idx + 1, ''))

    past_performance = sections.get('past_performance', {})
    if past_performance:
        past_struct = structured['past_performance']
        past_performance['intro'] = past_struct.get('intro') or past_performance.get('intro', '')
        past_performance['table']['rows'] = past_struct['rows']
        highlight_pairs = past_struct['highlight_pairs']
        _set_block_text(past_performance, 0, _block_text(past_performance, 0, 'Performance Highlights'))
        for idx in range(3):
            pair = highlight_pairs[idx] if len(highlight_pairs) > idx and isinstance(highlight_pairs[idx], dict) else {}
            _set_block_text(past_performance, idx * 2 + 1, pair.get('title') or _block_text(past_performance, idx * 2 + 1, ''))
            _set_block_text(past_performance, idx * 2 + 2, pair.get('detail') or _block_text(past_performance, idx * 2 + 2, ''))

    teaming_strategy = sections.get('teaming_strategy', {})
    if teaming_strategy:
        teaming_struct = structured['teaming_strategy']
        teaming_strategy['intro'] = teaming_struct.get('intro') or teaming_strategy.get('intro', '')
        teaming_strategy['table']['rows'] = teaming_struct['rows']
        _set_block_text(teaming_strategy, 0, teaming_struct.get('accountability_heading') or _block_text(teaming_strategy, 0, ''))
        accountability_paragraphs = teaming_struct['accountability_paragraphs']
        _set_block_text(teaming_strategy, 1, accountability_paragraphs[0] if len(accountability_paragraphs) > 0 else _block_text(teaming_strategy, 1, ''))
        _set_block_text(teaming_strategy, 2, accountability_paragraphs[1] if len(accountability_paragraphs) > 1 else _block_text(teaming_strategy, 2, ''))
        _set_block_text(teaming_strategy, 3, teaming_struct.get('transition_heading') or _block_text(teaming_strategy, 3, ''))
        _set_block_text(teaming_strategy, 4, teaming_struct.get('transition_paragraph') or _block_text(teaming_strategy, 4, ''))
        transition_bullets = teaming_struct['transition_bullets']
        for idx in range(3):
            _set_block_text(teaming_strategy, 5 + idx, transition_bullets[idx] if len(transition_bullets) > idx else _block_text(teaming_strategy, 5 + idx, ''))

    key_differentiators = sections.get('key_differentiators', {})
    diff_struct = structured['key_differentiators']
    _set_block_text(key_differentiators, 0, diff_struct.get('intro') or _block_text(key_differentiators, 0, ''))
    diff_items = diff_struct['items']
    for idx in range(5):
        if len(diff_items) > idx and isinstance(diff_items[idx], dict):
            blocks = key_differentiators.get('blocks') or []
            block = blocks[idx + 1] if len(blocks) > idx + 1 else {}
            if isinstance(block.get('text'), list):
                block['text'][0] = _truncate(str(diff_items[idx].get('title') or block['text'][0]), 80)
            _set_framed_text(key_differentiators, idx + 1, _truncate(str(diff_items[idx].get('detail') or ''), 240))

    market_capacity = sections.get('market_capacity_confirmation', {})
    market_struct = structured['market_capacity_confirmation']
    _set_block_text(market_capacity, 0, market_struct.get('opening') or _block_text(market_capacity, 0, ''))
    criteria = market_struct['criteria']
    for idx in range(4):
        criterion = criteria[idx] if len(criteria) > idx and isinstance(criteria[idx], dict) else {}
        _set_block_text(market_capacity, idx * 2 + 1, criterion.get('label') or _block_text(market_capacity, idx * 2 + 1, f'Criterion {idx + 1}'))
        _set_block_text(market_capacity, idx * 2 + 2, criterion.get('text') or _block_text(market_capacity, idx * 2 + 2, ''))
    _set_block_text(market_capacity, 9, market_struct.get('readiness_label') or _block_text(market_capacity, 9, '6.1 Technical Infrastructure Readiness'))
    readiness_bullets = market_struct['readiness_bullets']
    for idx in range(4):
        _set_block_text(market_capacity, 10 + idx, readiness_bullets[idx] if len(readiness_bullets) > idx else _block_text(market_capacity, 10 + idx, ''))

    closing = sections.get('points_of_contact_and_closing', {})
    closing_struct = structured['points_of_contact_and_closing']
    closing_paragraphs = closing_struct['paragraphs']
    _set_block_text(closing, 0, closing_paragraphs[0] if len(closing_paragraphs) > 0 else _block_text(closing, 0, ''))
    _set_block_text(closing, 1, closing_paragraphs[1] if len(closing_paragraphs) > 1 else _block_text(closing, 1, ''))

    return payload
