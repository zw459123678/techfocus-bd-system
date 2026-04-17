import os
from datetime import datetime

from app.common.config import PIPELINE
from app.rules.rule_engine import get_core_naics


HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/hal+json'
}
TARGET_NAICS = get_core_naics()
QUERY_BUNDLES = [
    ['artificial intelligence', 'data analytics', 'data engineering'],
    ['cloud', 'software development', 'systems integration'],
    ['cybersecurity', 'zero trust', 'vulnerability assessment'],
    ['digital modernization', 'platform engineering', 'devsecops'],
    ['systems engineering', 'mission support', 'mission software'],
    ['it support services', 'help desk', 'enterprise it'],
    ['network operations', 'infrastructure support', 'service desk'],
    ['grc', 'rmf', 'ato'],
    ['cmmc', 'c3pao', 'cyber compliance'],
    ['fedramp', 'security authorization', 'continuous monitoring'],
    ['penetration testing', 'isso', 'issm'],
    ['machine learning', 'predictive analytics', 'natural language processing'],
    ['data governance', 'data modernization', 'knowledge management'],
    ['data management', 'automation', 'business intelligence'],
    ['program management support', 'pmo support', 'technical writing'],
]
SET_ASIDE_VARIANTS = [
    ('all', None),
    ('wosb', 'WOSB'),
    ('8a', '8(a)'),
    ('small-business', 'small business'),
]
RESULTS_PER_QUERY = 100


def build_runtime_paths(repo_root: str = None):
    run_id = datetime.now().strftime('%Y-%m-%d_%H%M%S')
    downloads_dir = PIPELINE.downloads_dir
    reports_dir = PIPELINE.reports_dir
    return {
        'run_id': run_id,
        'downloads_dir': downloads_dir,
        'run_downloads_dir': os.path.join(downloads_dir, 'runs', run_id),
        'run_reports_dir': os.path.join(reports_dir, 'runs', run_id),
    }


def build_run_stats():
    return {
        'go_emails_sent': 0,
        'go_emails_skipped': 0,
        'go_candidates': 0,
        'new_goes': 0,
        'updated_goes': 0,
        'unchanged_goes': 0,
        'watches': 0,
        'no_gos': 0,
        'processing_errors': 0,
        'ai_request_count': 0,
        'ai_input_tokens': 0,
        'ai_output_tokens': 0,
        'ai_cache_creation_input_tokens': 0,
        'ai_cache_read_input_tokens': 0,
        'ai_total_tokens': 0,
    }
