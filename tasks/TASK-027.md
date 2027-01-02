# TASK-027 — Salvage the feasibility study and pilot-review template

Lane: `docs` · Difficulty: `good-first-task` · Owner review required: `yes`

## Goal

Keep the two useful planning documents from closed PR #110 without colliding
with the merged sprint documents. `docs/feasibility-study.md` records the
2026-12-09 closeout assumptions, and `docs/pilot-review.md` is the review
record template. Both are historical or template material, never gate evidence.

## Files allowed

- `docs/feasibility-study.md`
- `docs/pilot-review.md`
- `tasks/TASK-027.md`
- `docs/ai_engineering_log.md`

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `ui/`
- `tests/`, `.github/`, `scripts/`
- `docs/STATE.md`, `docs_recovery/`

## Acceptance commands

```
.venv/Scripts/python.exe -m pytest -q tests/test_docs_index.py tests/test_docs_truth.py tests/test_governance_docs.py tests/test_team_plan_docs.py
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
```

Paste the real summary lines in the pull request.

## Screenshots

`none — no UI change`

## Out of scope

No gate claim, no release decision, no schedule change, no edits to the sprint
plan, run sheets, evidence index or `docs/STATE.md`.
