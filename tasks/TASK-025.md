# TASK-025 — Run G2 on a real desktop (external app + the `Edit` click)

Lane: `real-desktop` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/gate`, `gate/g2`

## Deadline

**D1 of the gate sprint, Monday 2026-12-14** (plan:
`docs_recovery/GATE_SPRINT_PLAN.md`), after your PR #111 review. If you cannot run it that
day, say so by 12:00 and the slot goes to any other independent runner. One fix round on
D2, no more.

## Goal

Answer G2 with a real run on your own Windows desktop: does a recorded
automation drive a real external application end to end, and does the `Edit`
text-surface click fallback (#96, merged as PR #102) land on the intended
control while still refusing a stale, ambiguous or covered target?

G2 is **not called** until you complete this and the owner reads the record. You
do not call the gate yourself and you do not edit the gate table.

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
git switch feat/ui-audit-harness
git pull --ff-only
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_notepad.py --fake
.venv\Scripts\python.exe scripts\accept_second_app.py --fake
.venv\Scripts\python.exe scripts\accept_f1.py --fake
```

Each fake report must say `"status": "PASS"` and `"acceptance_claim": false`.
Fake output is wiring only; it is never G2 evidence.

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

- This branch is pushed so you can work from it without asking the owner.
- The on-screen labels in the run sheet were checked against `ui/strings.py` on
  2026-12-13, and the `%LOCALAPPDATA%\Once\logs\once.log` path and
  `requirements*.txt` exist in the tree.
- If the run goes wrong, press `Ctrl+Alt+Q` and write down exactly what you saw;
  that is a result, not a failure.
