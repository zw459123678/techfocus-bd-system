# Scripts

This directory contains operator-facing and maintenance scripts.

## Categories

- pipeline runners: `scripts/pipeline/` (`run_daily_capture.py`, `generate_report.py`)
- database admin: `scripts/admin/` (`init_db.py`, `upgrade_db.py`, `check_config.py`, `inspect_recent_runs.py`)
- workflow ops: `scripts/workflow/` (`mark_reviewed.py`, `mark_ready_to_send.py`, `mark_submitted.py`, `log_outcome.py`)
- analysis / investigation: `scripts/analysis/` (`debug_score_sample_opportunity.py`, `inspect_pdf.py`, `inspect_recent_opportunities.py`)
- knowledge processing: `scripts/knowledge/` (`extract_staff_profiles.py`, `index_resumes.py`)
- backfills / historical repair: `scripts/backfill/` (`backfill_naics.py`, `backfill_contacts.py`, `reclassify_go_types.py`)
- docx utilities: `scripts/docx/` (`docx_render_from_json.py`, standalone/manual renderer, not the main pipeline path)
- email helpers: `scripts/email/` (`send_custom_docx_email.py`, `send_updated_daily_reports.py`)
- external integrations: `scripts/integrations/` (`sync_google_sheet.py`)

All utilities should be invoked from their categorized module paths under `scripts/<category>/`.

## Suggested navigation

- Want the daily ingestion/report flow? Start in `scripts/pipeline/` and `app/pipeline/`.
- Want scoring / hard-filter logic? Start in `app/rules/` and `app/opportunity/`.
- Want package assembly / submission artifacts? Start in `app/workflow/` and `app/proposals/` (including `app/proposals/generators/`).
- Want the maintained proposal-generation flow? Start in `app/proposals/doc_generation.py`, `app/pipeline/package_generation.py`, and `app/proposals/proposal_docx.py`.
- Want historical repair jobs? Start in `scripts/backfill/`.
- Want external exports or syncs? Start in `scripts/integrations/` and `app/integrations/google_sheets_sync.py`.

## Temp / scratch artifacts

- put ad-hoc investigation output under `tmp/`
- use `scratch/` only for larger manual experiments that should stay grouped but remain untracked
- avoid dropping `tmp_*`, `out.json`, or `run_output.log` files at repo root

## Notable script

### `extract_staff_profiles.py`

Reads PDF resumes from `knowledge_base/resume_raw/` and writes structured JSON capability profiles into `knowledge_base/staff_profiles/` using Gemini.

Suggested usage:

```bash
./venv/bin/python -m scripts.knowledge.extract_staff_profiles
```

Requirements:
- `.env` with `GEMINI_API_KEY`
- raw resume PDFs present under `knowledge_base/resume_raw/`

## Invocation convention

Prefer module-style entrypoints:

```bash
./venv/bin/python -m scripts.<category>.<script_name>
```

Examples:

```bash
./venv/bin/python -m scripts.pipeline.run_daily_capture
./venv/bin/python -m scripts.integrations.sync_google_sheet
./venv/bin/python -m scripts.backfill.backfill_go_first_detected_at
```

## Legacy scripts

The following scripts are retained mainly for historical/debug reference and are not the primary maintained ingestion path:

- `scripts/pipeline/legacy_sync_sam.py`
- `scripts/pipeline/legacy_sync_sam_naics.py`

Prefer `scripts.pipeline.run_daily_capture` for the maintained daily workflow.

This avoids import-path drift that can happen with direct `python path/to/file.py` execution.

Because it processes potentially sensitive staffing material, review outputs before wider use.
