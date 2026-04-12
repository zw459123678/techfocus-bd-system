import json

from app.knowledge import resume_indexer


def test_run_indexing_writes_profiles_and_capability_index(tmp_path, monkeypatch):
    raw_dir = tmp_path / "resume_raw"
    profile_dir = tmp_path / "profiles"
    raw_dir.mkdir()
    profile_dir.mkdir()
    (raw_dir / "alice.pdf").write_text("pdf", encoding="utf-8")
    (raw_dir / "finances.xlsx").write_text("xlsx", encoding="utf-8")

    monkeypatch.setattr(resume_indexer, "RAW_RESUME_DIR", str(raw_dir))
    monkeypatch.setattr(resume_indexer, "PROFILE_DIR", str(profile_dir))
    monkeypatch.setattr(resume_indexer, "INDEX_PATH", str(tmp_path / "staff_capability_index.json"))
    monkeypatch.setattr(resume_indexer, "FINANCIAL_SUMMARY_PATH", str(tmp_path / "financial_summary.json"))
    monkeypatch.setattr(
        resume_indexer,
        "build_profile",
        lambda path: {
            "source_file": "alice.pdf",
            "name": "Alice Example",
            "headline": "Program Manager",
            "primary_role": "project/program management",
            "email": "alice@example.com",
            "phone": "202-555-0199",
            "years_experience": 10,
            "skill_categories": {"pm": ["pmp"], "data": ["sql"]},
            "top_skills": ["pmp", "sql"],
            "certifications": ["PMP"],
            "agencies": ["DoD"],
            "clearance_indicators": ["public trust"],
            "summary_excerpt": "summary",
        },
    )
    monkeypatch.setattr(
        resume_indexer,
        "parse_xlsx_summary",
        lambda path: {"source_file": "finances.xlsx", "sheets": {"Sheet1": [["Revenue"]]}},
    )

    result = resume_indexer.run_indexing()

    assert result["staff_count"] == 1
    assert result["skill_category_counts"] == {"pm": 1, "data": 1}
    assert result["certification_counts"] == {"PMP": 1}
    assert result["agency_counts"] == {"DoD": 1}
    assert len(result["financial_summaries"]) == 1

    written_profile = json.loads((profile_dir / "alice.json").read_text(encoding="utf-8"))
    assert written_profile["name"] == "Alice Example"

    written_index = json.loads((tmp_path / "staff_capability_index.json").read_text(encoding="utf-8"))
    assert written_index["staff_count"] == 1
    assert written_index["profiles"][0]["name"] == "Alice Example"
