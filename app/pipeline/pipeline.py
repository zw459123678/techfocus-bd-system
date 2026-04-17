import concurrent.futures
from functools import partial
import warnings

from app.common.paths import REPO_ROOT
from app.db.connection import get_db_conn
from app.common.run_stats import attach_run_stats_lock
from app.integrations.ai_client import capture_token_usage, summarize_token_usage
from app.integrations.emailing import send_summary_email
from app.common.config import PIPELINE_MAX_WORKERS
from app.pipeline.daily_run_support import (
    build_summary_email_payload,
    merge_opportunity_results,
    partition_processing_results,
    print_processing_summary,
    write_run_summary_artifact,
)
from app.pipeline.pipeline_config import HEADERS, TARGET_NAICS, QUERY_BUNDLES, SET_ASIDE_VARIANTS, RESULTS_PER_QUERY, build_run_stats, build_runtime_paths
from app.integrations.sam_fetcher import fetch_query_matrix_results
from app.integrations.sam_api_supplemental_fetcher import fetch_supplemental_results, is_enabled as supplemental_fetch_enabled
from app.pipeline.opportunity_processor import ProcessingRuntime, process_single_opportunity
from app.pipeline.pipeline_runtime import ensure_run_record, ensure_runtime_dirs, finalize_run_record
from app.integrations.google_sheets_sync import is_enabled as google_sheets_sync_enabled, sync_opportunities
from app.workflow.go_visibility_diagnostics import compute_go_visibility_diagnostics
from app.reporting.reporting import generate_reports

import urllib3
warnings.filterwarnings("ignore", category=FutureWarning, module=r"google\..*")
warnings.filterwarnings("ignore", category=FutureWarning, module=r"google_genai\..*")
warnings.filterwarnings("ignore", message=r".*All support for the `google\.generativeai` package has ended.*", category=FutureWarning)
warnings.filterwarnings("ignore", category=FutureWarning, module=r"urllib3\..*")
try:
    warnings.filterwarnings("ignore", category=urllib3.exceptions.NotOpenSSLWarning)
except Exception:
    pass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def _build_daily_runtime_state():
    runtime_paths = build_runtime_paths(None)
    return runtime_paths, attach_run_stats_lock(build_run_stats())

