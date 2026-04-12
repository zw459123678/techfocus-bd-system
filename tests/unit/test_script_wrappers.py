from pathlib import Path


WRAPPERS = {
    'scripts/run_daily_capture.py': 'scripts.pipeline.run_daily_capture',
    'scripts/generate_report.py': 'scripts.pipeline.generate_report',
    'scripts/init_db.py': 'scripts.admin.init_db',
    'scripts/upgrade_db.py': 'scripts.admin.upgrade_db',
}


def test_wrapper_scripts_point_to_grouped_modules():
    for path, expected in WRAPPERS.items():
        content = Path(path).read_text(encoding='utf-8').strip()
        assert expected in content
