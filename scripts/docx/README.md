# DOCX Scripts

Standalone DOCX rendering and reconstruction helpers.

This directory is not the maintained proposal-generation entrypoint for the daily pipeline.
The maintained flow lives in:

- `app/proposals/doc_generation.py`
- `app/pipeline/package_generation.py`
- `app/proposals/proposal_docx.py`

Use `docx_render_from_json.py` only when you intentionally want a manual JSON-to-DOCX reconstruction step outside the normal pipeline/package flow.

A tracked baseline template now lives at:

- `knowledge_base/templates/docx/capability_statement_template.json`
- `knowledge_base/templates/docx/capability_statement_template.docx`

The current flow is:

1. `--build-template` regenerates the tracked external `.docx` template from the tokenized template JSON.
2. Normal render mode loads that `.docx` template and fills token placeholders from a real proposal JSON payload.
3. `build_docx_payload_from_opportunity.py` converts a stored `opportunity.json` snapshot into a seed/fallback payload JSON and can immediately render the final DOCX.

That seed payload is intentionally deterministic:
- factual fields come from the stored `opportunity.json`
- selected company context is narrowed from the knowledge base based on requirement keywords
- narrative prose is still conservative fallback copy, not the final AI-tailored proposal draft

Examples:
- `./venv/bin/python -m scripts.docx.docx_render_from_json --build-template knowledge_base/templates/docx/capability_statement_template.json knowledge_base/templates/docx/capability_statement_template.docx`
- `./venv/bin/python -m scripts.docx.docx_render_from_json docs/docx_modular_kmss_filled.json tmp/kmss_rendered.docx`
- `./venv/bin/python -m scripts.docx.build_docx_payload_from_opportunity downloads/runs/<run>/GO_Opportunities/<folder>/opportunity.json`
