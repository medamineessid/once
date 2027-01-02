# TASK-029 — Owner-side G3/G2 dry-run runtime blocker fixes

Lane: `controller/ui` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/repair`, `gate/g3` · Size: `M`

## Status

Owner authorization: 2026-12-21. User 3's 2026-12-20 dry-runs for G3 on `e3e6c70`
reported runtime blockers that stop the repair loop before a real run can answer G3.
The owner fixed them in the code PR that precedes this brief. **The fix is
owner-authored (AI-assisted), so it is not independent gate evidence and the owner
cannot run G3 to clear it.** A non-author must run the G3 sheet on the new frozen
head; independent review of this PR is still owed.

## Goal

Remove the deterministic blockers that stop a person from creating and repairing a
three-step Explorer automation on the frozen head, without changing the approval,
fail-closed or history invariants:

1. **Editor kind selector** — selecting a kind did not apply because Qt's combo
   data and `Signal(dict)` handed back plain strings, not `StepKind` /
   `PostconditionKind`. Normalise known enum values at the controller boundary;
   offer `FOCUS_WINDOW` and use an absolute default path target.
2. **Authorized folder forwarding and persistence** — forward `allowed_root` from
   My automations / editor / shell to the worker and fallback run path; persist
   the chosen folder in `authorized-folder.json` under the app data folder.
3. **Repair retry with smart replay off** — `repair_step` now also copies the
   picked descriptor's element identity into the deterministic `step.target` JSON
   (keeping the descriptor), so the default-off retry uses the new target instead
   of the stale one.
4. **Process-scope clue** — `UiaTargetAdapter` now reads an optional real process
   image name from the surface (`PywinautoSurface.process_name()` uses
   `process_image_name(pid)`); `_process_name()` returns `None` when unknown
   instead of the window title, so an Explorer window title is not used as a
   process clue.
5. **Password fields** — record and pick detection query UI Automation property
   id `30019` (`IsPassword`) on the underlying element; the name heuristic
   remains. The text-entry path in `integrations/windows_desktop.py` uses the
   same shared helper. Unreadable property reads fall back so ordinary controls
   stay usable.
6. **Honest repair history** — a failed retry reads `Step "X" retry <time>:
   Failed.` instead of calling the step repaired; only a succeeded retry says
   `Succeeded`.
7. **Read-only evidence helper** — `scripts/show_run_evidence.py` prints recent
   run ids, step statuses/messages and persisted evidence from `once.db` in
   read-only mode, because Activity shows messages but not run ids or
   `override_applied` evidence.
8. **Readable inspector controls** — style the inspector kind and postcondition
   combos with the field style and prevent horizontal scrolling in the narrow
   inspector.

## Files allowed (all in the linked code PR)

- `controller/editor.py`, `controller/service.py`
- `ui/editor/inspector.py`, `ui/pages/my_automations.py`, `ui/pages/repair.py`,
  `ui/shell.py`, `ui/styles/__init__.py`, `ui/workers.py`
- `integrations/recorder.py`, `integrations/uia_adapter.py`,
  `integrations/uia_targeting.py`, `integrations/windows_desktop.py`
- `scripts/show_run_evidence.py`
- `tests/` for the named behaviour changes
- `tasks/TASK-029.md` (this brief)

No engine policy, approval gate, kill switch, history schema or storage migration
changes are in scope.

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
.venv\Scripts\ruff.exe format --check .
.venv\Scripts\ruff.exe check .
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_notepad.py --fake
.venv\Scripts\python.exe scripts\accept_second_app.py --fake
.venv\Scripts\python.exe scripts\accept_f1.py --fake
.venv\Scripts\python.exe scripts\accept_repair.py --fake
```

Each fake report must keep `acceptance_claim: false`; `accept_repair.py --fake`
must keep `first_run_status: FAILED`, `prior_step_status: SKIPPED`,
`repairs_recorded: 1`, `real_pick: false`, `real_click: false`. Fake output is
wiring only and is **never** gate evidence.

## Out of scope

- No gate claim (G2–G5 stay **not called**) and no release merge to `main`.
- No real-desktop run; the owner cannot supply G2–G5 evidence.
- No Activity redesign; run ids and evidence stay in the read-only helper.
- No picker rewrite for Explorer child property cells; the G3 sheet tells the
  reviewer to point at the row's left edge/icon until the panel shows the row
  `ListItem`, not a property cell.

## Notes

- The fix itself is owner-authored (AI-assisted) and must be disclosed as such in
  its PR and engineering log; an independent person must review it and run the
  affected gates on the re-frozen head.
- G3 sheet, G2/G3/G4 sheets, TASK-025/026 and `GATE_FREEZE.md` are updated
  together in the following docs PR that announces the new frozen code head.
