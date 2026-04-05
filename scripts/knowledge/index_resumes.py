import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.knowledge.resume_indexer import run_indexing


if __name__ == '__main__':
    result = run_indexing()
    print(f"Indexed {result['staff_count']} staff profiles")
