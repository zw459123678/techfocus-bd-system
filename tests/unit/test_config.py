from app import config


def test_get_bool_handles_true_false_variants(monkeypatch):
    monkeypatch.setenv('BOOL_CASE', 'YES')
    assert config._get_bool('BOOL_CASE', False) is True
    monkeypatch.setenv('BOOL_CASE', 'off')
    assert config._get_bool('BOOL_CASE', True) is False


def test_get_int_falls_back_on_invalid_value(monkeypatch):
    monkeypatch.setenv('INT_CASE', 'abc')
    assert config._get_int('INT_CASE', 7) == 7


def test_grouped_settings_objects_expose_expected_defaults():
    assert config.DB.dbname
    assert isinstance(config.EMAIL.auto_email_go, bool)
    assert isinstance(config.PIPELINE.max_workers, int)
    assert config.PIPELINE.downloads_dir.endswith('downloads')
    assert config.PIPELINE.outputs_dir.endswith('outputs')
