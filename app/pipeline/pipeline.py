import os
import concurrent.futures
from functools import partial
import warnings

from app.db.connection import get_db_conn
from app.integrations.emailing import send_summary_email
from app.common.config import PIPELINE_MAX_WORKERS
from app.pipeline.daily_run_support import (
    build_summary_email_payload,
    merge_opportunity_results,
    partition_processing_results,
    print_processing_summary,
)
from app.pipeline.pipeline_config import HEADERS, TARGET_NAICS, QUERY_BUNDLES, SET_ASIDE_VARIANTS, RESULTS_PER_QUERY, build_run_stats, build_runtime_paths
from app.integrations.sam_fetcher import fetch_query_matrix_results
from app.integrations.sam_api_supplemental_fetcher import fetch_supplemental_results, is_enabled as supplemental_fetch_enabled
from app.pipeline.opportunity_processor import ProcessingRuntime, process_single_opportunity
from app.pipeline.pipeline_runtime import ensure_run_record, ensure_runtime_dirs, finalize_run_record
from app.integrations.google_sheets_sync import is_enabled as google_sheets_sync_enabled, sync_opportunities
from app.go_visibility_diagnostics import compute_go_visibility_diagnostics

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

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
RUNTIME_PATHS = build_runtime_paths(REPO_ROOT)
RUN_ID = RUNTIME_PATHS['run_id']
DOWNLOADS_DIR = RUNTIME_PATHS['downloads_dir']
RUN_DOWNLOADS_DIR = RUNTIME_PATHS['run_downloads_dir']
RUN_REPORTS_DIR = RUNTIME_PATHS['run_reports_dir']
RUN_STATS = build_run_stats()

def process_daily():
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

    ensure_run_record(get_db_conn, RUN_ID, len(raw_results) + len(supplemental_results), len(results))
    print(f"Run ID: {RUN_ID}")
    print(f"Fetched {len(raw_results)} raw opportunities across primary query matrix.")
    print(f"Fetched {len(supplemental_results)} raw opportunities across supplemental API fetch.")
    print(f"Supplemental unique adds after merge: {supplemental_new}")
    print(f"Unique opportunities after merged dedupe: {len(results)}")
    
    ensure_runtime_dirs(DOWNLOADS_DIR, RUN_DOWNLOADS_DIR, RUN_REPORTS_DIR)
    
    runtime = ProcessingRuntime(
        run_id=RUN_ID,
        repo_root=REPO_ROOT,
        downloads_dir=DOWNLOADS_DIR,
        run_downloads_dir=RUN_DOWNLOADS_DIR,
        run_stats=RUN_STATS,
        headers=HEADERS,
    )
    
    # Run in parallel using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=PIPELINE_MAX_WORKERS) as executor:
        process_record = partial(process_single_opportunity, runtime=runtime)
        futures = [executor.submit(process_record, r) for r in results]
        process_results = [future.result() for future in concurrent.futures.as_completed(futures)]

    new_goes, rule_watches = partition_processing_results(process_results)
    print_processing_summary(RUN_STATS, new_goes, rule_watches)

    print("\nSkipping final report file generation (temporarily disabled).")
    print("Report files attached to summary email may be stale until final report generation is re-enabled.")

    visibility_diagnostics = compute_go_visibility_diagnostics()
    summary_subject, summary_body, summary_attachments, _classification_counts = build_summary_email_payload(
        get_db_conn_fn=get_db_conn,
        run_id=RUN_ID,
        run_stats=RUN_STATS,
        rule_watches=rule_watches,
        query_stats=query_stats,
        visibility_diagnostics=visibility_diagnostics,
        run_reports_dir=RUN_REPORTS_DIR,
        run_downloads_dir=RUN_DOWNLOADS_DIR,
    )

    send_summary_email(summary_subject, summary_body, summary_attachments)

    if google_sheets_sync_enabled():
        try:
            synced_count = sync_opportunities()
            print(f"Google Sheets sync complete: {synced_count} rows updated to spreadsheet {os.getenv('GOOGLE_SHEETS_SPREADSHEET_ID', '').strip(chr(34))} tabs [sam机会筛选, 所有go, 所有机会].")
        except Exception as e:
            print(f"Google Sheets sync failed: {e}")
    else:
        print('Google Sheets sync skipped: missing configuration.')

    finalize_run_record(get_db_conn, RUN_ID, RUN_STATS, len(raw_results), len(results))

if __name__ == "__main__":
    process_daily()
