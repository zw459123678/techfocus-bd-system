import json


def _display_go_type(value):
    mapping = {
        'GO_BID': 'GO-BID',
        'GO_CAPTURE': 'GO-CAPTURE',
        'GO_INTEL': 'GO-INTEL',
        'NO_GO': 'NO-GO',
    }
    return mapping.get(value, value or 'N/A')


def _display_tier(value):
    return value or 'N/A'


def _parse_requirements(value):
    try:
        loaded = json.loads(value) if isinstance(value, str) and value else (value or {})
    except Exception:
        loaded = {}
    return {
        'clearance_required': loaded.get('clearance_required', ''),
        'response_type': loaded.get('response_type', ''),
        'incumbent_risk': loaded.get('incumbent_risk', ''),
    }


def build_summary_lines(run_id, run_stats, rule_watches, query_stats, classification_counts=None, model_version='bd_100_v1', policy_version='classification_policy_v1', visibility_diagnostics=None):
    classification_counts = classification_counts or {}
    visibility_diagnostics = visibility_diagnostics or {}
    lines = [
        'SAM.gov Daily BD Digest',
        f'Run ID: {run_id}',
        f'Model Version: {model_version}',
        f'Policy Version: {policy_version}',
        '',
        'Executive Summary:',
        f"- GO candidates this run: {run_stats['go_candidates']}",
        f"- New GO first detected: {run_stats['new_goes']}",
        f"- Material GO updates re-emailed: {run_stats['updated_goes']}",
        f"- Unchanged GO skipped: {run_stats['unchanged_goes']}",
        f"- Processing errors: {run_stats['processing_errors']}",
        f'- Rule-WATCH: {len(rule_watches)}',
        f"- NO-GO: {run_stats['no_gos']}",
        f"- GO emails sent: {run_stats['go_emails_sent']}",
        f"- GO-BID: {classification_counts.get('GO_BID', 0)} | GO-CAPTURE: {classification_counts.get('GO_CAPTURE', 0)} | GO-INTEL: {classification_counts.get('GO_INTEL', 0)} | WATCH: {classification_counts.get('WATCH', 0)} | NO-GO: {classification_counts.get('NO_GO', 0)}",
        '',
        'Recommended action:',
    ]
    if run_stats['new_goes'] > 0:
        lines.append('- Review newly detected GO items first; at least one item crossed into GO for the first time today.')
    elif run_stats['go_candidates'] > 0:
        lines.append('- No first-detected GO items were found; current GO candidates appear unchanged and were intentionally not re-emailed.')
    else:
        lines.append('- No GO candidates surfaced in this run; review WATCH only if bandwidth allows.')
    lines.append('')
    lines.append('GO visibility diagnostics:')
    lines.append(f"- First-detected GO rows today: {visibility_diagnostics.get('first_detected_go_total', 0)}")
    lines.append(f"- Daily-sheet visible GO rows today: {visibility_diagnostics.get('daily_visible_go_total', 0)}")
    lines.append(f"- Blocked by past deadline: {visibility_diagnostics.get('blocked_deadline_past', 0)}")
    lines.append(f"- Blocked by past inactive date: {visibility_diagnostics.get('blocked_inactive_date_past', 0)}")
    lines.append(f"- Blocked by excluded notice type: {visibility_diagnostics.get('blocked_excluded_notice_type', 0)}")
    lines.append(f"- Blocked by non-GO status: {visibility_diagnostics.get('blocked_not_go', 0)}")
    lines.append(f"- Blocked by other policy reasons: {visibility_diagnostics.get('blocked_other', 0)}")
    lines.append('')
    lines.append('GO pipeline actions:')
    lines.append(f"- New GO first detected and emailed: {run_stats['new_goes']}")
    lines.append(f"- Material GO updates re-emailed: {run_stats['updated_goes']}")
    lines.append(f"- Unchanged GO skipped: {run_stats['unchanged_goes']}")
    lines.append(f"- Processing errors: {run_stats['processing_errors']}")
    lines.append(f"- Total GO emails sent: {run_stats['go_emails_sent']}")
    lines.append('')
    lines.append('Fetch diagnostics:')
    for bundle_name, variant_label, raw_count, unique_count in query_stats:
        lines.append(f'- {variant_label} | {bundle_name}')
        lines.append(f'  Raw hits: {raw_count}; New unique: {unique_count}')
    lines.append('')
    return lines


def append_ranked_items(lines, title, rows, row_type='scored'):
    lines.append(title)
    if not rows:
        lines.append('- None')
        lines.append('')
        return
    for row in rows:
        if row_type == 'rule_watch':
            item_title, url, deadline, notice_id = row
            lines.append(f'- {item_title}')
            lines.append('  Score: rule-only watch (no AI score)')
            lines.append(f"  Deadline: {deadline or 'N/A'}")
            lines.append(f'  URL: {url}')
            lines.append(f'  Notice ID: {notice_id}')
        elif row_type == 'no_go':
            item_title, url, reason, rule_score, deadline = row
            lines.append(f'- {item_title}')
            lines.append(f'  Score: {rule_score}')
            lines.append(f"  Deadline: {deadline or 'N/A'}")
            lines.append(f'  URL: {url}')
            lines.append(f"  Why rejected: {reason or 'No explanation available.'}")
        else:
            item_title, url, reason, total_score, win_probability, win_probability_value, deadline, fit_score, access_score, agency_fit_score, competition_score, timing_score, contract_type_score, strategic_score, solicitation_number, psc_code, parsed_requirements_json, source_status, pipeline_status, go_type, tier = row
            req = _parse_requirements(parsed_requirements_json)
            lines.append(f'- {item_title}')
            lines.append(f"  Type/Tier: {_display_go_type(go_type)} | {_display_tier(tier)}")
            lines.append(f'  Score: {total_score}/100')
            lines.append(f"  Win Probability: {float(win_probability_value or 0):.2f} ({win_probability or 'N/A'})")
            lines.append(f"  Breakdown: Capability Fit {fit_score}/25 | Accessibility {access_score}/20 | Agency Fit {agency_fit_score}/15 | Competition Risk {competition_score}/10 | Timing/Actionability {timing_score}/10 | Contract Type Fit {contract_type_score}/10 | Strategic Value {strategic_score}/10")
            lines.append(f"  Solicitation: {solicitation_number or 'N/A'} | PSC: {psc_code or 'N/A'}")
            lines.append(f"  Clearance: {req['clearance_required'] or 'N/A'} | Response Type: {req['response_type'] or 'N/A'} | Incumbent Risk: {req['incumbent_risk'] or 'N/A'}")
            lines.append(f"  Source/Pipeline Status: {source_status or 'N/A'} / {pipeline_status or 'N/A'}")
            lines.append(f"  Deadline: {deadline or 'N/A'}")
            lines.append(f'  URL: {url}')
            lines.append(f"  Why it matters: {reason or 'No explanation available.'}")
        lines.append('')
