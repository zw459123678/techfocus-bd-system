import ast
import json
import re
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from app.common.paths import KNOWLEDGE_BASE_DIR


COMPANY_PROFILE_PATH = KNOWLEDGE_BASE_DIR / 'combined_company_profile.json'
STAFF_INDEX_PATH = KNOWLEDGE_BASE_DIR / 'staff_capability_index.json'


def _load_json(path: str, default):
    if not Path(path).exists():
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _score_text_against_keywords(text: str, keywords: List[str]) -> int:
    hay = (text or '').lower()
    score = 0
    for kw in keywords:
        if kw.lower() in hay:
            score += 1
    return score


def _selection_reasons(text: str, keywords: Sequence[str]) -> List[str]:
    hay = (text or '').lower()
    reasons = [kw for kw in keywords if kw and kw.lower() in hay]
    return reasons[:4]


def _normalize_requirement_value(value) -> str:
    if isinstance(value, dict):
        return str(value.get('value') or value.get('code') or '').strip()
    text = str(value or '').strip()
    if not text:
        return ''
    if text.startswith('{') and text.endswith('}'):
        try:
            parsed = ast.literal_eval(text)
        except (SyntaxError, ValueError):
            parsed = None
        if isinstance(parsed, dict):
            return str(parsed.get('value') or parsed.get('code') or text).strip()
    return text


def _title_theme_terms(title: str, agency: str = '') -> List[str]:
    text = f'{title or ""} {agency or ""}'.lower()
    base_terms = re.findall(r'[a-z0-9]{4,}', text)
    terms: List[str] = [term for term in base_terms if term not in {'with', 'from', 'sources', 'sought'}]

    def _add(*items: str) -> None:
        for item in items:
            if item and item not in terms:
                terms.append(item)

    if 'monitor' in text:
        _add('monitoring', 'continuous monitoring', 'security monitoring')
    if 'analytic' in text:
        _add('analytics', 'data analytics', 'reporting')
    if 'develop' in text:
        _add('software development', 'application engineering')
    if 'sustain' in text:
        _add('operations and maintenance', 'system sustainment')
    if 'defense' in text or 'dod' in text:
        _add('dod', 'defense', 'mission systems')
    return terms[:20]


def _context_keywords(opportunity: Dict, requirements: Dict) -> List[str]:
    values: List[str] = []
    values.extend(requirements.get('capability_keywords', []) or [])
    values.extend((requirements.get('named_products') or [])[:6])
    values.extend((requirements.get('requirement_lines') or [])[:8])
    values.extend([
        opportunity.get('title', ''),
        opportunity.get('agency', ''),
        opportunity.get('notice_type', ''),
        _normalize_requirement_value(requirements.get('contract_type', '')),
        _normalize_requirement_value(requirements.get('response_type', '')),
    ])
    values.extend(_title_theme_terms(opportunity.get('title', ''), opportunity.get('agency', '')))
    keywords: List[str] = []
    for value in values:
        text = str(value or '').strip()
        if text and text not in keywords:
            keywords.append(text)
    return keywords


def _rank_item(score: int, payload: Dict) -> Tuple[int, Dict]:
    return score, payload


def select_relevant_experience(opportunity: Dict, requirements: Dict, top_n: int = 5) -> List[Dict]:
    staff_index = _load_json(STAFF_INDEX_PATH, {'profiles': []})
    company_profile = _load_json(COMPANY_PROFILE_PATH, {})
    keywords = _context_keywords(opportunity, requirements)
    title_desc = f"{opportunity.get('title', '')} {opportunity.get('description', '')}"

    ranked: List[Tuple[int, Dict]] = []
    for profile in staff_index.get('profiles', []):
        profile_text = ' '.join([
            profile.get('headline', ''),
            ' '.join(profile.get('top_skills', [])),
            profile.get('summary_excerpt', ''),
            ' '.join(profile.get('certifications', [])),
        ])
        score = _score_text_against_keywords(profile_text, keywords)
        agency_text = (opportunity.get('agency') or '').lower()
        profile_agencies = ' '.join(str(x) for x in profile.get('agencies', []) if x).lower()
        if agency_text and agency_text in profile_agencies:
            score += 2
        if score > 0:
            ranked.append(_rank_item(score, {
                'type': 'staff_profile',
                'name': profile.get('name', 'Unknown'),
                'headline': profile.get('headline', ''),
                'skills': profile.get('top_skills', [])[:8],
                'score': score,
                'selection_reasons': _selection_reasons(profile_text, keywords),
                'summary': profile.get('summary_excerpt', '')[:600],
            }))

    capabilities = company_profile.get('capabilities', {})
    capability_summary = {
        'type': 'company_capability',
        'name': 'Combined TechFocus + Paragon capability base',
        'headline': 'Company capability context',
        'skills': capabilities.get('core', [])[:10],
        'score': _score_text_against_keywords(title_desc, capabilities.get('core', [])),
        'selection_reasons': _selection_reasons(title_desc, capabilities.get('core', [])),
        'summary': company_profile.get('positioning_guidance', {}).get('default', ''),
    }
    ranked.append(_rank_item(capability_summary['score'], capability_summary))

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return [payload for _score, payload in ranked[:top_n]]


def render_experience_summary(items: List[Dict]) -> str:
    if not items:
        return 'No strong past performance or staffing match identified yet.'
    lines = []
    for item in items:
        lines.append(f"- {item.get('name', 'Unknown')} | score={item.get('score', 0)} | {item.get('headline', '')}")
        if item.get('selection_reasons'):
            lines.append(f"  Match: {', '.join(item.get('selection_reasons', [])[:4])}")
        if item.get('skills'):
            lines.append(f"  Skills: {', '.join(item.get('skills', [])[:8])}")
        if item.get('summary'):
            lines.append(f"  Summary: {item.get('summary', '')}")
    return '\n'.join(lines)
