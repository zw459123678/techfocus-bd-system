# Analysis Scripts

Exploratory or investigative scripts for PDFs, query inspection, AI scoring experiments, and validation utilities.

## Debug/inspection helpers

- `inspect_pdf.py` previews PDF metadata and first-page text
- `inspect_attachment_download.py` downloads a small hard-coded attachment sample and inspects it
- `inspect_recent_opportunities.py` prints the newest scored opportunities from Postgres
- `inspect_recent_go_opportunities.py` prints the newest GO opportunities from Postgres
- `debug_score_sample_opportunity.py` sends a fixed sample PDF/text prompt to Gemini for manual score debugging

## Stage validation

`validate_docx_stages.py` runs a deterministic regression check across GO_BID, GO_CAPTURE, WATCH, and GO_INTEL stage routing.
It stubs document generation inputs, builds the corresponding submission/docx artifacts, and writes a JSON report under `tmp/tmp_stage_validation/`.

Usage:

```bash
./venv/bin/python scripts/analysis/validate_docx_stages.py
```

## Session writeback two-stage flow

Prepare a writeback template from a stored opportunity snapshot:

```bash
./venv/bin/python scripts/analysis/create_session_writeback_template.py path/to/opportunity.json
```

Validate a filled writeback file:

```bash
./venv/bin/python scripts/analysis/validate_session_writeback.py path/to/writeback.json
```

Finalize package/docx generation from the writeback content:

```bash
./venv/bin/python scripts/analysis/finalize_session_writeback.py path/to/opportunity.json
```
