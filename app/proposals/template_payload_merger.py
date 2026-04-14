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


def _replace_blocks(section: Dict, blocks) -> None:
    section['blocks'] = blocks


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
        technical_blocks = []
        for idx, pair in enumerate(section_pairs):
            if not isinstance(pair, dict):
                continue
            heading = pair.get('heading') or _block_text(technical, idx * 2, '')
            body = pair.get('body') or _block_text(technical, idx * 2 + 1, '')
            if heading:
                technical_blocks.append({'type': 'subheading', 'text': heading})
            if body:
                technical_blocks.append({'type': 'paragraph', 'text': body})
        if technical_blocks:
            _replace_blocks(technical, technical_blocks)

    key_personnel = sections.get('key_personnel', {})
    if key_personnel:
        personnel_struct = structured['key_personnel']
        key_personnel['table']['rows'] = personnel_struct['rows']
        key_personnel['intro'] = personnel_struct.get('intro') or key_personnel.get('intro', '')
        section_pairs = personnel_struct['section_pairs']
        personnel_blocks = []
        for idx, pair in enumerate(section_pairs):
            if not isinstance(pair, dict):
                continue
            heading = pair.get('heading') or _block_text(key_personnel, idx * 2, '')
            body = pair.get('body') or _block_text(key_personnel, idx * 2 + 1, '')
            if heading:
                personnel_blocks.append({'type': 'subheading', 'text': heading})
            if body:
                personnel_blocks.append({'type': 'paragraph', 'text': body})
        if personnel_blocks:
            _replace_blocks(key_personnel, personnel_blocks)

    past_performance = sections.get('past_performance', {})
    if past_performance:
        past_struct = structured['past_performance']
        past_performance['intro'] = past_struct.get('intro') or past_performance.get('intro', '')
        past_performance['table']['rows'] = past_struct['rows']
        highlight_pairs = past_struct['highlight_pairs']
        past_blocks = [{'type': 'subheading', 'text': _block_text(past_performance, 0, '3.1 Selected Performance Highlights')}]
        for idx, pair in enumerate(highlight_pairs):
            if not isinstance(pair, dict):
                continue
            title = pair.get('title') or _block_text(past_performance, idx * 2 + 1, '')
            detail = pair.get('detail') or _block_text(past_performance, idx * 2 + 2, '')
            if title:
                past_blocks.append({'type': 'highlight', 'text': title})
            if detail:
                past_blocks.append({'type': 'paragraph', 'text': detail})
        if past_blocks:
            _replace_blocks(past_performance, past_blocks)

    teaming_strategy = sections.get('teaming_strategy', {})
    if teaming_strategy:
        teaming_struct = structured['teaming_strategy']
        teaming_strategy['intro'] = teaming_struct.get('intro') or teaming_strategy.get('intro', '')
        teaming_strategy['table']['rows'] = teaming_struct['rows']
        block_items = teaming_struct['block_items']
        teaming_blocks = []
        for item in block_items:
            if not isinstance(item, dict):
                continue
            block_type = str(item.get('type') or 'paragraph')
            text = str(item.get('text') or '')
            if text:
                teaming_blocks.append({'type': block_type, 'text': text})
        if teaming_blocks:
            _replace_blocks(teaming_strategy, teaming_blocks)

    key_differentiators = sections.get('key_differentiators', {})
    diff_struct = structured['key_differentiators']
    intro_text = diff_struct.get('intro') or _block_text(key_differentiators, 0, '')
    diff_items = diff_struct['items']
    diff_blocks = [{'type': 'paragraph', 'text': intro_text}] if intro_text else []
    for idx, item in enumerate(diff_items):
        if not isinstance(item, dict):
            continue
        blocks = key_differentiators.get('blocks') or []
        block = blocks[idx + 1] if len(blocks) > idx + 1 else {}
        default_title = block.get('text', ['',''])[0] if isinstance(block.get('text'), list) else ''
        title = _truncate(str(item.get('title') or default_title), 80)
        detail = _truncate(str(item.get('detail') or ''), 240)
        if title or detail:
            diff_blocks.append({'type': 'framed_item', 'text': [title, detail]})
    if diff_blocks:
        _replace_blocks(key_differentiators, diff_blocks)

    market_capacity = sections.get('market_capacity_confirmation', {})
    market_struct = structured['market_capacity_confirmation']
    market_blocks = []
    opening = market_struct.get('opening') or _block_text(market_capacity, 0, '')
    if opening:
        market_blocks.append({'type': 'paragraph', 'text': opening})
    criteria = market_struct['criteria']
    for idx, criterion in enumerate(criteria):
        if not isinstance(criterion, dict):
            continue
        label = criterion.get('label') or f'Criterion {idx + 1}'
        text = criterion.get('text') or ''
        if label:
            market_blocks.append({'type': 'subheading', 'text': label})
        if text:
            market_blocks.append({'type': 'paragraph', 'text': text})
    readiness_label = market_struct.get('readiness_label') or f"6.{len(criteria) + 1} Technical Infrastructure and Delivery Readiness"
    if readiness_label:
        market_blocks.append({'type': 'subheading', 'text': readiness_label})
    readiness_bullets = market_struct['readiness_bullets']
    for bullet in readiness_bullets:
        if bullet:
            market_blocks.append({'type': 'bullet', 'text': bullet})
    if market_blocks:
        _replace_blocks(market_capacity, market_blocks)

    closing = sections.get('points_of_contact_and_closing', {})
    closing_struct = structured['points_of_contact_and_closing']
    closing_paragraphs = closing_struct['paragraphs']
    _set_block_text(closing, 0, closing_paragraphs[0] if len(closing_paragraphs) > 0 else _block_text(closing, 0, ''))
    _set_block_text(closing, 1, closing_paragraphs[1] if len(closing_paragraphs) > 1 else _block_text(closing, 1, ''))

    return payload
