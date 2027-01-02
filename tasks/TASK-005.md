# TASK-005 — Documentation gate tests

Lane: `docs` · Difficulty: `good-first-task` · Owner review required: `yes`

## Goal

Keep the docs map honest with one test file: a Start-here file that is missing
or not linked from `README.md` fails, `docs/STATE.md` must keep its
`## Last updated` heading, `docs/CONTEXT.md` and `docs/STATE.md` stay under
their line limits, and every `docs/decisions.md` block has a dated heading and
a body.

## Files allowed

- `tests/test_governance_docs.py`

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `ui/`
- `.github/`, `scripts/verify.ps1`, `docs/ai_engineering_log.md`

## Acceptance commands

```
python -m pytest -q tests/test_governance_docs.py
ruff check .
ruff format --check .
```

Paste the real summary lines in the pull request.

## Screenshots

none — tests and docs only.

## Out of scope

Editing the living docs themselves, or changing a line limit without a dated
decision in `docs/decisions.md`.

## Notes

The test is green on `feat/ui-audit-harness`. It exists so a doc-only PR cannot
quietly drop a Start-here link or the `## Last updated` heading.
