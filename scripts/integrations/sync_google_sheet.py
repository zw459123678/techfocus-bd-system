import os
import runpy
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

if __name__ == '__main__':
    runpy.run_module('app.integrations.google_sheets_sync', run_name='__main__')
