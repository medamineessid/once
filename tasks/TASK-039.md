# TASK-039 — G2 head decision: one authoritative revision in every active page

Lane: `docs` · Difficulty: `small` · Owner review required: `yes` ·
Label: `lane/owner`, `gate/g2` · Size: `S`

## Incident

On 2026-12-25 User 2 asked which revision to use for the independent G2 real-desktop
acceptance. User 2 had a prepared, clean worktree at `6585635` ("the revision
previously authorized") and saw that the G2 sheet names `421070b`.

The freeze, the G2 sheet and TASK-025 all named `421070b`. Two active plans on the
same docs head still told a runner to check out `6585635`:

- `docs_recovery/NEXT_WINDOW_PLAN.md`: rule 2 (the checkout command) and the D1 row.
- `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`: lanes A, B and E, and one
  checkpoint row.

So the conflict was real, and it was a documentation defect, not a question of
preference. `tests/test_gate_freeze_docs.py` guarded the run sheets and briefs only.

## Goal

1. Answer the question in writing: G2 runs on `421070b`; a worktree at `6585635` is
   discarded; a run there is void.
2. Make every active page agree, and keep the earlier text as history with the word
   "superseded".
3. Extend the guard so a plan that names another head fails the suite.
4. Correct one false claim in the G2 sheet: code landed after the freeze on
   2026-12-23, so "every commit after `421070b` is docs-only" is no longer true.
5. Record the incident in `docs/defect-analysis.md`.

## Files allowed

- `docs/RUN_SHEET_G2.md`, `docs_recovery/GATE_FREEZE.md`,
  `docs_recovery/NEXT_WINDOW_PLAN.md`, `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`
- `docs/defect-analysis.md`, `docs_recovery/DAILY_LOG.md`,
  `docs/ai_engineering_log.md`, `tasks/TASK-039.md`
- `tests/test_gate_freeze_docs.py`

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `recorder/`, `ui/`, `app.py`
- `docs/STATE.md` and `docs/PLAN.md` (owner-only, line limits)
- `docs_recovery/EVIDENCE.md`, `docs_recovery/HANDOFF.md` (gate rows stay with the owner)
- No gate row moves. No freeze moves. No change to PR #112.

## Acceptance commands

```
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest tests/test_gate_freeze_docs.py tests/test_docs_index.py tests/test_team_plan_docs.py -q
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs/ai_engineering_log.md
```

## Done when

- Both plan pages name `421070b` in every instruction, and `6585635` appears only as
  superseded history.
- `GATE_FREEZE.md` records the answer, the reason and the code that landed after the
  freeze.
- The new guard reports `6585635` on the old text and nothing on the new text.
- No product code changes and no gate or freeze movement.
