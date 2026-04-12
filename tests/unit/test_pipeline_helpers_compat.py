from app.pipeline import attachment_fetching, package_generation, pipeline_helpers


def test_pipeline_helpers_compat_reexports_split_modules():
    assert pipeline_helpers.fetch_attachment_text is attachment_fetching.fetch_attachment_text
    assert pipeline_helpers.write_opportunity_description is package_generation.write_opportunity_description
    assert callable(pipeline_helpers.generate_docs_and_package)
    assert callable(pipeline_helpers.generate_go_docs)
    assert callable(pipeline_helpers.write_generated_docs)
