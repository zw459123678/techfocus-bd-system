from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


def _resolve_soffice_binary() -> Optional[str]:
    for candidate in (
        os.environ.get("SOFFICE_BIN", "").strip(),
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        "/opt/homebrew/bin/soffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def convert_docx_to_pdf(docx_path: str) -> Optional[str]:
    source = Path(docx_path)
    if not source.exists():
        return None

    soffice_bin = _resolve_soffice_binary()
    if not soffice_bin:
        return None

    target = source.parent / f"{source.stem}.pdf"
    with tempfile.TemporaryDirectory(prefix="proposal-pdf-") as tmp_dir:
        tmp_pdf = Path(tmp_dir) / target.name
        cmd = [
            soffice_bin,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            tmp_dir,
            str(source),
        ]
        try:
            subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
                text=True,
            )
        except subprocess.CalledProcessError:
            return None
        if not tmp_pdf.exists():
            return None
        os.replace(tmp_pdf, target)
    return str(target) if target.exists() else None
