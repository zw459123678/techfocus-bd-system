# Development Notes

## Local setup

```bash
python3 -m venv venv
./venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env
```

## Database

You can run Postgres locally with Docker Compose:

```bash
docker compose up -d db
```

Default local settings are aligned with `.env.example` and `docker-compose.yml`.
Core runtime settings are centralized in `app/config.py`.

## Tests

Automated regression tests:

```bash
./venv/bin/python -m pytest
```

Manual live probes:

```bash
./venv/bin/python tests/manual/test_sam.py
./venv/bin/python tests/manual/test_api.py
./venv/bin/python tests/manual/test_gemini.py
```

Operator helper scripts are now grouped under `scripts/pipeline/`, `scripts/admin/`, `scripts/workflow/`, `scripts/analysis/`, and `scripts/knowledge/`, with top-level wrappers preserved for convenience.

## Repo hygiene

Generated downloads, reports, env files, and virtual environments are intentionally ignored by git.
