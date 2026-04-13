from app.common import paths


def test_common_paths_point_to_repo_assets():
    assert paths.REPO_ROOT.name == "techfocus-bd-system"
    assert paths.KNOWLEDGE_BASE_DIR.is_dir()
    assert (paths.KNOWLEDGE_BASE_DIR / "rules_config.json").is_file()
    assert (paths.DOCX_TEMPLATES_DIR / "capability_statement_template.docx").is_file()
