# Repository Map

This document is the quick orientation guide for the current repository layout.

## High-level structure

```text
app/                 core runtime code
scripts/             operator entrypoints and maintenance utilities
tests/               automated and manual validation
docs/                architecture and development notes
knowledge_base/      business rules, staff profiles, company knowledge, reusable data assets
downloads/           fetched source artifacts from opportunities
outputs/             generated reports, proposals, and submissions
tmp/                 repo-local temporary/debug artifacts
```

## `app/` map

### `app/pipeline/`
Daily ingestion and orchestration flow.

Key modules:
- `pipeline.py` — main daily run orchestration (`process_daily`)
- `opportunity_processor.py` — per-opportunity qualification, scoring, artifact, and persistence flow
- `daily_run_support.py` — result merge, summary partitioning, and digest email payload helpers
- `attachment_fetching.py` — attachment download and PDF-text extraction helpers
- `package_generation.py` — generated-doc, submission-package, and proposal-docx assembly
- `pipeline_config.py` — query bundles, target NAICS, runtime knobs
- `pipeline_helpers.py` — compatibility wrapper re-exporting attachment/package helpers
- `pipeline_postprocess.py` — score/classify/update follow-up helpers
- `pipeline_runtime.py` — run bookkeeping and runtime dirs
- `pipeline_text.py` — normalization, text cleanup, contact extraction

### `app/db/`
Database and connection helpers.

Key modules:
- `connection.py` — shared `get_db_conn()` helper used outside pipeline internals
- `init_db.py` — schema bootstrap
- `upgrade_db.py` — schema migrations/upgrades

### `app/opportunity/`
Opportunity-centric data shaping and persistence.

Key modules:
- `opportunity_context.py` — build processing context from raw SAM records
- `requirement_extractor.py` — extract response / delivery / credential signals from descriptions and PDFs
- `final_state_persistence.py` — final canonical/workflow persistence for qualified opportunities
- `opportunity_model.py` — canonical opportunity model + snapshot builders
- `opportunity_persistence.py` — write opportunity rows to Postgres
- `opportunity_result.py` — result metadata / recommendation helpers
- `opportunity_scoring.py` — dimension scoring orchestration
- `opportunity_snapshot.py` — JSON snapshot generation

### `app/rules/`
Business rules, hard filtering, and recommendation logic.

Key modules:
- `rule_engine.py` — top-level record evaluation entrypoint
- `rule_parsing.py` — field extraction and rule-oriented normalization
- `rule_scoring.py` — rule-based score contributions
- `rule_classification.py` — GO/WATCH/NO-GO and tier logic
- `rule_evaluation_helpers.py` — strategic/watch helper logic
- `rule_filter_handler.py` — filtered-record handling
- `classification_policy.py` — policy helpers for classification behavior
- `hard_rule_engine.py` — hard-block style gating rules

### `app/workflow/`
Submission packaging and workflow state handling.

Key modules:
- `compliance_mapper.py` — compliance matrix row construction
- `email_policy.py` — GO email decision policy
- `go_email_handler.py` — GO email send + run-history handling
- `go_visibility_policy.py` — same-day GO visibility policy helpers
- `go_visibility_diagnostics.py` — diagnostic summary for first-detected GO visibility
- `review_policy.py` — package review-depth / required-section policy
- `workflow.py` — submission package assembly and validation checks
- `workflow_persistence.py` — persist workflow transitions/state
- `state_machine.py` — workflow transition logic
- `submission_modes.py` — submission mode decisions
- `outcome_helpers.py` — workflow/outcome support helpers

### `app/proposals/`
Proposal and artifact assembly helpers.

Key modules:
- `doc_generation.py` — proposal draft generation orchestration and generated-doc writes
- `generators/*` — section-specific proposal content generators
- `prompt_router.py` — prompt-route instruction selection for package strategies
- `proposal_docx.py` — DOCX generation
- `proposal_cleanup.py` — generated content cleanup/enrichment
- `proposal_input.py` — shared proposal/doc input normalization used by pipeline + session writeback
- `template_inputs.py` — canonical template doc inputs and package-specific fallback priorities
- `template_schema.py` — canonical external-template field schema and normalization rules
- `proposal_assets.py` — proposal asset selection/building
- `proposal_strategy_router.py` — package/proposal routing strategy
- `package_sections.py` — package section manifests and body resolution
- `artifact_orchestrator.py` — top-level artifact bundle creation
- `artifact_persistence.py` — generated-doc / artifact persistence helpers
- `artifact_manifest.py` — manifest generation
- `session_writeback.py` / `session_writeback_flow.py` — session-writeback doc sourcing and finalize helpers
- `stage_validation.py` — deterministic stage/package validation harness

