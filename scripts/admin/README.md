# Admin Scripts

Database setup, runtime bootstrap/cleanup, and maintenance helpers.

Examples:
- `init_db.py`
- `upgrade_db.py`
- `bootstrap_runtime.py`
- `clean_runtime.py` defaults to dry-run; pass `--force` to delete generated runtime artifacts
- `check_config.py`
- `inspect_recent_runs.py`

Shared DB helper code lives in `scripts/_operator_db.py`.
