# TASK-030 — Owner-side G3 blocker fix: derive safety when the editor changes a kind

Lane: `controller` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/repair`, `gate/g3` · Size: `S`

## Status

Owner authorization: 2026-12-22. User 3's G3 attempt on `6585635` (PR #112, 2026-12-21) reported
one remaining blocker: an automation built in the visual editor saved its
`CLICK_UI_ELEMENT` step with `"safety": "READ_ONLY"`, so the runner refused the click before
the provider ran (`This step is marked as changing nothing, but this kind of step changes
the desktop, so Once stopped instead of guessing. Nothing was changed.`). The owner fixed it
in the code PR that links this brief. **The fix is owner-authored (AI-assisted), so it is
not independent gate evidence and the owner cannot run G3 to clear it.** User 3 did not
author this fix and may rerun the G3 sheet on the new frozen head; independent review of
this PR is still owed.

## Decision

Recompute the step's safety class from the new kind and target when the kind changes in the
editor session (option 1 of User 3's two options), instead of refusing the kind change.
`WorkflowEditorSession.update_step` calls `engine.safety.classify_safety` on the updated step
when the kind differs from the previous kind and the caller did not set `safety` explicitly.
An editor-built `CLICK_UI_ELEMENT` therefore derives `REVERSIBLE`, a destructive element
label (for example `Delete`) derives `DESTRUCTIVE`, and read-only kinds stay `READ_ONLY`.
Editing only the target keeps the stored class, so a recorded `CLOSE_APPLICATION` step that
carries its recorded save evidence is not downgraded by a harmless edit.

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\ruff.exe check .
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_repair.py --fake
```

`accept_repair.py --fake` must keep `acceptance_claim: false`, `first_run_status: FAILED`,
`prior_step_status: SKIPPED`, `repairs_recorded: 1`, `real_pick: false`, `real_click: false`.
Fake output is wiring only and is **never** gate evidence.

## Files changed

- `controller/editor.py`
- `tests/test_controller_editor.py`, `tests/test_editor_inspector.py`
- `tasks/TASK-030.md` (this brief)

## Out of scope

- No change to the engine safety rules, approval gate, repair backend, pick mode, history or
  storage schema.
- No gate claim (G2–G5 stay **not called**) and no release merge to `main`.
- No real-desktop run; the owner cannot supply G2–G5 evidence.

## Notes

- The fix itself is owner-authored (AI-assisted) and must be disclosed as such in its PR and
  engineering log; an independent person must review it and run the affected gates on the
  re-frozen head.
- The G2/G3/G4 sheets, TASK-025/026 and `GATE_FREEZE.md` are updated together in the
  following docs PR that announces the new frozen code head.
