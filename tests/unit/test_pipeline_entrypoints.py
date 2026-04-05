from pathlib import Path


ENTRYPOINTS = {
    'scripts/pipeline/run_daily_capture.py': ('process_daily', 'app.pipeline'),
    'scripts/pipeline/generate_report.py': ('main', 'app.reporting_pkg.reporting'),
}


def test_pipeline_entrypoints_reference_expected_functions():
    for path, (expected, module_name) in ENTRYPOINTS.items():
        content = Path(path).read_text(encoding='utf-8')
        assert expected in content
        assert module_name in content
