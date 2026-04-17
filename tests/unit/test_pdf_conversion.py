import subprocess
from pathlib import Path

from app.proposals import pdf_conversion


def test_convert_docx_to_pdf_preserves_existing_pdf_when_conversion_fails(tmp_path, monkeypatch):
    docx = tmp_path / "proposal.docx"
    pdf = tmp_path / "proposal.pdf"
    docx.write_text("docx", encoding="utf-8")
    pdf.write_text("existing pdf", encoding="utf-8")

    monkeypatch.setattr(pdf_conversion, "_resolve_soffice_binary", lambda: "/bin/soffice")

    def fail_run(*_args, **_kwargs):
        raise subprocess.CalledProcessError(returncode=1, cmd="soffice")

    monkeypatch.setattr(pdf_conversion.subprocess, "run", fail_run)

    result = pdf_conversion.convert_docx_to_pdf(str(docx))

    assert result is None
    assert pdf.read_text(encoding="utf-8") == "existing pdf"


def test_convert_docx_to_pdf_replaces_target_only_after_success(tmp_path, monkeypatch):
    docx = tmp_path / "proposal.docx"
    pdf = tmp_path / "proposal.pdf"
    docx.write_text("docx", encoding="utf-8")
    pdf.write_text("old pdf", encoding="utf-8")

    monkeypatch.setattr(pdf_conversion, "_resolve_soffice_binary", lambda: "/bin/soffice")

    def fake_run(cmd, **_kwargs):
        out_dir = Path(cmd[cmd.index("--outdir") + 1])
        (out_dir / "proposal.pdf").write_text("new pdf", encoding="utf-8")

    monkeypatch.setattr(pdf_conversion.subprocess, "run", fake_run)

    result = pdf_conversion.convert_docx_to_pdf(str(docx))

    assert result == str(pdf)
    assert pdf.read_text(encoding="utf-8") == "new pdf"
