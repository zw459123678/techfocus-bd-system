from app.knowledge import resume_profile_parser as parser


def test_filename_to_name_normalizes_resume_filename():
    assert parser.filename_to_name("001_jane_doe_resume.pdf") == "Jane Doe"


def test_build_profile_assembles_profile_from_extracted_text(monkeypatch):
    sample_text = "\n".join([
        "Jane Doe",
        "Senior Data Engineer",
        "jane@example.com | 202-555-0100",
        "12 years of experience in data analytics and AWS cloud delivery",
        "PMP cleared for public trust and supports DoD programs",
    ])
    monkeypatch.setattr(parser, "extract_pdf_text", lambda path: sample_text)

    profile = parser.build_profile("/tmp/jane_doe_resume.pdf")

    assert profile["name"] == "Jane Doe"
    assert profile["headline"] == "Senior Data Engineer"
    assert profile["primary_role"] == "data"
    assert profile["email"] == "jane@example.com"
    assert profile["phone"] == "202-555-0100"
    assert profile["years_experience"] == 12
    assert "PMP" in profile["certifications"]
    assert "public trust" in profile["clearance_indicators"]
    assert "DoD" in profile["agencies"]
    assert "data" in profile["skill_categories"]
