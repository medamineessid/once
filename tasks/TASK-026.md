# TASK-026 — Run G3 on a real desktop (repair loop + linked history)

Lane: `real-desktop` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/gate`, `gate/g3`

> **Read this brief and the run sheet from the docs head on `origin/pilot/integration`.**
> The frozen code commit `e3e6c70` predates the docs refresh. Its copies of this
> brief and `docs/RUN_SHEET_G3.md` still name the superseded `fed15d9`; those copies
> are historical. Check out `e3e6c70` detached for the run and read the current
> text from `origin/pilot/integration` (`git show origin/pilot/integration:tasks/TASK-026.md`
> and `:docs/RUN_SHEET_G3.md`). See `docs_recovery/GATE_FREEZE.md`.

## Deadline

**Next window (2026-12-18 → 2026-12-22).** The 2026-12-14 → 2026-12-17 sprint closed with this
gate not called; any independent runner may run this sheet from the frozen head `e3e6c70`.
Plan: `docs_recovery/NEXT_WINDOW_PLAN.md`; hard stop 18:00 on 2026-12-22.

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
git switch --detach e3e6c70
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_repair.py --fake
```

Expected fake report: `"status": "PASS"`, `"acceptance_claim": false`, and
`run.repair` with `first_run_status: FAILED`, `prior_step_status: SKIPPED`,
`repairs_recorded: 1`, `real_pick: false`, `real_click: false`.

That proves the backend contract with inert adapters only. It is **not** G3
evidence and proves nothing about a real pick or a real click.

Then follow `docs/RUN_SHEET_G3.md` end to end: baseline run, rename the target
file, the failed run, the repair panel, `Ctrl+Alt+P` on the renamed file (and
the two refusals), save/approve/retry, the skipped prior step, history, restart,
and the stale-target refusal after editing the workflow. Paste the record
template from that sheet into your review comment with real values.

## Screenshots

App windows only, each under 300 KB. A capture with personal data stays local
and is described in words.

## Out of scope

- The external-application tour and the `Edit` click (G2 — `tasks/TASK-025.md`).
- G4 (second UIA app without app-specific code) and G5 (go/no-go).
- Rewriting the panel copy or fixing the repair backend; report what you saw.
- Calling, ticking or editing G3 yourself.

## Notes

- The frozen head `e3e6c70` is on `pilot/integration` and pushed, so you can check it out
  without asking the owner. Read this brief and the sheet from
  `origin/pilot/integration`, not from the checked-out `e3e6c70` tree.
- Post the completed record template verbatim as a comment on PR #112 and tag
  `@medamineessid`. Do not edit the gate table.
- The panel labels in the run sheet were checked against `ui/strings.py` on
  2026-12-13 (`Point at the control (Ctrl+Alt+P)`, `Save this target for this
  step`, `Approve and retry this step`, `Saved target restored`, `The saved
  target is out of date`).
- A cancelled retry is a valid result: press the footer **Stop** or `Ctrl+Alt+Q`
  and record the status and message.
