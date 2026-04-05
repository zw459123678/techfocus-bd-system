# Scripts

This directory contains operator-facing and maintenance scripts.

## Categories

- pipeline runners: `scripts/pipeline/` (`run_daily_capture.py`, `generate_report.py`, `sync_sam.py`)
- database admin: `scripts/admin/` (`init_db.py`, `upgrade_db.py`, `_operator_db.py`)
- workflow ops: `scripts/workflow/` (`mark_reviewed.py`, `mark_ready_to_send.py`, `mark_submitted.py`, `log_outcome.py`)
- analysis / investigation: `scripts/analysis/` (`score_with_ai.py`, `analyze_pdf.py`, `query_all.py`)
- knowledge processing: `scripts/knowledge/` (`extract_staff_profiles.py`, `index_resumes.py`)

Compatibility wrappers remain at the top level for common operator commands. They should stay as thin pass-through entrypoints into the categorized modules above.

## Temp / scratch artifacts

- put ad-hoc investigation output under `tmp/`
- use `scratch/` only for larger manual experiments that should stay grouped but remain untracked
- avoid dropping `tmp_*`, `out.json`, or `run_output.log` files at repo root

## Notable script

### `extract_staff_profiles.py`

Reads PDF resumes from `knowledges/resume_raw/` and writes structured JSON capability profiles into `knowledges/staff_profiles/` using Gemini.

Suggested usage:

```bash
./venv/bin/python scripts/extract_staff_profiles.py
```

Requirements:
- `.env` with `GEMINI_API_KEY`
- raw resume PDFs present under `knowledges/resume_raw/`

Because it processes potentially sensitive staffing material, review outputs before wider use.
