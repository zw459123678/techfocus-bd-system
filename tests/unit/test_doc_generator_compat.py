from app import doc_generator
from app.proposals import doc_generation


def test_doc_generator_compat_exports_proposal_doc_generation_entrypoints():
    assert doc_generator.generate_go_docs is doc_generation.generate_go_docs
    assert doc_generator.write_generated_docs is doc_generation.write_generated_docs
    assert doc_generator.build_session_writeback_seed is doc_generation.build_session_writeback_seed
