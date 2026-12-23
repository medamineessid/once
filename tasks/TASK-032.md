# TASK-032 — Recorded Win-search/Notepad flow: filter shell noise and keep clean cloud draft

Lane: `engine` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/engine`, `gate/g2` · Size: `M`

## Goal

Make a real recording of "open Notepad, type `hello`, close Notepad" on French
Windows 11 map to three replayable steps (launch, type, close) instead of a
first `FOCUS_WINDOW` on the transient Windows-key search window
(`SearchHost.exe` `Rechercher`), which cannot replay because the Windows key is
never recorded. The fix drops transient shell UI, redundant focus events,
shell lifecycle/title noise and post-close clicks from both the local draft and
the cloud prompt, and stops the cloud-analysis gate from discarding a clean
cloud draft whenever the noisier local draft has more non-REPORT steps. It also
matches Windows 11 French Notepad titles that use an en-dash suffix in relaxed
title matching.

## Files allowed

- `ai/provider.py`
- `ai/analyze_recording.py`
- `integrations/uia_targeting.py`
- `tests/test_recording_provider.py`
- `tests/test_analyze_recording.py`
- `tests/test_windows_desktop.py`
- `docs/ai_engineering_log.md`
- `docs/first_run.md`
- `docs/REAL_DESKTOP_CHECKLIST.md`
- `docs/recording-walkthrough.md`
- `docs/README.md`
- `docs/STATE.md`
- `docs_recovery/DAILY_LOG.md`
- `docs_recovery/HANDOFF.md`
- `docs_recovery/RESUME.md`
- `tasks/TASK-032.md`

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`
- `.github/`, `scripts/`, `ui/`

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
.venv\Scripts\python.exe -m pytest -q tests/test_recording_provider.py tests/test_analyze_recording.py tests/test_windows_desktop.py
.venv\Scripts\python.exe -m pytest -q tests/test_gate_freeze_docs.py tests/test_docs_index.py tests/test_docs_truth.py tests/test_governance_docs.py tests/test_team_plan_docs.py tests/test_check_log_append_only.py
ruff format --check .
ruff check .
```

The full suite runs in CI. Fake or unit output is never gate evidence.

## Screenshots

none — no UI change.

## Out of scope

- No gate claim. G3 stays **Passed 2026-12-22**; G2 stays **not called**; G4 is
  withdrawn; G5 and release stay **DEFER**. The gate-frozen head remains
  `421070b`; a future G2 run needs the owner to re-freeze a new head that
  includes this fix and update the active sheets together
  (`docs_recovery/GATE_FREEZE.md`).
- Old saved workflows are not rewritten. The two test automations made before
  this fix still contain the `SearchHost` step and must be deleted and
  re-recorded.
- No real-desktop replay was run for this fix; it is **tests only** plus the
  owner's read-only inspection of the local recordings and run history.

## Notes

- The owner reported the failure on the real app on 2026-12-22/23; the fix is
  owner-authored (AI-assisted) and disclosed as such. An independent person
  must review it and run any affected gate on a re-frozen head.
- The detailed click-only walkthrough, the owner's 13 check answers and the
  small problems hit are in `docs/recording-walkthrough.md`.
