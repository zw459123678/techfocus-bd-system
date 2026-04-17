from pathlib import Path
from types import SimpleNamespace

from app.common import runtime_admin


def _sample_paths(tmp_path: Path):
    return {
        "downloads_dir": tmp_path / "downloads",
        "downloads_runs_dir": tmp_path / "downloads" / "runs",
        "outputs_dir": tmp_path / "outputs",
        "reports_dir": tmp_path / "outputs" / "reports",
        "reports_runs_dir": tmp_path / "outputs" / "reports" / "runs",
        "proposals_dir": tmp_path / "outputs" / "proposals",
        "submissions_dir": tmp_path / "outputs" / "submissions",
        "validation_runs_dir": tmp_path / "outputs" / "validation_runs",
        "logs_dir": tmp_path / "logs",
        "tmp_dir": tmp_path / "tmp",
        "session_writeback_dir": tmp_path / "session_writeback",
    }


def test_bootstrap_runtime_dirs_creates_expected_directories(tmp_path, monkeypatch):
    monkeypatch.setattr(
        runtime_admin,
        "AI",
        SimpleNamespace(
            provider="gemini",
            gemini_api_key="key",
            claude_api_key="",
            openai_api_key="",
            session_writeback_dir=str(tmp_path / "session_writeback"),
        ),
    )
    created = runtime_admin.bootstrap_runtime_dirs(_sample_paths(tmp_path))
    assert (tmp_path / "downloads").is_dir()
    assert (tmp_path / "outputs" / "reports" / "runs").is_dir()
    assert (tmp_path / "session_writeback").is_dir()
    assert created


def test_cleanup_runtime_dirs_removes_runtime_contents_and_recreates_roots(tmp_path, monkeypatch):
    monkeypatch.setattr(
        runtime_admin,
        "AI",
        SimpleNamespace(
            provider="gemini",
            gemini_api_key="key",
            claude_api_key="",
            openai_api_key="",
            session_writeback_dir=str(tmp_path / "session_writeback"),
        ),
    )
    paths = _sample_paths(tmp_path)
    runtime_admin.bootstrap_runtime_dirs(paths)
    (paths["downloads_dir"] / "stale.pdf").write_text("x", encoding="utf-8")
    (paths["outputs_dir"] / "artifact.txt").write_text("y", encoding="utf-8")

    cleaned = runtime_admin.cleanup_runtime_dirs(paths, dry_run=False, force=True)

    assert paths["downloads_dir"].is_dir()
    assert paths["outputs_dir"].is_dir()
    assert not (paths["downloads_dir"] / "stale.pdf").exists()
    assert not (paths["outputs_dir"] / "artifact.txt").exists()
    assert cleaned


def test_cleanup_runtime_dirs_honors_dry_run(tmp_path):
    paths = _sample_paths(tmp_path)
    runtime_admin.bootstrap_runtime_dirs(paths)
    (paths["tmp_dir"] / "keep.txt").write_text("value", encoding="utf-8")

    cleaned = runtime_admin.cleanup_runtime_dirs(paths, dry_run=True)

    assert (paths["tmp_dir"] / "keep.txt").exists()
    assert cleaned


def test_cleanup_runtime_dirs_requires_force_for_delete(tmp_path):
    paths = _sample_paths(tmp_path)
    runtime_admin.bootstrap_runtime_dirs(paths)

    try:
        runtime_admin.cleanup_runtime_dirs(paths, dry_run=False)
    except RuntimeError as exc:
        assert "force=True" in str(exc)
    else:
        raise AssertionError("cleanup_runtime_dirs should require force=True when dry_run=False")


def test_validate_runtime_configuration_flags_provider_and_google_sheets_issues(monkeypatch, tmp_path):
    monkeypatch.setattr(
        runtime_admin,
        "AI",
        SimpleNamespace(
            provider="claude",
            openai_api_key="",
            gemini_api_key="",
            claude_api_key="",
            session_writeback_dir=str(tmp_path / "session_writeback"),
        ),
    )
    monkeypatch.setattr(runtime_admin, "EMAIL", SimpleNamespace(auto_email_go=True, resend_api_key=""))
    monkeypatch.setattr(
        runtime_admin,
        "GOOGLE_SHEETS",
        SimpleNamespace(service_account_file="service.json", spreadsheet_id=""),
    )

    checks = runtime_admin.validate_runtime_configuration(_sample_paths(tmp_path))
    summary = runtime_admin.summarize_check_results(checks)

    assert summary["error"] >= 2
    assert summary["warning"] >= 1
