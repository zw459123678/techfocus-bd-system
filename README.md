# TechFocus BD System

## Layout

```text
app/
  pipeline.py           # main SAM.gov ingestion + scoring pipeline
  reporting.py          # markdown/xlsx report generation
  emailing.py           # Resend email sending + cleanup
  doc_generator.py      # generated draft documents for GO/WATCH items
  proposal_docx.py      # styled Word output via python-docx
  rule_engine.py        # hard filters / rule scoring
  workflow.py           # proposal routing, packaging, validation, review helpers
  requirement_extractor.py # requirement and response-signal extraction
  past_performance_router.py # relevant experience / staffing retrieval
  compliance_mapper.py  # requirement-to-response mapping
  submission_modes.py   # submission mode decision logic
  review_policy.py      # review intensity / required section policy
  artifact_manifest.py  # package provenance / manifest generation
  persistence.py        # DB persistence helpers for generated artifacts
  email_policy.py       # outbound GO email decision policy
  workflow_persistence.py # workflow state derivation + persistence
  score_persistence.py # AI/rule score persistence
  pipeline_helpers.py   # small pipeline step helpers to keep orchestration lean
  db/
    init_db.py          # schema initialization
    upgrade_db.py       # schema upgrades
scripts/
  run_daily_capture.py  # compatibility wrapper to scripts/pipeline/run_daily_capture.py
  generate_report.py    # compatibility wrapper to scripts/pipeline/generate_report.py
  init_db.py            # compatibility wrapper to scripts/admin/init_db.py
  upgrade_db.py         # compatibility wrapper to scripts/admin/upgrade_db.py
  send_test_email.py    # send one sample GO email
  pipeline/             # ingestion/reporting/sync entrypoints
  admin/                # database/admin helpers
  workflow/             # workflow transition helpers
  analysis/             # exploratory analysis helpers
  knowledge/            # knowledge derivation helpers
tests/                  # test / debug scripts
docs/                   # architecture notes
knowledges/             # rules, resumes, company knowledge, financial summaries
downloads/              # fetched opportunity files and generated docs
outputs/reports/        # daily markdown + xlsx reports
knowledges/rules_config.json  # editable business rules for hard filtering
```

## Rules config

Business-rule filters live in:

```text
knowledges/rules_config.json
```

That file controls things like:
- NAICS allowlist
- preferred set-asides
- include/exclude keywords
- preferred agencies
- rule scoring thresholds

## Common commands

```bash
./venv/bin/python -m pip install -r requirements-dev.txt
./venv/bin/python scripts/init_db.py
./venv/bin/python scripts/upgrade_db.py
./venv/bin/python scripts/run_daily_capture.py
./venv/bin/python scripts/generate_report.py
./venv/bin/python scripts/email/send_test_email.py
./venv/bin/python scripts/analysis/validate_docx_stages.py
./venv/bin/python -m pytest
```

If your environment is named `.venv` instead of `venv` (or vice versa), use the included launcher:

```bash
bash ./run_daily_capture.sh
```

It automatically falls back across `.venv`, `venv`, `python3`, and `python`.

## Scheduling

For macOS `launchd`, a ready-to-edit template is included:

```bash
techfocus-bd-system/launchd.techfocus.daily-capture.plist
```

Default schedule: daily at `06:00`.

Typical install steps:

```bash
mkdir -p ~/Library/LaunchAgents
cp ./launchd.techfocus.daily-capture.plist ~/Library/LaunchAgents/local.techfocus.daily-capture.plist
launchctl unload ~/Library/LaunchAgents/local.techfocus.daily-capture.plist 2>/dev/null || true
launchctl load ~/Library/LaunchAgents/local.techfocus.daily-capture.plist
launchctl start local.techfocus.daily-capture
```

Logs will be written to:

```text
logs/launchd-daily-capture.out.log
logs/launchd-daily-capture.err.log
```

## Testing

This repo now treats `tests/unit/` as the automated pytest suite.

The `tests/manual/` files are manual/debug scripts for live API exploration and should not be treated as stable regression tests.

Recommended workflow:

```bash
./venv/bin/python -m pip install -r requirements-dev.txt
./venv/bin/python -m pytest
```

## Environment and local development

- Copy `.env.example` to `.env` and fill in API keys.
- AI generation/scoring now supports provider switching via `AI_PROVIDER`:
  - `gemini` (default) uses `GEMINI_API_KEY`
  - `openai` uses `OPENAI_API_KEY`
- `GEMINI_MODEL` and `OPENAI_MODEL` can be overridden independently without removing the other provider.
- Optional sidecar drafting mode is available via `DOC_GEN_MODE=session_writeback`.
  - Default `DOC_GEN_MODE=provider` leaves the main pipeline unchanged.
  - `session_writeback` lets you provide hand-authored / session-authored docs from `SESSION_WRITEBACK_DIR` without changing the default provider flow.
- Local Postgres defaults are documented in `docker-compose.yml` and `docs/DEVELOPMENT.md`.
- Prefer `tests/manual/` only for intentional live-provider checks.
- Runtime configuration is centralized in `app/config.py`.
- See `scripts/README.md` for script categories and `knowledges/README.md` for knowledge-directory conventions.

## Google Sheets sync

This repo can sync the opportunities table to Google Sheets after each daily capture run.

Required environment variables:

```bash
GOOGLE_SERVICE_ACCOUNT_FILE=/absolute/path/to/service-account.json
GOOGLE_SHEETS_SPREADSHEET_ID=your_spreadsheet_id
```

Manual sync:

```bash
./venv/bin/python scripts/integrations/sync_google_sheet.py
```

Current default sheet tabs:

```text
Opportunities
GO Pipeline
```
