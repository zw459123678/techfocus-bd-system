from app.pipeline.attachment_fetching import fetch_attachment_text, move_downloaded_files
from app.pipeline.package_generation import (
    build_target_dir,
    generate_requirements,
    write_opportunity_description,
)
from app.pipeline import package_generation
from app.proposals.doc_generation import generate_go_docs, write_generated_docs


def generate_docs_and_package(*args, **kwargs):
    return package_generation.generate_docs_and_package(
        *args,
        **kwargs,
        generate_go_docs_fn=generate_go_docs,
        write_generated_docs_fn=write_generated_docs,
    )

__all__ = [
    "build_target_dir",
    "fetch_attachment_text",
    "generate_go_docs",
    "generate_docs_and_package",
    "generate_requirements",
    "move_downloaded_files",
    "write_generated_docs",
    "write_opportunity_description",
]
