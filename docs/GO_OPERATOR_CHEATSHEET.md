# GO Operator Cheatsheet

Short human-readable reference for the current GO workflow.

## What triggers a GO email?

A GO email is sent only when the opportunity is treated as a **first-detected GO**.

Then apply notice-type rules:

- `sources_sought` / `rfi`: deadline does **not** block email
- `solicitation`: past deadline **does** block email

## What appears in the daily GO sheet?

The daily sheet (`sam机会筛选`) uses the **same policy** as GO email visibility.

That means a row appears there only if it:

1. is a real first-detected GO for today
2. is still treated as `GO`
3. passes notice-type / deadline policy
4. is not blocked by inactive date or excluded notice type

## What does `所有go` mean?

`所有go` is **not** the daily new-GO view.

It is the broader list of opportunities whose latest recommendation is still `GO`.

## Why can the daily sheet be empty?

Common reasons:

- no first-detected GO happened today
- a first-detected GO happened today, but it was a `solicitation` with a past deadline
- the item is blocked by policy, not by sync failure

## Most useful fields

- `go_first_detected_at`: first known GO timestamp
- `last_recommendation`: latest recommendation signal
- `go_type`: legacy/compatibility field; do not trust it alone for daily visibility checks

## Fast triage checklist

When an item seems missing, check:

1. is `go_first_detected_at` today?
2. is `last_recommendation = GO`?
3. what is `notice_type`?
4. if `solicitation`, is deadline already past?
5. is inactive date already past?

## Preferred script invocation

Prefer module-style commands:

```bash
./venv/bin/python -m scripts.pipeline.run_daily_capture
./venv/bin/python -m scripts.integrations.sync_google_sheet
./venv/bin/python -m scripts.backfill.backfill_go_first_detected_at
```

Avoid direct `python path/to/file.py` when possible.

## See also

- `docs/GO_VISIBILITY_RULES.md`
- `docs/REPO_MAP.md`
- `scripts/README.md`
