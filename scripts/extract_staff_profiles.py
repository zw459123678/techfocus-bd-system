import os
import sys

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts._entrypoint import run


if __name__ == "__main__":
    run("scripts.knowledge.extract_staff_profiles")
