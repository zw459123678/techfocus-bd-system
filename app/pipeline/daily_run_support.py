import os
from typing import Callable, Dict, Iterable, List, Sequence, Tuple

from app.reporting_pkg.run_digest import build_run_digest


SUPPLEMENTAL_MERGE_FIELDS = (
    "typeOfSetAsideDescription",
    "setAsideCode",
    "publishDate",
    "postedDate",
    "responseDate",
    "responseDeadline",
    "responseDeadLine",
    "archiveDate",
    "noticeType",
    "type",
    "fullParentPathName",
    "department",
    "office",
    "naicsCode",
    "naics",
    "uiLink",
    "placeOfPerformance",
    "placeOfPerformanceText",
)


def merge_opportunity_results(
    primary_results: Sequence[Dict],
    supplemental_results: Sequence[Dict],
    query_stats: Sequence[Tuple],
    supplemental_stats: Sequence[Tuple],
) -> Tuple[List[Dict], List[Tuple], int]:
    merged_results: Dict[str, Dict] = {}
    for record in primary_results:
        opp_id = record.get("_id") or record.get("solicitationNumber")
        if opp_id:
            merged_results[opp_id] = record

    supplemental_new = 0
    for record in supplemental_results:
        opp_id = record.get("_id") or record.get("solicitationNumber")
        if not opp_id:
            continue
        existing = merged_results.get(opp_id)
        if not existing:
            merged_results[opp_id] = record
            supplemental_new += 1
            continue
        for field in ("_query_bundle", "_query_set_aside_variant"):
            existing.setdefault(field, [])
            for value in record.get(field, []):
                if value not in existing[field]:
                    existing[field].append(value)
        if not existing.get("_detail_record") and record.get("_detail_record"):
            existing["_detail_record"] = record.get("_detail_record")
        if not existing.get("description") and record.get("description"):
            existing["description"] = record.get("description")
        for key in SUPPLEMENTAL_MERGE_FIELDS:
            if not existing.get(key) and record.get(key):
                existing[key] = record.get(key)

    merged_query_stats = list(query_stats) + [("supplemental_total", "all", len(supplemental_results), supplemental_new)] + list(supplemental_stats)
    return list(merged_results.values()), merged_query_stats, supplemental_new


def partition_processing_results(process_results: Iterable):
    new_goes = []
    rule_watches = []
    for result in process_results:
        if not result:
            continue
        if isinstance(result, tuple) and len(result) == 4 and result[0] == "RULE_WATCH":
            rule_watches.append(result[1:])
        else:
            new_goes.append(result)
    return new_goes, rule_watches


def print_processing_summary(run_stats: Dict[str, int], new_goes: Sequence[Tuple], rule_watches: Sequence[Tuple]):
    print("\n--- Summary Report ---")
    print(f"GO candidates this run: {run_stats['go_candidates']}")
    print(f"New GO first detected this run: {run_stats['new_goes']}")
    print(f"Material GO updates re-emailed this run: {run_stats['updated_goes']}")
    print(f"Unchanged GO skipped this run: {run_stats['unchanged_goes']}")
    if new_goes:
        for title, reason, url in new_goes:
            print(f"\n- {title}\n  URL: {url}\n  Reason: {reason}")
    else:
        print("No GO candidates found this run.")
    if rule_watches:
        print(f"\nRule-WATCH opportunities: {len(rule_watches)}")
        for title, reason, url in rule_watches[:10]:
            print(f"- {title}\n  URL: {url}\n  Rule Watch Reason: {reason}")


def build_summary_email_payload(
    get_db_conn_fn: Callable,
    run_id: str,
    run_stats: Dict[str, int],
    rule_watches: Sequence[Tuple],
    query_stats: Sequence[Tuple],
    visibility_diagnostics: Dict[str, int],
    run_reports_dir: str,
    run_downloads_dir: str,
    build_run_digest_fn: Callable = build_run_digest,
):
    summary_lines, classification_counts = build_run_digest_fn(
        get_db_conn_fn,
        run_id,
        run_stats,
        rule_watches,
        query_stats,
        visibility_diagnostics,
    )

    summary_lines.extend(
        [
            "Artifact locations:",
            f"- Reports: {run_reports_dir}",
            f"- Downloads: {run_downloads_dir}",
            "",
            "Attached files:",
            "- Master_Opportunities_Summary.xlsx (full structured data)",
            "- Daily_SAM_Opportunities_Report.md (full narrative report)",
            "",
        ]
    )
    attachments = [
        os.path.join(run_reports_dir, "Master_Opportunities_Summary.xlsx"),
        os.path.join(run_reports_dir, "Daily_SAM_Opportunities_Report.md"),
    ]
    subject = (
        f"SAM.gov Daily BD Digest — New GO: {run_stats['new_goes']} | "
        f"Re-emailed GO updates: {run_stats['updated_goes']} | "
        f"GO-BID: {classification_counts.get('GO_BID', 0)} | "
        f"GO-CAPTURE: {classification_counts.get('GO_CAPTURE', 0)} | "
        f"GO-INTEL: {classification_counts.get('GO_INTEL', 0)}"
    )
    return subject, "\n".join(summary_lines), attachments, classification_counts
