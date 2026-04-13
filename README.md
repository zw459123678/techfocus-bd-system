# TechFocus BD System

## Layout

```text
app/
  pipeline/            # ingestion orchestration, runtime helpers, text helpers
  opportunity/         # opportunity normalization, scoring, persistence models
  rules/               # rule parsing, rule scoring, classification logic
  workflow/            # submission packaging, workflow state, outcome helpers
  proposals/           # proposal/docx/package assembly helpers
  db/                  # schema initialization, upgrades, and shared DB connection helpers
  reporting/           # markdown/xlsx report generation and digest builders
  integrations/        # SAM fetchers, email, and Google Sheets sync
scripts/
  pipeline/            # ingestion/reporting/sync entrypoints
  admin/               # database/admin helpers
  workflow/            # workflow transition helpers
  analysis/            # exploratory analysis helpers
  knowledge/           # knowledge derivation helpers
  backfill/            # historical repair/reprocessing helpers
  docx/                # docx reconstruction/render helpers
  email/               # manual email/document send helpers
  integrations/        # external integration helpers
tests/
  unit/                # automated pytest suite
  live/                # manual/live probe scripts
docs/                  # architecture notes
knowledge_base/        # rules, resumes, company knowledge, and reusable data assets
downloads/             # fetched opportunity files and related source artifacts
outputs/               # generated reports, proposals, submissions, validation output
tmp/                   # scratch / temporary repo-local artifacts
```

## Current architecture notes

- The app layer has been reorganized into focused subpackages (`pipeline`, `opportunity`, `rules`, `workflow`, `proposals`), and proposal content generators now live under `app/proposals/generators/`.
- Operator scripts are now categorized under `scripts/` by purpose rather than collecting all utilities at the repo root.
- Top-level compatibility entrypoints have been removed; routine work should use the categorized module paths directly.
- Temporary/debug artifacts should go under `tmp/` instead of the repository root.
- `downloads/` at the repository root is the canonical runtime artifact location. Legacy local copies under `app/downloads/` are ignored and should not be used.

## Rules config

Business-rule filters live in:

```text
knowledge_base/rules_config.json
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
./venv/bin/python -m scripts.admin.init_db
./venv/bin/python -m scripts.admin.upgrade_db
./venv/bin/python -m scripts.admin.bootstrap_runtime
./venv/bin/python -m scripts.admin.check_config
./venv/bin/python -m scripts.admin.inspect_recent_runs --limit 5
./venv/bin/python -m scripts.pipeline.run_daily_capture
./venv/bin/python -m scripts.pipeline.generate_report
./venv/bin/python -m scripts.email.send_test_email
./venv/bin/python -m scripts.analysis.validate_docx_stages
./venv/bin/python -m pytest -q tests/unit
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

The `tests/live/` files are manual/debug probe scripts for live API exploration and should not be treated as stable regression tests.

Recommended workflow:

```bash
./venv/bin/python -m pip install -r requirements-dev.txt
./venv/bin/python -m pytest -q tests/unit
```

## Environment and local development

- Copy `.env.example` to `.env` and fill in API keys.
- AI generation/scoring now supports provider switching via `AI_PROVIDER`:
  - `gemini` (default) uses `GEMINI_API_KEY`
  - `claude` uses `CLAUDE_API_KEY`
  - `openai` uses `OPENAI_API_KEY`
- `GEMINI_MODEL`, `CLAUDE_MODEL`, and `OPENAI_MODEL` can be overridden independently without removing the other provider.
- Optional sidecar drafting mode is available via `DOC_GEN_MODE=session_writeback`.
  - Default `DOC_GEN_MODE=provider` leaves the main pipeline unchanged.
  - `session_writeback` lets you provide hand-authored / session-authored docs from `SESSION_WRITEBACK_DIR` without changing the default provider flow.
- Local Postgres defaults are documented in `docker-compose.yml` and `docs/DEVELOPMENT.md`.
- Prefer `tests/live/` only for intentional live-provider checks.
- Runtime configuration is centralized in `app/common/config.py`.
- Use `./venv/bin/python -m scripts.admin.bootstrap_runtime` to create empty runtime directories and `./venv/bin/python -m scripts.admin.clean_runtime` to reset them safely.
- Use `./venv/bin/python -m scripts.admin.check_config` before live runs to validate provider and integration settings.
- Shared DB access now lives under `app/db/connection.py` so reporting/integrations do not depend on pipeline internals.
- Proposal/doc input normalization is centralized in `app/proposals/proposal_input.py` and reused by both the main pipeline and session writeback.
- Proposal generation has two distinct paths:
  - Maintained path: `app/proposals/doc_generation.py` + `app/pipeline/package_generation.py` + `app/proposals/proposal_docx.py`
  - Standalone utility: `scripts/docx/docx_render_from_json.py` for manual JSON-to-DOCX reconstruction only
- The maintained proposal flow is not a single fixed DOCX-template render. It generates/merges named draft docs first, assembles a submission package, then renders the final proposal DOCX from the package type and section manifest.
- `DOC_GEN_MODE=session_writeback` is the JSON-driven sidecar mode used by the maintained flow. In that mode, a writeback JSON file supplies the draft docs that later become package artifacts and proposal DOCX output.
- See `docs/REPO_MAP.md` for the current repository map and main call chains.
- See `scripts/README.md` for script categories and `knowledge_base/README.md` for knowledge-directory conventions.
- See `docs/RUNBOOK.md` for first-run setup, runtime cleanup, and common operator recovery steps.
- See `CONTRIBUTING.md` for maintained entrypoints, regression expectations, and repo conventions.

## Google Sheets sync

This repo can sync the opportunities table to Google Sheets after each daily capture run.

Required environment variables:

```bash
GOOGLE_SERVICE_ACCOUNT_FILE=/absolute/path/to/service-account.json
GOOGLE_SHEETS_SPREADSHEET_ID=your_spreadsheet_id
```

Manual sync:

```bash
./venv/bin/python -m scripts.integrations.sync_google_sheet
```

Current default sheet tabs:

```text
sam机会筛选
所有go
所有机会
```

See `docs/GO_VISIBILITY_RULES.md` for the shared email + daily-sheet GO visibility policy.
See `docs/GO_OPERATOR_CHEATSHEET.md` for the short operator-facing summary.

## Secrets and local-only files

- Copy `.env.example` to `.env`; do not commit populated `.env` files.
- Keep Google service-account JSON files under a local-only path such as `secrets/`, then point `GOOGLE_SERVICE_ACCOUNT_FILE` at that absolute path.
- `tests/live/` scripts hit live external services and may require real credentials; prefer `tests/unit/` for routine validation.
