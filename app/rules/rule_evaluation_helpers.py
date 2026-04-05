from typing import Dict, List, Tuple

from app.rules.rule_parsing import keyword_matches


CAPTURE_LIKE_NOTICE_TYPES = {
    'sources_sought', 'rfi', 'draft_rfp', 'proposers_day', 'industry_day',
    'open_call', 'cso', 'ota', 'market_research', 'award_notice'
}


def collect_keyword_signals(text: str, include_keywords: List[str], exclude_keywords: List[str]) -> Tuple[List[str], List[str]]:
    matched_keywords = [kw for kw in include_keywords if keyword_matches(text, kw)]
    excluded_keywords = [kw for kw in exclude_keywords if keyword_matches(text, kw)]
    return matched_keywords, excluded_keywords


def apply_strategic_rules(text: str, naics: str, set_aside: str, strategic_rules: Dict) -> List[str]:
    reasons: List[str] = []
    for rule_name, strategic_rule in strategic_rules.items():
        if not strategic_rule.get('enabled', False):
            continue
        rule_naics = strategic_rule.get('naics', [])
        keywords_all = [k.lower() for k in strategic_rule.get('keywords_all', [])]
        keywords_any = [k.lower() for k in strategic_rule.get('keywords_any', [])]
        set_aside_absent = strategic_rule.get('set_aside_absent', False)

        naics_ok = (not rule_naics) or any(code in naics for code in rule_naics)
        all_ok = all(keyword_matches(text, k) for k in keywords_all) if keywords_all else True
        any_ok = any(keyword_matches(text, k) for k in keywords_any) if keywords_any else True
        set_aside_ok = (not set_aside_absent) or (not set_aside.strip())

        if naics_ok and all_ok and any_ok and set_aside_ok:
            reasons.append(strategic_rule.get('reason', f'Strategic reject: {rule_name}'))
    return reasons


def collect_watch_reasons(text: str, naics: str, watch_rules: Dict) -> List[str]:
    watch_reasons: List[str] = []
    for rule_name, watch_rule in watch_rules.items():
        if not watch_rule.get('enabled', False):
            continue
        rule_naics = watch_rule.get('naics', [])
        keywords_all = [k.lower() for k in watch_rule.get('keywords_all', [])]
        keywords_any = [k.lower() for k in watch_rule.get('keywords_any', [])]
        naics_ok = (not rule_naics) or any(code in naics for code in rule_naics)
        all_ok = all(keyword_matches(text, k) for k in keywords_all) if keywords_all else True
        any_ok = any(keyword_matches(text, k) for k in keywords_any) if keywords_any else True
        if naics_ok and all_ok and any_ok:
            watch_reasons.append(watch_rule.get('reason', f'Strategic watch: {rule_name}'))
    return watch_reasons


def determine_rule_disposition(hard_reject: bool, passes: bool, watch_reasons: List[str], rule_score: int, watch_score_floor: int) -> str:
    qualified_watch = bool(watch_reasons) and (rule_score >= watch_score_floor)
    if hard_reject:
        return 'reject'
    if passes:
        return 'pass'
    if qualified_watch:
        return 'watch'
    return 'reject'
