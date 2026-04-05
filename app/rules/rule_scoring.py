from typing import Dict, List, Tuple


def apply_base_signals(scoring: Dict, naics_match: bool, strict_required: bool, preferred_set_aside: bool, preferred_agency: bool, matched_keywords: List[str], notice_type: str, naics: str, set_aside: str, agency: str, score_breakdown: Dict[str, int], reasons: List[str], rule_score: int) -> int:
    if naics_match:
        score_breakdown['naics_match'] = scoring['naics_match']
        rule_score += scoring['naics_match']
        reasons.append(f'NAICS match: {naics or "unknown"}')
    elif strict_required:
        reasons.append('Rejected: NAICS did not match strict allowlist')

    if preferred_set_aside:
        score_breakdown['preferred_set_aside'] = scoring['preferred_set_aside']
        rule_score += scoring['preferred_set_aside']
        reasons.append(f'Preferred set-aside: {set_aside}')

    if preferred_agency:
        score_breakdown['preferred_agency'] = scoring['preferred_agency']
        rule_score += scoring['preferred_agency']
        reasons.append(f'Preferred agency: {agency}')

    if matched_keywords:
        keyword_points = min(len(matched_keywords), scoring['include_keyword_cap'])
        score_breakdown['include_keywords'] = keyword_points
        rule_score += keyword_points
        reasons.append('Keyword match: ' + ', '.join(matched_keywords[:6]))

    if notice_type == 'sources_sought':
        sources_sought_bonus = int(scoring.get('sources_sought_bonus', 1))
        score_breakdown['notice_type_adjustment'] = sources_sought_bonus
        rule_score += sources_sought_bonus
        reasons.append('Notice type: Sources Sought / RFI (capture signal)')
    elif notice_type == 'solicitation':
        reasons.append('Notice type: Solicitation')

    return rule_score


def apply_exclusion_and_timing(scoring: Dict, excluded_keywords: List[str], is_past_due: bool, notice_type: str, deadline_date, score_breakdown: Dict[str, int], reasons: List[str], rule_score: int) -> Tuple[int, bool]:
    hard_reject = bool(excluded_keywords)
    if excluded_keywords:
        score_breakdown['exclude_penalty'] = -scoring['exclude_penalty']
        rule_score -= scoring['exclude_penalty']
        reasons.append('Excluded by keyword: ' + ', '.join(excluded_keywords[:6]))

    if is_past_due:
        if notice_type == 'solicitation':
            penalty = int(scoring.get('past_due_solicitation_penalty', 100))
            score_breakdown['time_filter'] = -penalty
            rule_score -= penalty
            hard_reject = True
            reasons.append(f'Time filter: solicitation is past due ({deadline_date.isoformat()})')
        elif notice_type == 'sources_sought':
            penalty = int(scoring.get('past_due_sources_sought_penalty', 1))
            score_breakdown['time_filter'] = -penalty
            rule_score -= penalty
            reasons.append(f'Time filter: sources sought is past due but still reviewable ({deadline_date.isoformat()})')
        else:
            penalty = int(scoring.get('past_due_other_penalty', 2))
            score_breakdown['time_filter'] = -penalty
            rule_score -= penalty
            reasons.append(f'Time filter: notice is past due ({deadline_date.isoformat()})')
    elif deadline_date:
        reasons.append(f'Time filter: open through {deadline_date.isoformat()}')

    return rule_score, hard_reject
