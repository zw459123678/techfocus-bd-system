#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
elif [[ -x "$ROOT/venv/bin/python" ]]; then
  PYTHON="$ROOT/venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="$(command -v python3)"
elif command -v python >/dev/null 2>&1; then
  PYTHON="$(command -v python)"
else
  echo "No usable Python interpreter found (.venv, venv, python3, python)." >&2
  exit 1
fi

export PYTHONWARNINGS="ignore"

echo "[$(date '+%Y-%m-%d %H:%M:%S %z')] Starting daily capture"
echo "Working directory: $ROOT"
echo "Python: $PYTHON"

exec "$PYTHON" -m scripts.pipeline.run_daily_capture "$@"
