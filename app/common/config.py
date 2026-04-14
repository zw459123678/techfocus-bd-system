import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


REPO_ROOT = Path(__file__).resolve().parents[2]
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
    host: str = os.getenv('POSTGRES_HOST', '127.0.0.1')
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
    provider: str = os.getenv('AI_PROVIDER', 'gemini').strip('"').lower()
    gemini_api_key: str = os.getenv('GEMINI_API_KEY', '').strip('"')
    gemini_model: str = os.getenv('GEMINI_MODEL', 'gemini-2.5-pro').strip('"')
    claude_api_key: str = os.getenv('CLAUDE_API_KEY', '').strip('"')
    claude_model: str = os.getenv('CLAUDE_MODEL', 'claude-sonnet-4-20250514').strip('"')
    claude_base_url: str = os.getenv('CLAUDE_BASE_URL', 'https://api.anthropic.com/v1').strip('"')
    openai_api_key: str = os.getenv('OPENAI_API_KEY', '').strip('"')
    openai_model: str = os.getenv('OPENAI_MODEL', 'gpt-5.4').strip('"')
    openai_base_url: str = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1').strip('"')
    session_writeback_dir: str = os.getenv('SESSION_WRITEBACK_DIR', str(REPO_ROOT / 'tmp_session_writeback')).strip('"')


@dataclass(frozen=True)
class PipelineSettings:
    max_workers: int = _get_int('PIPELINE_MAX_WORKERS', 5)
    downloads_dir: str = os.getenv('DOWNLOADS_DIR', str(REPO_ROOT / 'downloads')).strip('"')
    outputs_dir: str = os.getenv('OUTPUTS_DIR', str(REPO_ROOT / 'outputs')).strip('"')
    reports_dir: str = os.getenv('REPORTS_DIR', str(REPO_ROOT / 'outputs' / 'reports')).strip('"')


@dataclass(frozen=True)
class StorageSettings:
    proposal_storage_enabled: bool = _get_bool('PROPOSAL_STORAGE_ENABLED', True)
    proposal_storage_provider: str = os.getenv('PROPOSAL_STORAGE_PROVIDER', 'local').strip('"').lower()
    proposal_storage_local_dir: str = os.getenv(
        'PROPOSAL_STORAGE_LOCAL_DIR',
        str(REPO_ROOT / 'outputs' / 'storage' / 'proposals'),
    ).strip('"')
    proposal_storage_drive_folder_id: str = os.getenv('PROPOSAL_STORAGE_DRIVE_FOLDER_ID', '').strip('"')
    proposal_storage_oss_access_key_id: str = os.getenv('PROPOSAL_STORAGE_OSS_ACCESS_KEY_ID', '').strip('"')
    proposal_storage_oss_access_key_secret: str = os.getenv('PROPOSAL_STORAGE_OSS_ACCESS_KEY_SECRET', '').strip('"')
    proposal_storage_oss_bucket: str = os.getenv('PROPOSAL_STORAGE_OSS_BUCKET', '').strip('"')
    proposal_storage_oss_endpoint: str = os.getenv('PROPOSAL_STORAGE_OSS_ENDPOINT', '').strip('"')
    proposal_storage_oss_prefix: str = os.getenv('PROPOSAL_STORAGE_OSS_PREFIX', 'proposals').strip('"')
    proposal_storage_oss_public_base_url: str = os.getenv('PROPOSAL_STORAGE_OSS_PUBLIC_BASE_URL', '').strip('"')


@dataclass(frozen=True)
class GoogleSheetsSettings:
    service_account_file: str = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE', '').strip('"')
    spreadsheet_id: str = os.getenv('GOOGLE_SHEETS_SPREADSHEET_ID', '').strip('"')


DB = DatabaseSettings()
EMAIL = EmailSettings()
AI = AISettings()
PIPELINE = PipelineSettings()
STORAGE = StorageSettings()
GOOGLE_SHEETS = GoogleSheetsSettings()

# Compatibility exports
POSTGRES_HOST = DB.host
POSTGRES_PORT = DB.port
POSTGRES_DB = DB.dbname
POSTGRES_USER = DB.user
POSTGRES_PASSWORD = DB.password
AI_PROVIDER = AI.provider
GEMINI_API_KEY = AI.gemini_api_key
GEMINI_MODEL = AI.gemini_model
CLAUDE_API_KEY = AI.claude_api_key
CLAUDE_MODEL = AI.claude_model
CLAUDE_BASE_URL = AI.claude_base_url
OPENAI_API_KEY = AI.openai_api_key
OPENAI_MODEL = AI.openai_model
OPENAI_BASE_URL = AI.openai_base_url
SESSION_WRITEBACK_DIR = AI.session_writeback_dir
RESEND_API_KEY = EMAIL.resend_api_key
AUTO_EMAIL_GO = EMAIL.auto_email_go
PIPELINE_MAX_WORKERS = PIPELINE.max_workers
TO_EMAIL = EMAIL.to_email
FROM_EMAIL = EMAIL.from_email
DOWNLOADS_DIR = PIPELINE.downloads_dir
OUTPUTS_DIR = PIPELINE.outputs_dir
REPORTS_DIR = PIPELINE.reports_dir
PROPOSAL_STORAGE_ENABLED = STORAGE.proposal_storage_enabled
PROPOSAL_STORAGE_PROVIDER = STORAGE.proposal_storage_provider
PROPOSAL_STORAGE_LOCAL_DIR = STORAGE.proposal_storage_local_dir
PROPOSAL_STORAGE_DRIVE_FOLDER_ID = STORAGE.proposal_storage_drive_folder_id
PROPOSAL_STORAGE_OSS_ACCESS_KEY_ID = STORAGE.proposal_storage_oss_access_key_id
PROPOSAL_STORAGE_OSS_ACCESS_KEY_SECRET = STORAGE.proposal_storage_oss_access_key_secret
PROPOSAL_STORAGE_OSS_BUCKET = STORAGE.proposal_storage_oss_bucket
PROPOSAL_STORAGE_OSS_ENDPOINT = STORAGE.proposal_storage_oss_endpoint
PROPOSAL_STORAGE_OSS_PREFIX = STORAGE.proposal_storage_oss_prefix
PROPOSAL_STORAGE_OSS_PUBLIC_BASE_URL = STORAGE.proposal_storage_oss_public_base_url
GOOGLE_SERVICE_ACCOUNT_FILE = GOOGLE_SHEETS.service_account_file
GOOGLE_SHEETS_SPREADSHEET_ID = GOOGLE_SHEETS.spreadsheet_id