def process_daily():
    runtime_paths, run_stats = _build_daily_runtime_state()
    run_id = runtime_paths['run_id']
    downloads_dir = runtime_paths['downloads_dir']
    run_downloads_dir = runtime_paths['run_downloads_dir']
    run_reports_dir = runtime_paths['run_reports_dir']

    print("--- Starting Daily SAM.gov Capture & AI Scoring (Optimized & Saving PDFs) ---")
    print(f"Rule engine active. NAICS prefilter: {', '.join(TARGET_NAICS)}")

    raw_results, results, query_stats = fetch_query_matrix_results(
        HEADERS,
        TARGET_NAICS,
        QUERY_BUNDLES,
        SET_ASIDE_VARIANTS,
        RESULTS_PER_QUERY,
    )

    supplemental_results = []
    supplemental_stats = []
    if supplemental_fetch_enabled():
        try:
            supplemental_results, supplemental_stats = fetch_supplemental_results()
            print(f"Fetched {len(supplemental_results)} supplemental SAM API opportunities.")
        except Exception as e:
            print(f"Supplemental SAM API fetch failed: {e}")
    else:
        print("Supplemental SAM API fetch disabled or missing SAM_API_KEY.")

    results, query_stats, supplemental_new = merge_opportunity_results(
        results,
        supplemental_results,
        query_stats,
        supplemental_stats,
    )

    ensure_run_record(get_db_conn, run_id, len(raw_results) + len(supplemental_results), len(results))
    print(f"Run ID: {run_id}")
    print(f"Fetched {len(raw_results)} raw opportunities across primary query matrix.")
    print(f"Fetched {len(supplemental_results)} raw opportunities across supplemental API fetch.")
    print(f"Supplemental unique adds after merge: {supplemental_new}")
    print(f"Unique opportunities after merged dedupe: {len(results)}")
    
    ensure_runtime_dirs(downloads_dir, run_downloads_dir, run_reports_dir)
    
    runtime = ProcessingRuntime(
        run_id=run_id,
        repo_root=REPO_ROOT,
        downloads_dir=downloads_dir,
        run_downloads_dir=run_downloads_dir,
        run_stats=run_stats,
        headers=HEADERS,
    )

    with capture_token_usage() as token_records:
        # Run in parallel using ThreadPoolExecutor
        with concurrent.futures.ThreadPoolExecutor(max_workers=PIPELINE_MAX_WORKERS) as executor:
            process_record = partial(process_single_opportunity, runtime=runtime)
            futures = [executor.submit(process_record, r) for r in results]
            process_results = [future.result() for future in concurrent.futures.as_completed(futures)]

    ai_usage = summarize_token_usage(token_records)
    run_stats['ai_request_count'] = ai_usage['request_count']
    run_stats['ai_input_tokens'] = ai_usage['input_tokens']
    run_stats['ai_output_tokens'] = ai_usage['output_tokens']
    run_stats['ai_cache_creation_input_tokens'] = ai_usage['cache_creation_input_tokens']
    run_stats['ai_cache_read_input_tokens'] = ai_usage['cache_read_input_tokens']
    run_stats['ai_total_tokens'] = ai_usage['total_tokens']
    print(
        "AI usage this run: "
        f"{run_stats['ai_request_count']} requests | "
        f"{run_stats['ai_total_tokens']} total tokens "
        f"(input={run_stats['ai_input_tokens']}, output={run_stats['ai_output_tokens']}, "
        f"cache_create={run_stats['ai_cache_creation_input_tokens']}, "
        f"cache_read={run_stats['ai_cache_read_input_tokens']})"
    )

    new_goes, rule_watches = partition_processing_results(process_results)
    print_processing_summary(run_stats, new_goes, rule_watches)

    try:
        report_paths = generate_reports(run_reports_dir)
        print(
            "Report files generated: "
            f"{report_paths.get('workbook_path')} | {report_paths.get('markdown_path')}"
        )
    except Exception as e:
        print(f"Final report file generation failed: {e}")

    visibility_diagnostics = compute_go_visibility_diagnostics()
    summary_subject, summary_body, summary_attachments, _classification_counts = build_summary_email_payload(
        get_db_conn_fn=get_db_conn,
        run_id=run_id,
        run_stats=run_stats,
        rule_watches=rule_watches,
        query_stats=query_stats,
        visibility_diagnostics=visibility_diagnostics,
        run_reports_dir=run_reports_dir,
        run_downloads_dir=run_downloads_dir,
    )
    run_summary_path = write_run_summary_artifact(
        run_id=run_id,
        run_stats=run_stats,
        query_stats=query_stats,
        visibility_diagnostics=visibility_diagnostics,
        classification_counts=_classification_counts,
        summary_subject=summary_subject,
        summary_attachments=summary_attachments,
        run_reports_dir=run_reports_dir,
    )
    print(f"Run summary written: {run_summary_path}")

    summary_email_sent = send_summary_email(summary_subject, summary_body, summary_attachments)

    if google_sheets_sync_enabled():
        try:
            sync_result = sync_opportunities()
            sheet_parts = [
                (
                    f"{sheet.sheet_name}: checked={sheet.candidate_rows}, "
                    f"new_rows={sheet.inserted_rows}, proposal_cells_backfilled={sheet.backfilled_cells}"
                )
                for sheet in sync_result.sheet_results
            ]
            print(
                "Google Sheets sync complete: "
                f"{'; '.join(sheet_parts)} "
                f"to spreadsheet {sync_result.spreadsheet_id}."
            )
        except Exception as e:
            print(f"Google Sheets sync failed: {e}")
    else:
        print('Google Sheets sync skipped: missing configuration.')

    finalize_run_record(get_db_conn, run_id, run_stats, len(raw_results), len(results), summary_email_sent=summary_email_sent)

if __name__ == "__main__":
    process_daily()
