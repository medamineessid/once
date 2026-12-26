# TASK-040 — Re-freeze G2 at a runnable head; triage the pattern-scan hits; record the decisions

Lane: `docs` + small `ui` fix · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/owner`, `gate/g2` · Size: `M`

## Decision brief

The owner asked for the open decisions to be made on reasoning, written down, and acted on.
The decisions in this change:

1. **Re-freeze G2 at `ad54891`.** The 2026-12-25 answer kept `421070b`, but that head cannot
   finish `docs/RUN_SHEET_G2.md`:
   - `CLOSE_APPLICATION` is `DESTRUCTIVE`; on `421070b` it is always refused (per-run
     confirmation arrived in `ce86190`), and G2 step 1 closes Notepad in its replay.
   - On `421070b` a second **Start recording** is refused until Once restarts (`e85e5da`), and
     G2 needs at least four recordings.
   - `421070b` lacks the launched-window wait/typing merge (`86c5399`) and the noise filter
     (`dc29469`) that the owner's 2026-12-23 Notepad practice showed are needed.

   The `#96` `Edit` path is unchanged. The frozen head is `ad54891`
   (`ad548918de213dd283a82813158cd58f937bcb20`, last code commit `c87bdf4`). `6585635` and
   `421070b` worktrees are void. G3 stays **Passed 2026-12-22** on `421070b` only; a release
   containing newer code needs an owner decision on a G3 re-run. Announce the head on PR #112
   before any run.

2. **Fix the 7 `status-string-compare` scan hits; accept the 2 `bare-except-pass` hits.**
   `WorkflowStatus` and `StepStatus` are `StrEnum`s, so the comparisons in `ui/pages/activity.py`,
   `ui/pages/home.py`, `ui/pages/my_automations.py` and `ui/shell.py` now read the enum values.
   The two bare passes are display-only fallback (`ui/components/formatting.py`) and the
   value-pattern fallback to keyboard typing (`integrations/windows_desktop.py`); both already
   return or show the real result, so both are accepted with reasons.

3. **Defer mypy and mutmut.** No gate is blocked; a type checker needs a clean baseline first;
   `mutmut` needs `fork()` so it is CI-only; a new dependency needs owner review. Start trigger:
   a baseline mypy run in a scratch branch before the next release decision.

4. **Keep PR #112 open and DEFER.** G2 is not called, G5 has 0 participants, and the release
   conditions are unmet; a rebase now would give a green CI run without gate evidence.

## Files changed

- `ui/pages/activity.py`, `ui/pages/home.py`, `ui/pages/my_automations.py`, `ui/shell.py` (status comparisons)
- `tests/test_gate_freeze_docs.py` (accept an explicit "None" code-after-freeze paragraph)
- `docs_recovery/GATE_FREEZE.md`, `docs/RUN_SHEET_G2.md`, `docs/RUN_SHEET_G3.md`, `docs/RUN_SHEET_G4.md`
- `tasks/TASK-025.md`, `tasks/TASK-026.md`, `tasks/TASK-040.md`
- `docs_recovery/NEXT_WINDOW_PLAN.md`, `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`
- `docs/defect-analysis.md`, `docs/STATE.md`, `docs/PLAN.md`
- `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, `docs_recovery/EVIDENCE.md`,
  `docs_recovery/D4_RELEASE_DECISION.md`, `docs_recovery/USER2_TASKS.md`, `docs_recovery/USER3_TASKS.md`
- `docs_recovery/DAILY_LOG.md`, `docs/ai_engineering_log.md`

## Forbidden

- No gate row moves; no G2/G3/G4/G5 result is claimed.
- No real-desktop run; no `--fake` output is called evidence.
- No change to release PR #112's branch or merge state.

## Acceptance commands (run on the frozen head `ad54891`)

```
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/accept_notepad.py --fake
.venv/Scripts/python.exe scripts/accept_second_app.py --fake
.venv/Scripts/python.exe scripts/accept_f1.py --fake
.venv/Scripts/python.exe scripts/accept_repair.py --fake
.venv/Scripts/python.exe scripts/probe_policy_bypass.py
.venv/Scripts/python.exe scripts/probe_consent.py
.venv/Scripts/python.exe scripts/g1_review.py
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
.venv/Scripts/python.exe scripts/scan_defect_patterns.py
```

Expected: full suite `1686 passed, 6 skipped`; four fake reports `PASS` with
`acceptance_claim: false`; `REFUSED`; `0 network calls / 1 network call`; `g1_review.py` exit 0;
Ruff clean; scan `hits: 2` (both accepted and explained).
