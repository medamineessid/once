# TASK-046 — U3-9 history and evidence: grouped repair story

Lane: `ui` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/ui` · Size: `M`

## Goal

A person can see in Activity what happened, what was repaired, and what was
retried: the failed run, the repair, and the retry read as one story with the
failed step and reason, repaired date, old target → new target, plain-language
resolution evidence, the retry result with prior steps never shown as rerun,
and a link to each run's steps. Raw IDs, enum names, and JSON are available
only in a collapsed "Details" expander.

## Files allowed

- `ui/pages/activity.py`
- `ui/components/formatting.py`
- `tests/test_activity_page.py`
- `shots/u3-history/`
- `tasks/TASK-046.md`

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`
- `.github/`, `scripts/verify.ps1`, `scripts/check_log_append_only.py`
- `docs/ai_engineering_log.md`, `docs/STATE.md`, `docs_recovery/`
- `ui/styles/__init__.py`

## Acceptance commands (run yourself)

```bash
python -m pytest -q tests/test_activity_page.py
python -m pytest -q
ruff check .
ruff format --check .
```

Paste the real summary lines in the pull request.

## Screenshots

App-window captures at 960/1600 px and 100%/150% scale, viewed: the grouped
repair story and the expanded "Details" panel under `shots/u3-history/`.

## Out of scope

- Persisting `StepResolution` in `storage/history.py` (storage is outside this
  task; evidence is derived from saved descriptors and override source unless
  a recorded resolution is present).
- Changes to the repair backend, approval gate, resolver, styles, or strings.
- Any gate or real-desktop evidence claim.

## Notes

No task brief existed for U3-9 when the owner asked (2026-12-25) to open the
PR; this minimal brief is proposed by User 3 for owner review/edit so
`pr-guards` can evaluate the change. It was moved from the proposed
`tasks/TASK-039.md` path to `tasks/TASK-043.md` on 2026-12-26, to
`tasks/TASK-044.md` and then `tasks/TASK-045.md` on 2026-12-29, and to
`tasks/TASK-046.md` on 2026-12-29 after the owner's TASK-039, TASK-043,
TASK-044 and TASK-045 (major vs routine) briefs landed on
`pilot/integration`. PR #154's body names this brief
(`Task: tasks/TASK-046.md`) so `pr-guards` evaluates the correct allowed-file
list under the major-vs-routine rule (`tasks/TASK-045.md` on
`pilot/integration`); the owner's briefs on `pilot/integration` are not changed
here.
