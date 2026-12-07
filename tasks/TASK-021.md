# TASK-021 — U3-6 review page for the recorded desktop actions

## Goal

Make the recorded-draft review page read like a task instead of a log: plain
sentences per step kind, a clear effect line, position-only and observation-only
warnings, an include checkbox, and a 960 px layout that does not clip or scroll
sideways.

## Files allowed

- `ui/components/band.py`
- `ui/components/formatting.py`
- `ui/pages/review.py`
- `ui/strings.py`
- `tests/test_review_page.py`
- `scripts/capture_u3_review.py`
- `shots/u3-review/`
- `docs/decisions.md`
- `docs_recovery/DAILY_LOG.md`
- `docs_recovery/USER3_TASKS.md`

## Out of scope

- No change to the approval gate, executor, recorder capture, or provider
  dispatch.
- No real-desktop acceptance claim. Live #44 Windows acceptance remains a
  separate step.
- No edit to `docs/ai_engineering_log.md`; the owner appends that entry.
