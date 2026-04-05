from __future__ import annotations

import runpy

from scripts._bootstrap import REPO_ROOT  # noqa: F401  Ensures repo root is on sys.path.


def run(module_name: str) -> None:
    runpy.run_module(module_name, run_name="__main__")
