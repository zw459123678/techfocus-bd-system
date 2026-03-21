from pathlib import Path


WRAPPERS = {
    'scripts/run_daily_capture.py': 'scripts.pipeline.run_daily_capture',
    'scripts/generate_report.py': 'scripts.pipeline.generate_report',
    'scripts/init_db.py': 'scripts.admin.init_db',
    'scripts/upgrade_db.py': 'scripts.admin.upgrade_db',
    'scripts/log_outcome.py': 'scripts.workflow.log_outcome',
    'scripts/mark_reviewed.py': 'scripts.workflow.mark_reviewed',
    'scripts/extract_staff_profiles.py': 'scripts.knowledge.extract_staff_profiles',
    'scripts/score_with_ai.py': 'scripts.analysis.score_with_ai',
}


def test_wrapper_scripts_point_to_grouped_modules():
    for path, expected in WRAPPERS.items():
        content = Path(path).read_text(encoding='utf-8').strip()
        assert expected in content
