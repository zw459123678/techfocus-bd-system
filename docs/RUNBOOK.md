# Runbook

## First-time setup

```bash
./venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env
./venv/bin/python -m scripts.admin.bootstrap_runtime
./venv/bin/python -m scripts.admin.check_config
./venv/bin/python -m scripts.admin.init_db
./venv/bin/python -m scripts.admin.upgrade_db
```

## Daily workflow

```bash
./venv/bin/python -m scripts.pipeline.run_daily_capture
./venv/bin/python -m scripts.pipeline.generate_report
```

## Runtime maintenance

Create runtime directories:

```bash
./venv/bin/python -m scripts.admin.bootstrap_runtime
```

Show what would be deleted:

```bash
./venv/bin/python -m scripts.admin.clean_runtime --dry-run
```

Reset generated runtime artifacts:

```bash
./venv/bin/python -m scripts.admin.clean_runtime
```

Inspect recent pipeline runs:

```bash
./venv/bin/python -m scripts.admin.inspect_recent_runs --limit 5
```

Also clear session writeback artifacts:

```bash
./venv/bin/python -m scripts.admin.clean_runtime --include-session-writeback
```

## Validation

Automated checks:

```bash
./venv/bin/python -m pytest -q tests/unit
./venv/bin/python -m scripts.analysis.validate_docx_stages
```

Live probes:

```bash
./venv/bin/python tests/live/probe_sam_search.py
./venv/bin/python tests/live/probe_gemini_models.py
```

## Common failure points

- `scripts.admin.check_config` reports AI provider errors:
  Fill the key for the selected provider in `.env`.
- Google Sheets sync is skipped:
  Set both `GOOGLE_SERVICE_ACCOUNT_FILE` and `GOOGLE_SHEETS_SPREADSHEET_ID`.
- GO email sending is skipped unexpectedly:
  Check `AUTO_EMAIL_GO`, `RESEND_API_KEY`, and the output of `scripts.admin.check_config`.
- Runtime directories are missing:
  Re-run `scripts.admin.bootstrap_runtime`.
- A run looks suspicious and you want quick counts:
  Use `scripts.admin.inspect_recent_runs --limit 5` and inspect the matching `outputs/reports/runs/<run_id>/run_summary.json`.