### Other top-level `app/` modules
The `app/` root is now intentionally minimal:

- `app/integrations/*`
- `app/reporting/*`
- `app/common/config.py`

## `scripts/` map

### `scripts/pipeline/`
Operational ingestion/reporting entrypoints.
- `run_daily_capture.py`
- `generate_report.py`
- `legacy_sync_sam.py`
- `legacy_sync_sam_naics.py`

### `scripts/admin/`
Database/bootstrap helpers.
- `init_db.py`
- `upgrade_db.py`

### `scripts/workflow/`
Operator workflow state updates.
- `mark_reviewed.py`
- `mark_ready_to_send.py`
- `mark_submitted.py`
- `mark_lost.py`
- `mark_won.py`
- `log_outcome.py`

### `scripts/analysis/`
Exploratory and validation utilities.
- `inspect_recent_opportunities.py`
- `inspect_recent_go_opportunities.py`
- `debug_score_sample_opportunity.py`
- `inspect_pdf.py`
- `inspect_attachment_download.py`
- `validate_docx_stages.py`
- session writeback helpers

### `scripts/knowledge/`
Knowledge extraction and indexing.
- `extract_staff_profiles.py`
- `index_resumes.py`

### `scripts/backfill/`
Historical repair jobs.
- contact backfills
- NAICS / set-aside backfills
- inactive date backfill
- GO-type reclassification

### `scripts/docx/`
Standalone DOCX reconstruction/render utilities.
These are not the primary maintained proposal pipeline.

### `scripts/email/`
Manual email/document send helpers.

### `scripts/integrations/`
External sync helpers such as Google Sheets.

## Typical call chains

### Daily run
```text
scripts/pipeline/run_daily_capture.py
  -> app.pipeline.pipeline.process_daily()
  -> app.pipeline.opportunity_processor.process_single_opportunity()
  -> app.rules.rule_engine / app.opportunity.*
  -> app.proposals.* + app.workflow.workflow
  -> app.integrations.google_sheets_sync
  -> app.reporting / app.integrations.emailing
```

### Session writeback proposal flow
```text
scripts/analysis/create_session_writeback_template.py
  -> app.proposals.session_writeback_flow.create_writeback_template_from_opportunity_json()
  -> app.proposals.doc_generation.build_session_writeback_seed()
  -> app.proposals.session_writeback.write_session_writeback_template()

scripts/analysis/finalize_session_writeback.py
  -> app.proposals.session_writeback_flow.finalize_from_writeback()
  -> app.pipeline.package_generation.generate_docs_and_package()
  -> app.workflow.workflow + app.proposals.proposal_docx
```

### Standalone JSON-to-DOCX utility
```text
scripts/docx/docx_render_from_json.py
  -> direct JSON-to-DOCX rendering only
  -> not used by the maintained daily pipeline
```

### Google Sheets sync
```text
scripts/integrations/sync_google_sheet.py
  -> app.integrations.google_sheets_sync
  -> app.db.connection.get_db_conn()
```

### Stage validation
```text
scripts/analysis/validate_docx_stages.py
  -> app.proposals.stage_validation
  -> app.pipeline.pipeline_helpers
  -> app.workflow.workflow + app.proposals.proposal_docx
```

## Practical navigation tips

- If you are debugging opportunity evaluation, start at `app/pipeline/pipeline.py` and `app/rules/rule_engine.py`.
- If you are debugging package output, start at `app/pipeline/package_generation.py`, `app/workflow/workflow.py`, and `app/proposals/proposal_docx.py`.
- If you are debugging session-writeback proposal generation, start at `app/proposals/session_writeback_flow.py` and `app/proposals/session_writeback.py`.
- If you are debugging Sheets export, start at `app/integrations/google_sheets_sync.py`.
- If you are debugging script behavior, prefer the categorized implementation under `scripts/<category>/`; only a small curated wrapper set remains at `scripts/` root.
