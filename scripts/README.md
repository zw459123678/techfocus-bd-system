# Scripts

This directory contains operator-facing and maintenance scripts.

## Categories

- pipeline runners: `run_daily_capture.py`, `generate_report.py`
- database admin: `scripts/admin/` (`init_db.py`, `upgrade_db.py`, `_operator_db.py`)
- workflow ops: `scripts/workflow/` (`mark_reviewed.py`, `mark_ready_to_send.py`, `mark_submitted.py`, `log_outcome.py`)
- manual investigation / one-off tooling: ad hoc helper scripts

Compatibility wrappers remain at the top level for common operator commands.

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
