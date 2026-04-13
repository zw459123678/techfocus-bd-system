from app.proposals.template_schema import normalize_template_fields, template_fields_prompt_fragment


def test_normalize_template_fields_enforces_expected_lengths():
    normalized = normalize_template_fields(
        {
            "executive_summary": {"paragraphs": ["one"], "bullets": ["a", "b"]},
            "technical_capability_matrix": {"rows": [["x", "y"]]},
            "key_differentiators": {"items": [{"title": "t1", "detail": "d1"}]},
        }
    )

    assert normalized["executive_summary"]["paragraphs"] == ["one", "", ""]
    assert normalized["executive_summary"]["bullets"] == ["a", "b", "", "", "", ""]
    assert normalized["technical_capability_matrix"]["rows"] == [["x", "y", ""]]
    assert len(normalized["key_differentiators"]["items"]) == 5
    assert normalized["key_differentiators"]["items"][0]["title"] == "t1"


def test_template_fields_prompt_fragment_includes_canonical_keys():
    fragment = template_fields_prompt_fragment()
    assert "executive_summary" in fragment
    assert "technical_capability_matrix" in fragment
    assert "points_of_contact_and_closing" in fragment
