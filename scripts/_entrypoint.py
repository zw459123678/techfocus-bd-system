from __future__ import annotations

import os
import runpy
import sys

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)


def run(module_name: str) -> None:
    runpy.run_module(module_name, run_name="__main__")
