# TASK-028 — Publish evidence-based QA framework to main

Lane: `tests`  Difficulty: `normal`  Owner review required: `yes`  Label: `lane/tests`

## Goal

Publish the existing evidence-based QA framework (developed and reviewed on `pilot/integration` via PRs #136–#139) into the `main` release line. This PR brings only the QA contribution — not the full `pilot/integration` branch.

## Files allowed

- `qa/`
- `tests/test_qa_*.py`
- `tests/qa_helpers.py`
- `.github/workflows/tests.yml`
- `.gitignore`
- `docs/STATE.md`
- `docs/ai_engineering_log.md`
- `docs_recovery/HANDOFF.md`
- `docs_recovery/RESUME.md`
- `tasks/TASK-028.md`

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`
- `recorder/`, `ui/`
- Any file not listed under "Files allowed"

## Acceptance commands (run yourself)

```
python -m pytest -q tests/test_qa_*.py tests/qa_helpers.py
ruff check .
ruff format --check .
```

## Screenshots

none — no UI change.

## Out of scope

Do not merge the full `pilot/integration` branch into `main`. Do not add real-desktop acceptance evidence. Do not change any engine, storage, controller, or recorder code.

## Notes

The QA framework follows `pilot/qa-framework-integration` (PR #139, merge commit `6fa983a`) plus the publication-prep revision `485994ff` (credential redaction and unknown-evidence-filename fail-closed). Targeted QA tests: 216 passed, 1 expected failure (`tests/test_repair.py` referenced by the integration profile but absent from `main`).