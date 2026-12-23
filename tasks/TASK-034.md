# TASK-034 — Notepad typing: wait for the launched window; join slow-typing chunks

Lane: `engine` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/engine`, `gate/g2` · Size: `S`

## Goal

Fix the owner's real-desktop run on 2026-12-23 where Once launched Notepad but
did not write text. Two causes found from the saved recording and workflow:

1. Smart replay was enabled (`%LOCALAPPDATA%/Once/smart-replay.json` has
   `{"enabled": true}`). The `LAUNCH_APPLICATION` step returns as soon as the
   process starts. The next `TYPE_TEXT` descriptor step had no wait budget, so
   smart replay looked for the Notepad window immediately, found no candidates,
   and failed with `Nothing was clicked: "Type in Éditeur de texte" could not be
   found in the current view. Nothing was clicked. after 1 attempt(s).` The
   deterministic path already waits up to 5 seconds for its window.
2. Slow typing flushed four `TEXT_INPUT` chunks (`he`, `llo`, ` `, `im alive`)
   on the same Notepad document with changing titles (`Sans titre – Bloc-notes`
   → `*he – Bloc-notes` → `*hello – Bloc-notes`). The draft became four
   `TYPE_TEXT` steps; replay clears the field for each chunk and later titles no
   longer match.

Fix: give a desktop smart-replay descriptor step with no wait budget a bounded
`ELEMENT_PRESENT` wait (5 s, poll 0.2 s), and merge adjacent `TEXT_INPUT`
chunks on the same control/application into one typing step with the first
chunk's window title and the joined text. Old saved workflows are not rewritten;
delete and re-record.

## Files allowed

- `controller/service.py`
- `ai/provider.py`
- `tests/test_desktop_controller.py`
- `tests/test_recording_provider.py`
- `docs/STATE.md`
- `docs/first_run.md`
- `docs/recording-walkthrough.md`
- `docs/ai_engineering_log.md`
- `docs_recovery/DAILY_LOG.md`
- `docs_recovery/HANDOFF.md`
- `docs_recovery/RESUME.md`
- `tasks/TASK-034.md`

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `integrations/`
- `.github/`, `scripts/`, `ui/`

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
.venv\Scripts\python.exe -m pytest -q tests/test_recording_provider.py tests/test_desktop_controller.py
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
  `421070b`.
- Old saved workflows and recordings are not rewritten. The saved
  `Recorded task draft` from the failed run still contains the four split type
  steps; the owner must delete it and record again.
- No change to typing content, redaction, or the non-smart `WindowsDesktopActions`
  type path.
- The failed-run cleanup may still leave Notepad open if a launch stub exits
  before its window appears; that leftover blank Notepad was closed by hand.

## Notes

- Evidence: saved recording `recording-1798025025157686500`, workflow
  `recording-recording-1798025025157686500.json`, failed runs
  `8b770aae-cd34-44f1-85bb-e2735fb0528d` and
  `35414570-6b62-4865-8d99-5c2d4037fc37`, and read-only inspection of the open
  Notepad window after the failure.
- The owner reported this on 2026-12-23; the fix is owner-authored
  (AI-assisted). Tests only; the real Notepad run is the owner's next check.
