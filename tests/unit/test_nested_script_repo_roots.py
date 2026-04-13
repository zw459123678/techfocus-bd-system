from pathlib import Path


EXPECTED_PATTERNS = {
    'scripts/pipeline/run_daily_capture.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/backfill/backfill_agency.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/backfill/backfill_naics.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/backfill/backfill_inactive_date.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/backfill/backfill_naics_set_aside.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/backfill/backfill_via_search.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/backfill/reclassify_go_types.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/knowledge/index_resumes.py': 'os.path.dirname(os.path.dirname(os.path.dirname(__file__)))',
    'scripts/docx/docx_render_from_json.py': 'Path(__file__).resolve().parents[2]',
    'scripts/docx/build_docx_payload_from_opportunity.py': 'Path(__file__).resolve().parents[2]',
    'scripts/email/send_custom_docx_email.py': 'Path(__file__).resolve().parents[2]',
    'scripts/email/send_two_docx_email.py': 'Path(__file__).resolve().parents[2]',
}


def test_nested_scripts_compute_repo_root_from_repo_not_scripts_subdir():
    for path, expected in EXPECTED_PATTERNS.items():
        content = Path(path).read_text(encoding='utf-8')
        assert expected in content, f'{path} does not compute REPO_ROOT from the repo root'
