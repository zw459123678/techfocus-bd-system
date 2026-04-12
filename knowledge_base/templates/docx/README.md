# DOCX Template Assets

This directory contains tracked template assets for the standalone JSON-to-DOCX renderer.

Files:

- `capability_statement_template.json` — canonical placeholder JSON for the current renderer
- `capability_statement_template.docx` — baseline DOCX rendered from that JSON with the current code-defined layout

Render the JSON template again with:

```bash
./venv/bin/python -m scripts.docx.docx_render_from_json \
  knowledge_base/templates/docx/capability_statement_template.json \
  knowledge_base/templates/docx/capability_statement_template.docx
```

Notes:

- This renderer is still code-templated, not a true external `.docx` template loader.
- The generated DOCX therefore reflects the current hard-coded layout, styles, header/footer, and special-case section behavior in `scripts/docx/docx_render_from_json.py`.
- Treat the JSON file as the editable structure/content template and the DOCX file as the visual baseline produced by the current implementation.
