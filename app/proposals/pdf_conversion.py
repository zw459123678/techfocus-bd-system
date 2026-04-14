from __future__ import annotations

import os
import shutil
import subprocess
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

    out_dir = source.parent
    target = out_dir / f"{source.stem}.pdf"
    if target.exists():
        target.unlink()

    cmd = [
        soffice_bin,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(out_dir),
        str(source),
    ]
    subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
        text=True,
    )
    return str(target) if target.exists() else None
