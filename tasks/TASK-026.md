# TASK-026 — Run G3 on a real desktop (repair loop + linked history)

Lane: `real-desktop` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/gate`, `gate/g3`

> **Read this brief and the run sheet from the docs head on `origin/pilot/integration`.**
> The frozen code commit `ad54891` predates docs corrections. Its copies of this
> brief and `docs/RUN_SHEET_G3.md` still name earlier heads; those copies
> are historical. Check out `ad54891` detached for a re-run and read the current
> text from `origin/pilot/integration` (`git show origin/pilot/integration:tasks/TASK-026.md`
> and `:docs/RUN_SHEET_G3.md`). See `docs_recovery/GATE_FREEZE.md`.

> **Status 2026-12-22:** User 3 posted the G3 record on PR #112 at 12:45 UTC on frozen `421070b`
> (corrected 13:31 UTC: local suite `1655 passed, 6 skipped`). The owner read it and called
> **G3 PASSED 2026-12-22**. **2026-12-26:** the freeze moved to `ad54891` for G2. G3 has no
> real-desktop record on `ad54891`, and the repair panel and approval flow changed after
> `421070b`. **2026-12-26 decision: a G3 re-run on `ad54891` is required before a release from
> this head and is assigned to User 3** (`tasks/TASK-041.md`, `docs_recovery/BALANCE_PLAN_2026-12-26.md`).

## Deadline

**Next window (2026-12-18 → 2026-12-22), accelerated plan issued 2026-12-21.** The
2026-12-14 → 2026-12-17 sprint closed with this gate not called; any independent runner may run
this sheet from the frozen head `ad54891` (last code commit `c87bdf4`; it superseded
`421070b` on 2026-12-26). G3 runs in
parallel with G2 under `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`; hard stop 18:00 on
2026-12-22.

## Goal

Answer G3 with a real run on your own Windows desktop: when a saved automation
fails at one step because its control changed, can a person point at the new
control, save it for that step only, approve the updated target, and retry from
that step — with the earlier steps reported as **not repeated** and the repair
linked in history?

G3 is **not called** until you complete this and the owner reads the record. You
do not call the gate yourself and you do not edit the gate table.

## Files allowed

- `shots/<topic>/` — only app-window captures you looked at, each under 300 KB.
- Your review comment / PR description for the record.
- `docs/RUN_SHEET_G3.md` — only to correct a factual error you hit; say what you
  changed and why in the record.

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `ui/`
- `scripts/`, `tests/`, `.github/`
- `docs/ai_engineering_log.md`, `docs/STATE.md`, `docs_recovery/HANDOFF.md`
  (the owner edits the gate table; you do not)
- Do not change the repair panel, the retry path or a test to make your run
  pass. If a step misbehaves, record it.

## Acceptance commands (run yourself, on your machine)

```bash
git fetch origin
git switch --detach ad54891
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_repair.py --fake
```

Expected: full suite on `ad54891` is `1686 passed, 6 skipped` (exit 0); fake
report `"status": "PASS"`, `"acceptance_claim": false`, and `run.repair` with
`first_run_status: FAILED`, `prior_step_status: SKIPPED`, `repairs_recorded: 1`,
`real_pick: false`, `real_click: false`.

That proves the backend contract with inert adapters only. It is **not** G3
evidence and proves nothing about a real pick or a real click.

This head fixes the 2026-12-20 dry-run blockers in owner-authored PR #134: the visual
editor offers `FOCUS_WINDOW` and applies kind changes, the authorized folder is
forwarded and persists, the retry works with smart replay off, the process clue uses
`explorer.exe`, unnamed password fields are refused, and a failed retry reads as
Failed. It also fixes User 3's remaining 2026-12-21 blocker in owner-authored PR #140
(`e6879b3`): a kind change in the editor now re-derives the step safety class, so an
editor-built `CLICK_UI_ELEMENT` is runnable (`tasks/TASK-030.md`). You did not author
PR #134 or PR #140, so you may run this sheet.

Then follow `docs/RUN_SHEET_G3.md` end to end: build the three-step automation in the
editor, baseline run, rename the target file, the failed run, the repair panel,
`Ctrl+Alt+P` on the renamed row (point at the left edge/icon until the panel shows
`ListItem`, not a property cell) plus the two refusals, save/approve/retry, the skipped
prior step, history, restart, stale-target refusal after editing the workflow, and
the read-only `scripts/show_run_evidence.py` output for run ids and `override_applied`.
Paste the record template from that sheet into your review comment with real values.

## Screenshots

App windows only, each under 300 KB. A capture with personal data stays local
and is described in words.

## Out of scope

- The external-application tour and the `Edit` click (G2 — `tasks/TASK-025.md`).
- G4 (second UIA app without app-specific code) and G5 (go/no-go).
- Rewriting the panel copy, the picker, or the repair backend; report what you saw.
- Calling, ticking or editing G3 yourself.

## Notes

- The frozen head `ad54891` is on `pilot/integration` and pushed, so you can check it out
  without asking the owner. Read this brief and the sheet from
  `origin/pilot/integration`, not from the checked-out `ad54891` tree.
- Post the completed record template verbatim as a comment on PR #112 and tag
  `@medamineessid`. Do not edit the gate table.
- The panel labels in the run sheet were checked against `ui/strings.py` on
  2026-12-13 and rechecked on 2026-12-21 (`Point at the control (Ctrl+Alt+P)`,
  `Save this target for this step`, `Approve and retry this step`, `Saved target
  restored`, `The saved target is out of date`); the owner's 100% app captures of the
  editor inspector and repair history were viewed on 2026-12-21.
- Activity does not show run ids or `override_applied`; use the read-only
  `scripts/show_run_evidence.py --runs 10` on the frozen head to record them.
- A cancelled retry is a valid result: press the footer **Stop** or `Ctrl+Alt+Q`
  and record the status and message.
