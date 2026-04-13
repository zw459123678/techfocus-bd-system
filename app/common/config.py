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
    doc_gen_mode: str = os.getenv('DOC_GEN_MODE', 'provider').strip('"').lower()
    session_writeback_dir: str = os.getenv('SESSION_WRITEBACK_DIR', str(REPO_ROOT / 'tmp_session_writeback')).strip('"')
    session_writeback_strict: bool = _get_bool('SESSION_WRITEBACK_STRICT', False)


@dataclass(frozen=True)
class PipelineSettings:
    max_workers: int = _get_int('PIPELINE_MAX_WORKERS', 5)
    downloads_dir: str = os.getenv('DOWNLOADS_DIR', str(REPO_ROOT / 'downloads')).strip('"')
    outputs_dir: str = os.getenv('OUTPUTS_DIR', str(REPO_ROOT / 'outputs')).strip('"')
    reports_dir: str = os.getenv('REPORTS_DIR', str(REPO_ROOT / 'outputs' / 'reports')).strip('"')


@dataclass(frozen=True)
class GoogleSheetsSettings:
    service_account_file: str = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE', '').strip('"')
    spreadsheet_id: str = os.getenv('GOOGLE_SHEETS_SPREADSHEET_ID', '').strip('"')


DB = DatabaseSettings()
EMAIL = EmailSettings()
AI = AISettings()
PIPELINE = PipelineSettings()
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
DOC_GEN_MODE = AI.doc_gen_mode
SESSION_WRITEBACK_DIR = AI.session_writeback_dir
SESSION_WRITEBACK_STRICT = AI.session_writeback_strict
RESEND_API_KEY = EMAIL.resend_api_key
AUTO_EMAIL_GO = EMAIL.auto_email_go
PIPELINE_MAX_WORKERS = PIPELINE.max_workers
TO_EMAIL = EMAIL.to_email
FROM_EMAIL = EMAIL.from_email
DOWNLOADS_DIR = PIPELINE.downloads_dir
OUTPUTS_DIR = PIPELINE.outputs_dir
REPORTS_DIR = PIPELINE.reports_dir
GOOGLE_SERVICE_ACCOUNT_FILE = GOOGLE_SHEETS.service_account_file
GOOGLE_SHEETS_SPREADSHEET_ID = GOOGLE_SHEETS.spreadsheet_id
