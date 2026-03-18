import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.db.upgrade_db import upgrade_db


if __name__ == "__main__":
    upgrade_db()
