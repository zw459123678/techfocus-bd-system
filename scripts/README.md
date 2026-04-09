# Scripts

This directory contains operator-facing and maintenance scripts.

## Categories

- pipeline runners: `scripts/pipeline/` (`run_daily_capture.py`, `generate_report.py`)
- database admin: `scripts/admin/` (`init_db.py`, `upgrade_db.py`, `_operator_db.py`)
- workflow ops: `scripts/workflow/` (`mark_reviewed.py`, `mark_ready_to_send.py`, `mark_submitted.py`, `log_outcome.py`)
- analysis / investigation: `scripts/analysis/` (`score_with_ai.py`, `analyze_pdf.py`, `query_all.py`)
- knowledge processing: `scripts/knowledge/` (`extract_staff_profiles.py`, `index_resumes.py`)
- backfills / historical repair: `scripts/backfill/` (`backfill_naics.py`, `backfill_contacts.py`, `reclassify_go_types.py`)
- docx utilities: `scripts/docx/` (`docx_render_from_json.py`)
- email helpers: `scripts/email/` (`send_custom_docx_email.py`, `send_updated_daily_reports.py`)
- external integrations: `scripts/integrations/` (`sync_google_sheet.py`)

Compatibility wrappers remain at the top level for common operator commands. They are intentionally thin pass-through entrypoints into the categorized modules above.
Less-common/manual utilities may live only in their category directories if there is no strong need for a root-level shortcut.

## Suggested navigation

- Want the daily ingestion/report flow? Start in `scripts/pipeline/` and `app/pipeline/`.
- Want scoring / hard-filter logic? Start in `app/rules/` and `app/opportunity/`.
- Want package assembly / submission artifacts? Start in `app/workflow/`, `app/proposals/`, and `app/proposal_generators/`.
- Want historical repair jobs? Start in `scripts/backfill/`.
- Want external exports or syncs? Start in `scripts/integrations/` and `app/integrations/google_sheets_sync.py`.

## Temp / scratch artifacts

- put ad-hoc investigation output under `tmp/`
- use `scratch/` only for larger manual experiments that should stay grouped but remain untracked
- avoid dropping `tmp_*`, `out.json`, or `run_output.log` files at repo root

## Notable script

### `extract_staff_profiles.py`

Reads PDF resumes from `knowledges/resume_raw/` and writes structured JSON capability profiles into `knowledges/staff_profiles/` using Gemini.

Suggested usage:

```bash
./venv/bin/python -m scripts.knowledge.extract_staff_profiles
```

Requirements:
- `.env` with `GEMINI_API_KEY`
- raw resume PDFs present under `knowledges/resume_raw/`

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

- `scripts/pipeline/sync_sam.py`
- `scripts/pipeline/sync_sam_v2.py`

Prefer `scripts.pipeline.run_daily_capture` for the maintained daily workflow.

This avoids import-path drift that can happen with direct `python path/to/file.py` execution.

Because it processes potentially sensitive staffing material, review outputs before wider use.
