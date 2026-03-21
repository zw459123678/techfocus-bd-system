import os
from pathlib import Path

from dotenv import load_dotenv


REPO_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(REPO_ROOT / '.env')


def _get_bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default).lower()).strip().lower() in {'1', 'true', 'yes', 'on'}


def _get_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except Exception:
        return default


POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'localhost')
POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')
POSTGRES_DB = os.getenv('POSTGRES_DB', 'sam_opportunities')
POSTGRES_USER = os.getenv('POSTGRES_USER', 'techfocus')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'techfocus_pass')

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '').strip('"')
RESEND_API_KEY = os.getenv('RESEND_API_KEY', '').strip('"')
AUTO_EMAIL_GO = _get_bool('AUTO_EMAIL_GO', True)
PIPELINE_MAX_WORKERS = _get_int('PIPELINE_MAX_WORKERS', 5)
TO_EMAIL = os.getenv('TO_EMAIL', 'maidong1024@gmail.com')
FROM_EMAIL = os.getenv('FROM_EMAIL', 'SAM.gov Capture <onboarding@resend.dev>')
DOWNLOADS_DIR = str(REPO_ROOT / 'downloads')
