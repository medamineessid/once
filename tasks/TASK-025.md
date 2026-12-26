# TASK-025 — Run G2 on a real desktop (external app + the `Edit` click)

Lane: `real-desktop` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/gate`, `gate/g2`

> **Read this brief and the run sheet from the docs head on `origin/pilot/integration`.**
> The frozen code commit `ad54891` predates docs corrections. Its copies of this
> brief and `docs/RUN_SHEET_G2.md` still name earlier heads; those copies
> are historical. Check out `ad54891` detached for the run, and read the current
> text from `origin/pilot/integration` (`git show origin/pilot/integration:tasks/TASK-025.md`
> and `:docs/RUN_SHEET_G2.md`). See `docs_recovery/GATE_FREEZE.md`.

> **G4 is withdrawn** (owner decision 2026-12-21): no eligible independent runner exists. Run only
> the G2 sheet; do not run `docs/RUN_SHEET_G4.md`.
>
> **Balanced lanes (2026-12-26):** G2 stays with User 2; User 3 does the issue #143 start-path
> cross-check on a clean PC and re-runs G3 on `ad54891`; User 2 peer-reviews PR #154 and User 3
> peer-reviews `c87bdf4` (`tasks/TASK-041.md`, `docs_recovery/BALANCE_PLAN_2026-12-26.md`).

## Deadline

**Next window (2026-12-18 → 2026-12-22), accelerated plan issued 2026-12-21.** The
2026-12-14 → 2026-12-17 sprint closed with this gate not called; any independent runner may run
this sheet from the frozen head `ad54891` (last code commit `c87bdf4`; it superseded
`421070b` on 2026-12-26).
Plan: `docs_recovery/NEXT_WINDOW_PLAN.md` and
`docs_recovery/ACCELERATION_PLAN_2026-12-21.md`; hard stop 18:00 on 2026-12-22.

## Goal

Answer G2 with a real run on your own Windows desktop: does a recorded
automation drive a real external application end to end, and does the `Edit`
text-surface click fallback (#96, merged as PR #102) land on the intended
control while still refusing a stale, ambiguous or covered target?

G2 is **not called** until you complete this and the owner reads the record. You
do not call the gate yourself and you do not edit the gate table.

## Who may run it and environment

You must not have authored the code under test (PR #102/#103/#104/#106 or the
owner-authored replay, recording, status and editor changes in the frozen head: PR #134,
#140, #146, #152, #153; the owner's AI-assisted commits count as the owner's). The
owner cannot run G2 as evidence. Run on your own **English** Windows 10/11 x64 PC,
signed in as yourself, with a normal desktop; first pass at 100% scaling, second at
150%.

## Files allowed

- `shots/<topic>/` — only app-window captures you looked at, each under 300 KB.
- Your review comment / PR description for the record.
- `docs/RUN_SHEET_G2.md` — only to correct a factual error you hit; say what you
  changed and why in the record.

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `ui/`
- `scripts/`, `tests/`, `.github/`
- `docs/ai_engineering_log.md`, `docs/STATE.md`, `docs_recovery/HANDOFF.md`
  (the owner edits the gate table; you do not)
- Do not change a fix to make your run pass. If a step misbehaves, record it.

## Acceptance commands (run yourself, on your machine)

```bash
git fetch origin
git switch --detach ad54891
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_notepad.py --fake
.venv\Scripts\python.exe scripts\accept_second_app.py --fake
.venv\Scripts\python.exe scripts\accept_f1.py --fake
```

Expected full suite on `ad54891`: `1686 passed, 6 skipped` (exit 0). Each fake
report must say `"status": "PASS"` and `"acceptance_claim": false`. Fake output is
wiring only; it is never G2 evidence. `421070b` was superseded on 2026-12-26 because the
G2 sheet cannot finish on it: closing Notepad is refused there (no per-run confirmation
before `ce86190`), a second recording does not start without a restart (`e85e5da`), and the
launched-window wait and typing merge (`86c5399`) are missing. `ad54891` includes those
fixes, the modal-dialog cleanup (`9c62d49`) and the status-enum comparison fix (`c87bdf4`).
The Notepad `Edit` path is unchanged. PR #134/#140/#152/#153 are owner-authored and are not
gate evidence. G3 was passed on `421070b`; G3 evidence does not cover `ad54891` because the
repair panel and approval flow changed after `421070b`.

Then follow `docs/RUN_SHEET_G2.md` end to end: the Notepad record/approve/run,
the `Edit` click, the wrong-window and stale-target checks, 150% scaling, the
kill switch, and the "nothing left behind" check. Paste the record template
from that sheet into your review comment with real values.

## Screenshots

App windows only, 100% and 150%, each under 300 KB. Never a full-desktop
screenshot. A capture with personal data stays local and is described in words.

## Out of scope

- The repair loop (G3 — that is `tasks/TASK-026.md`).
- A second UIA app without app-specific code (G4) and the go/no-go (G5).
- Fixing #96, #102 or any UI defect; report what you saw instead.
- Calling, ticking or editing G2 yourself.

## Notes

- The frozen head `ad54891` is on `pilot/integration` and pushed, so you can check it out
  without asking the owner. Read this brief and the sheet from
  `origin/pilot/integration`, not from the checked-out `ad54891` tree.
- Post the completed record template verbatim as a comment on PR #112 and tag
  `@medamineessid`. Do not edit the gate table.
- The on-screen labels in the run sheet were checked against `ui/strings.py` on
  2026-12-13, and the `%LOCALAPPDATA%\Once\logs\once.log` path and
  `requirements*.txt` exist in the tree.
- If the run goes wrong, press `Ctrl+Alt+Q` and write down exactly what you saw;
  that is a result, not a failure.
