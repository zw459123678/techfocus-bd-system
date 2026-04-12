# GO Visibility Rules

This document defines the single shared policy for whether a GO opportunity should:

- appear in the daily GO sheet (`sam机会筛选`)
- trigger a GO email

The implementation source of truth is:

- `app/workflow/go_visibility_policy.py`

## Goals

Avoid policy drift between:

- daily email behavior
- Google Sheets daily view
- historical first-detected GO tracking

## Core concepts

### `go_first_detected_at`
The earliest known timestamp when an opportunity was classified as `GO` in `opportunity_run_history`.

This field is backfilled/repairable and should be treated as the canonical "first GO" timestamp.

### `last_recommendation`
The latest recommendation written for the opportunity.

Use this as the current recommendation signal for visibility decisions.

### `go_type`
Legacy / compatibility field used in some existing views and exports.

Do not use `go_type` alone as the source of truth for daily GO visibility decisions.

## Policy

An opportunity may appear in the daily GO sheet or trigger a GO email only when all of the following are true:

1. it is treated as a first-detected GO for the relevant day
2. `recommendation == GO`
3. `notice_type != award_notice`
4. it is not past its inactive date
5. one of the following deadline rules passes:
   - `sources_sought` or `rfi`: deadline does **not** block visibility
   - `solicitation` and other notice types: past deadline blocks visibility

## Practical examples

### Example A: sources sought, past deadline
- first-detected GO today
- notice type = `sources_sought`
- deadline in the past

Result:
- daily sheet: **visible**
- GO email: **allowed**

### Example B: solicitation, past deadline
- first-detected GO today
- notice type = `solicitation`
- deadline in the past

Result:
- daily sheet: **hidden**
- GO email: **blocked**

### Example C: already became GO on a prior day
- historical `go_first_detected_at` is before today

Result:
- daily sheet: **hidden**
- GO email: **blocked as unchanged**

## History repair

If the first-detected timestamps need repair, run:

```bash
./venv/bin/python -m scripts.backfill.backfill_go_first_detected_at
```

This backfills `go_first_detected_at` from the earliest `GO` row in `opportunity_run_history`.

## Operational notes

### Daily sheet tabs
- `sam机会筛选`: daily first-detected GO items that pass visibility policy
- `所有go`: all rows whose latest recommendation is GO
- `所有机会`: broad export of opportunities

### Debugging checklist

If an item appears missing from the daily sheet, check in this order:

1. Is `go_first_detected_at` actually today?
2. Is `last_recommendation = GO`?
3. What is `notice_type`?
4. Is deadline past, and if so is it a `solicitation`?
5. Is `inactive_date` already in the past?

### Source files

- `app/workflow/go_visibility_policy.py`
- `app/workflow/email_policy.py`
- `app/workflow/go_email_handler.py`
- `app/integrations/google_sheets_sync.py`
- `scripts/backfill/backfill_go_first_detected_at.py`
