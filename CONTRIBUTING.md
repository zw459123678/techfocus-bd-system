# Contributing

## First run

```bash
./venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env
./venv/bin/python -m scripts.admin.bootstrap_runtime
./venv/bin/python -m scripts.admin.check_config
./venv/bin/python -m scripts.admin.init_db
./venv/bin/python -m scripts.admin.upgrade_db
```

## Maintained entrypoints

- daily capture: `./venv/bin/python -m scripts.pipeline.run_daily_capture`
- report generation: `./venv/bin/python -m scripts.pipeline.generate_report`
- Google Sheets sync: `./venv/bin/python -m scripts.integrations.sync_google_sheet`
- runtime bootstrap: `./venv/bin/python -m scripts.admin.bootstrap_runtime`
- runtime cleanup: `./venv/bin/python -m scripts.admin.clean_runtime`
- config validation: `./venv/bin/python -m scripts.admin.check_config`
- recent run inspection: `./venv/bin/python -m scripts.admin.inspect_recent_runs --limit 5`

## Test expectations

- routine regression suite: `./venv/bin/python -m pytest -q tests/unit`
- live probes live under `tests/live/` and are not part of the default regression suite
- prefer module-style script invocation (`python -m scripts...`) instead of direct path execution

## Repo conventions

- keep generated artifacts under `downloads/`, `outputs/`, `logs/`, or `tmp/`
- keep reusable crawler and proposal assets under `knowledge_base/`
- do not reintroduce compatibility wrappers at repo root unless there is a strong migration need
- prefer adding unit coverage when changing pipeline orchestration, reporting, or operator scripts

## Before opening a change

```bash
./venv/bin/python -m scripts.admin.check_config
./venv/bin/python -m pytest -q tests/unit
```

For operator-oriented changes, also review `/Users/zengle/.openclaw/workspace/techfocus-bd-system/docs/RUNBOOK.md`.
