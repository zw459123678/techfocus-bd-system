# TechFocus BD System - Architecture Gap Analysis

## Current state

Current flow is roughly:

SAM.gov API -> NAICS-prefiltered fetch -> PostgreSQL insert -> PDF download/extract -> Gemini GO/NO-GO -> markdown/xlsx report -> optional email send

## Matches the target

- SAM.gov ingestion exists
- PostgreSQL exists
- AI GO/NO-GO scoring exists
- Local-first deployment exists
- Basic daily reporting exists
- Resend email sending exists

## Major gaps

### Rule engine
Missing or partial:
- set-aside prioritization
- include/exclude keyword filtering
- agency preference handling
- strategic priority scoring
- WATCH classification

### Structured schema
Current schema is too thin compared with the target. Important missing/underused fields include:
- subagency
- naics_code
- set_aside
- deadline
- posted_date / updated_date
- place of performance
- POC name / email
- contract type
- generated docs metadata
- user actions / approvals

### Generation
Not yet implemented:
- Sources Sought draft generation
- tailored capability statement summary
- teaming outreach draft
- internal capture summary

### Reporting / UX
Not yet implemented:
- dashboard
- weekly report
- CEO-specific rollup

### Knowledge layer
Not yet implemented:
- local knowledge base / RAG for company capabilities and past performance

## Immediate roadmap

### Phase 1 hardening
1. Add a real rule engine before AI
2. Expand captured opportunity fields
3. Support twice-daily runs (6 AM / 2 PM)
4. Improve daily report structure

### Phase 2
1. Add WATCH recommendation path
2. Add weighted final score (rules + AI + strategy)
3. Add internal notes and approval checkpoints

### Phase 3
1. Generate Sources Sought / teaming / internal summaries
2. Add dashboard
3. Add RAG over TechFocus materials
