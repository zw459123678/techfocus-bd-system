# Live Probes

These scripts are manual, networked, or credentialed probes for live systems.

- They are intentionally outside the automated pytest suite.
- Run them directly with `./venv/bin/python tests/live/<probe_name>.py`.
- Expect real external calls, credentials, and mutable side effects.
