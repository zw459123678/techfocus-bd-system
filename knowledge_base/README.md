# Knowledge Directories

This directory stores reusable business-development knowledge inputs and data assets.

## Structure

- `rules_config.json` — editable scoring and rule configuration
- `company_knowledge_base.json` — reusable company facts/positioning reference data
- `resume_raw/` — raw source resumes or staffing source documents
- `staff_profiles/` — generated structured staff capability profiles
- `boilerplate/` — reusable narrative fragments / proposal boilerplate
- `templates/` — reusable templates for generated artifacts
  - `templates/docx/` — tracked JSON + DOCX template assets for the standalone JSON-to-DOCX renderer

## Guidance

- Treat `resume_raw/` as source material, not a curated output directory.
- Treat `staff_profiles/` as generated derivative data.
- Avoid committing sensitive raw source files unless you explicitly want them tracked.
- Prefer scripts to write generated knowledge into stable JSON outputs under `staff_profiles/`.
