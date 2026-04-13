from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, Iterable, List

from app.common.config import AI, DB, EMAIL, GOOGLE_SHEETS, PIPELINE, REPO_ROOT


def runtime_paths() -> Dict[str, Path]:
    outputs_dir = Path(PIPELINE.outputs_dir)
    reports_dir = Path(PIPELINE.reports_dir)
    return {
        "downloads_dir": Path(PIPELINE.downloads_dir),
        "downloads_runs_dir": Path(PIPELINE.downloads_dir) / "runs",
        "outputs_dir": outputs_dir,
        "reports_dir": reports_dir,
        "reports_runs_dir": reports_dir / "runs",
        "proposals_dir": outputs_dir / "proposals",
        "submissions_dir": outputs_dir / "submissions",
        "validation_runs_dir": outputs_dir / "validation_runs",
        "logs_dir": REPO_ROOT / "logs",
        "tmp_dir": REPO_ROOT / "tmp",
        "session_writeback_dir": Path(AI.session_writeback_dir),
    }


def bootstrap_runtime_dirs(paths: Dict[str, Path] | None = None) -> List[Path]:
    paths = paths or runtime_paths()
    created: List[Path] = []
    for key in [
        "downloads_dir",
        "downloads_runs_dir",
        "outputs_dir",
        "reports_dir",
        "reports_runs_dir",
        "proposals_dir",
        "submissions_dir",
        "validation_runs_dir",
        "logs_dir",
        "tmp_dir",
    ]:
        path = paths[key]
        path.mkdir(parents=True, exist_ok=True)
        created.append(path)

    if AI.doc_gen_mode == "session_writeback":
        writeback_dir = paths["session_writeback_dir"]
        writeback_dir.mkdir(parents=True, exist_ok=True)
        created.append(writeback_dir)

    return created


def cleanup_runtime_dirs(
    paths: Dict[str, Path] | None = None,
    *,
    dry_run: bool = False,
    include_session_writeback: bool = False,
) -> List[Path]:
    paths = paths or runtime_paths()
    targets = [
        paths["downloads_dir"],
        paths["outputs_dir"],
        paths["logs_dir"],
        paths["tmp_dir"],
    ]
    if include_session_writeback:
        targets.append(paths["session_writeback_dir"])

    cleaned: List[Path] = []
    for path in _dedupe_top_level_paths(targets):
        if dry_run:
            cleaned.append(path)
            continue
        if path.exists():
            shutil.rmtree(path)
        cleaned.append(path)

    if not dry_run:
        bootstrap_runtime_dirs(paths)
    return cleaned


def validate_runtime_configuration(paths: Dict[str, Path] | None = None) -> List[Dict[str, str]]:
    paths = paths or runtime_paths()
    checks: List[Dict[str, str]] = []

    checks.append(_result("ok", f"AI provider: {AI.provider}"))
    if AI.provider not in {"gemini", "claude", "openai"}:
        checks.append(_result("error", f"Unsupported AI_PROVIDER={AI.provider!r}"))
    elif AI.provider == "gemini" and not AI.gemini_api_key:
        checks.append(_result("error", "GEMINI_API_KEY is required when AI_PROVIDER=gemini"))
    elif AI.provider == "claude" and not getattr(AI, "claude_api_key", ""):
        checks.append(_result("error", "CLAUDE_API_KEY is required when AI_PROVIDER=claude"))
    elif AI.provider == "openai" and not AI.openai_api_key:
        checks.append(_result("error", "OPENAI_API_KEY is required when AI_PROVIDER=openai"))

    if AI.doc_gen_mode not in {"provider", "session_writeback"}:
        checks.append(_result("error", f"Unsupported DOC_GEN_MODE={AI.doc_gen_mode!r}"))
    else:
        checks.append(_result("ok", f"Doc generation mode: {AI.doc_gen_mode}"))

    if AI.doc_gen_mode == "session_writeback":
        checks.append(_result("ok", f"Session writeback dir: {paths['session_writeback_dir']}"))

    if EMAIL.auto_email_go and not EMAIL.resend_api_key:
        checks.append(_result("warning", "AUTO_EMAIL_GO is enabled but RESEND_API_KEY is missing"))
    else:
        checks.append(_result("ok", f"AUTO_EMAIL_GO={EMAIL.auto_email_go}"))

    if not _paired(GOOGLE_SHEETS.service_account_file, GOOGLE_SHEETS.spreadsheet_id):
        checks.append(_result("error", "GOOGLE_SERVICE_ACCOUNT_FILE and GOOGLE_SHEETS_SPREADSHEET_ID must be set together"))
    elif GOOGLE_SHEETS.service_account_file:
        checks.append(_result("ok", "Google Sheets sync configured"))
    else:
        checks.append(_result("warning", "Google Sheets sync is not configured"))

    checks.append(_result("ok", f"POSTGRES_HOST={DB.host} POSTGRES_DB={DB.dbname}"))
    checks.append(_result("ok", f"PIPELINE_MAX_WORKERS={PIPELINE.max_workers}"))

    for key, path in paths.items():
        checks.append(_result("ok", f"{key}={path}"))

    return checks


def summarize_check_results(checks: Iterable[Dict[str, str]]) -> Dict[str, int]:
    summary = {"ok": 0, "warning": 0, "error": 0}
    for check in checks:
        summary[check["level"]] += 1
    return summary


def _paired(left: str, right: str) -> bool:
    return (bool(left) and bool(right)) or (not left and not right)


def _result(level: str, message: str) -> Dict[str, str]:
    return {"level": level, "message": message}


def _dedupe_top_level_paths(paths: Iterable[Path]) -> List[Path]:
    ordered = sorted({path.resolve() for path in paths}, key=lambda path: len(path.parts))
    selected: List[Path] = []
    for path in ordered:
        if any(_is_relative_to(path, existing) for existing in selected):
            continue
        selected.append(path)
    return selected


def _is_relative_to(path: Path, other: Path) -> bool:
    try:
        path.relative_to(other)
        return True
    except ValueError:
        return False
