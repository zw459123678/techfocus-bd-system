# DOCX Scripts

Standalone DOCX rendering and reconstruction helpers.

This directory is not the maintained proposal-generation entrypoint for the daily pipeline.
The maintained flow lives in:

- `app/proposals/doc_generation.py`
- `app/pipeline/package_generation.py`
- `app/proposals/proposal_docx.py`

Use `docx_render_from_json.py` only when you intentionally want a manual JSON-to-DOCX reconstruction step outside the normal pipeline/package flow.

Examples:
- `docx_render_from_json.py`
