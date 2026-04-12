import json
import os
from typing import Dict, List

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
COMPANY_PROFILE_PATH = os.path.join(REPO_ROOT, 'knowledge_base', 'combined_company_profile.json')
STAFF_INDEX_PATH = os.path.join(REPO_ROOT, 'knowledge_base', 'staff_capability_index.json')


def _load_json(path: str, default):
    if not os.path.exists(path):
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


def select_relevant_experience(opportunity: Dict, requirements: Dict, top_n: int = 5) -> List[Dict]:
    staff_index = _load_json(STAFF_INDEX_PATH, {'profiles': []})
    company_profile = _load_json(COMPANY_PROFILE_PATH, {})
    keywords = requirements.get('capability_keywords', [])
    title_desc = f"{opportunity.get('title', '')} {opportunity.get('description', '')}"

    ranked = []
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
            ranked.append({
                'type': 'staff_profile',
                'name': profile.get('name', 'Unknown'),
                'headline': profile.get('headline', ''),
                'skills': profile.get('top_skills', [])[:8],
                'score': score,
                'summary': profile.get('summary_excerpt', '')[:600],
            })

    capabilities = company_profile.get('capabilities', {})
    capability_summary = {
        'type': 'company_capability',
        'name': 'Combined TechFocus + Paragon capability base',
        'headline': 'Company capability context',
        'skills': capabilities.get('core', [])[:10],
        'score': _score_text_against_keywords(title_desc, capabilities.get('core', [])),
        'summary': company_profile.get('positioning_guidance', {}).get('default', ''),
    }
    ranked.append(capability_summary)

    ranked.sort(key=lambda x: x['score'], reverse=True)
    return ranked[:top_n]


def render_experience_summary(items: List[Dict]) -> str:
    if not items:
        return 'No strong past performance or staffing match identified yet.'
    lines = []
    for item in items:
        lines.append(f"- {item.get('name', 'Unknown')} | score={item.get('score', 0)} | {item.get('headline', '')}")
        if item.get('skills'):
            lines.append(f"  Skills: {', '.join(item.get('skills', [])[:8])}")
        if item.get('summary'):
            lines.append(f"  Summary: {item.get('summary', '')}")
    return '\n'.join(lines)
