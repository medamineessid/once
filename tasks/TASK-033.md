# TASK-033 — Second recording without restart; double-click launcher

Lane: `engine` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/engine`, `lane/ui` · Size: `S`

## Goal

Fix the owner's report that after one recording, clicking **Start recording**
again only animates and does nothing, so the app must be closed and reopened.
Cause found by code inspection: `RecordingService.stop()` set `_stopping = True`
and cleared it only on failure, never on success. The next `start()` therefore
raised `RuntimeError("A recording is already active.")` until relaunch. Clear
the flag in `finally` so a second recording starts in the same session.

Also make Once easier to open on Windows: add `Once.cmd` (double-click, starts
`app.py` with `.venv\Scripts\pythonw.exe`, no terminal stays open, clear message
when `.venv` is missing), make the old `run-shell.bat` delegate to it, and put a
shortcut on the owner's Desktop. Document both in the README and first-run
walkthrough.

## Files allowed

- `controller/recording.py`
- `tests/test_recording_service.py`
- `tests/test_shell.py`
- `tests/test_launcher.py`
- `Once.cmd`
- `run-shell.bat`
- `.gitattributes`
- `README.md`
- `docs/first_run.md`
- `docs/recording-walkthrough.md`
- `docs/STATE.md`
- `docs/ai_engineering_log.md`
- `docs_recovery/DAILY_LOG.md`
- `docs_recovery/HANDOFF.md`
- `docs_recovery/RESUME.md`
- `tasks/TASK-033.md`

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `integrations/`
- `.github/`, `scripts/`

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
.venv\Scripts\python.exe -m pytest -q tests/test_recording_service.py tests/test_shell.py tests/test_launcher.py
.venv\Scripts\python.exe -m pytest -q tests/test_gate_freeze_docs.py tests/test_docs_index.py tests/test_docs_truth.py tests/test_governance_docs.py tests/test_team_plan_docs.py tests/test_check_log_append_only.py
ruff format --check .
ruff check .
```

The full suite runs in CI. Fake or unit output is never gate evidence.

## Screenshots

none — no app layout or string change; the launcher is a Windows script and a
Desktop shortcut.

## Out of scope

- No gate claim. G3 stays **Passed 2026-12-22**; G2 stays **not called**; G4 is
  withdrawn; G5 and release stay **DEFER**. The gate-frozen head remains
  `421070b`.
- No change to recording content, draft analysis or replay.
- The launcher uses the source checkout and its `.venv`; it does not rebuild or
  replace the old `dist\Once\Once.exe` package.

## Notes

- The owner reported both problems on 2026-12-23 while testing the recording
  fix. The fix and launcher are owner-authored (AI-assisted) and need
  independent review for any gate; no gate is affected.
- Real-desktop confirmation of the second recording and the desktop shortcut is
  the owner's next check; unit tests only until then.
