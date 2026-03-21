import os
from dataclasses import dataclass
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


@dataclass(frozen=True)
class DatabaseSettings:
    host: str = os.getenv('POSTGRES_HOST', 'localhost')
    port: str = os.getenv('POSTGRES_PORT', '5432')
    dbname: str = os.getenv('POSTGRES_DB', 'sam_opportunities')
    user: str = os.getenv('POSTGRES_USER', 'techfocus')
    password: str = os.getenv('POSTGRES_PASSWORD', 'techfocus_pass')


@dataclass(frozen=True)
class EmailSettings:
    resend_api_key: str = os.getenv('RESEND_API_KEY', '').strip('"')
    auto_email_go: bool = _get_bool('AUTO_EMAIL_GO', True)
    to_email: str = os.getenv('TO_EMAIL', 'maidong1024@gmail.com')
    from_email: str = os.getenv('FROM_EMAIL', 'SAM.gov Capture <onboarding@resend.dev>')


@dataclass(frozen=True)
class AISettings:
    gemini_api_key: str = os.getenv('GEMINI_API_KEY', '').strip('"')


@dataclass(frozen=True)
class PipelineSettings:
    max_workers: int = _get_int('PIPELINE_MAX_WORKERS', 5)
    downloads_dir: str = str(REPO_ROOT / 'downloads')


DB = DatabaseSettings()
EMAIL = EmailSettings()
AI = AISettings()
PIPELINE = PipelineSettings()

# Compatibility exports
POSTGRES_HOST = DB.host
POSTGRES_PORT = DB.port
POSTGRES_DB = DB.dbname
POSTGRES_USER = DB.user
POSTGRES_PASSWORD = DB.password
GEMINI_API_KEY = AI.gemini_api_key
RESEND_API_KEY = EMAIL.resend_api_key
AUTO_EMAIL_GO = EMAIL.auto_email_go
PIPELINE_MAX_WORKERS = PIPELINE.max_workers
TO_EMAIL = EMAIL.to_email
FROM_EMAIL = EMAIL.from_email
DOWNLOADS_DIR = PIPELINE.downloads_dir
