# DOCX Template Assets

This directory contains tracked template assets for the standalone JSON-to-DOCX renderer.

Files:

- `capability_statement_template.json` — canonical tokenized JSON source for the external DOCX template
- `capability_statement_template.docx` — tracked external DOCX template generated from that tokenized JSON

Build or refresh the tracked DOCX template with:

```bash
./venv/bin/python -m scripts.docx.docx_render_from_json \
  --build-template \
  knowledge_base/templates/docx/capability_statement_template.json \
  knowledge_base/templates/docx/capability_statement_template.docx
```

Render a filled proposal JSON with the tracked external template:

```bash
./venv/bin/python -m scripts.docx.docx_render_from_json \
  docs/docx_modular_kmss_filled.json \
  tmp/kmss_rendered.docx
```

Notes:

- The renderer now loads the tracked external `.docx` template and replaces token placeholders from the filled JSON payload.
- The tracked template itself is still generated from the Python layout builder so layout/style evolution stays reproducible.
- Treat the JSON file as the template source-of-truth and the DOCX file as the external layout artifact consumed by the renderer.
