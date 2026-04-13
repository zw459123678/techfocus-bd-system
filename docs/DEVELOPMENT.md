# Development Notes

## Local setup

```bash
python3 -m venv venv
./venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env
```

## AI provider selection

The drafting/scoring pipeline supports switchable AI backends.

Example `.env` settings:

```bash
AI_PROVIDER=gemini
GEMINI_API_KEY=...
# or
AI_PROVIDER=claude
CLAUDE_API_KEY=...
CLAUDE_MODEL=claude-sonnet-4-20250514
# or
AI_PROVIDER=openai
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-5.4
```

Gemini support remains available; switching providers does not require removing Gemini config.

## Optional session writeback mode

A sidecar drafting mode is available when you want an interactive session to author docs and let the pipeline write them back later.

Example `.env` settings:

```bash
DOC_GEN_MODE=session_writeback
SESSION_WRITEBACK_DIR=/absolute/path/to/writeback/jsons
SESSION_WRITEBACK_STRICT=false
```

Behavior:
- `provider` (default): normal API-backed generation path
- `session_writeback`: pipeline merges docs from a matching JSON file in `SESSION_WRITEBACK_DIR`
- strict mode raises if the expected writeback file is missing

Helper scripts:

```bash
./venv/bin/python scripts/analysis/create_session_writeback_template.py path/to/opportunity.json
./venv/bin/python scripts/analysis/validate_session_writeback.py path/to/writeback.json
./venv/bin/python scripts/analysis/finalize_session_writeback.py path/to/opportunity.json
```

Recommended workflow:
1. `create_session_writeback_template.py` to prepare the context JSON
2. fill the `docs` object via an interactive session
3. `validate_session_writeback.py` to catch missing/empty payloads
4. `finalize_session_writeback.py` to generate package/docx/checklist/manifest

## Database

You can run Postgres locally with Docker Compose:

```bash
docker compose up -d db
```

Default local settings are aligned with `.env.example` and `docker-compose.yml`.
Core runtime settings are centralized in `app/common/config.py`.

## Runtime directories

Create empty runtime directories before the first run:

```bash
./venv/bin/python -m scripts.admin.bootstrap_runtime
```

Validate configuration before live runs:

```bash
./venv/bin/python -m scripts.admin.check_config
```

Inspect recent pipeline runs:

```bash
./venv/bin/python -m scripts.admin.inspect_recent_runs --limit 5
```

Reset generated runtime artifacts safely:

```bash
./venv/bin/python -m scripts.admin.clean_runtime
```

## Tests

Automated regression tests:

```bash
./venv/bin/python -m pytest -q tests/unit
./venv/bin/python -m scripts.analysis.validate_docx_stages
```

Manual live probes:

```bash
./venv/bin/python tests/live/probe_sam_search.py
./venv/bin/python tests/live/probe_sam_api_response.py
./venv/bin/python tests/live/probe_gemini_models.py
```

Operator helper scripts are now grouped under `scripts/pipeline/`, `scripts/admin/`, `scripts/workflow/`, `scripts/analysis/`, `scripts/knowledge/`, `scripts/backfill/`, `scripts/email/`, and `scripts/integrations/`.
Prefer module-style invocation (`python -m scripts...`) over direct file execution to avoid import-path drift.
See `docs/REPO_MAP.md` for the current repository map and common call chains.
See `docs/GO_VISIBILITY_RULES.md` for the shared GO email / daily-sheet visibility policy.
See `docs/RUNBOOK.md` for operator-facing setup, cleanup, and recovery steps.

## Repo hygiene

Generated downloads, reports, env files, and virtual environments are intentionally ignored by git.

## Secrets hygiene

- Do not put real API keys into tracked docs or committed fixtures.
- Keep `.env` local-only.
- Prefer storing Google service-account JSON under `secrets/` or another ignored local directory, then reference it with an absolute `GOOGLE_SERVICE_ACCOUNT_FILE` path.
