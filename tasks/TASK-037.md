# TASK-037 — Replace the remaining modal QMessageBox sites outside startup

Lane: `ui` · Difficulty: `small` · Owner review required: `yes` ·
Label: `lane/ui` · Size: `S`

## Goal

Close the remaining row in `docs/gaps-and-risks.md`: no modal `QMessageBox`
call stays outside startup-failure handling. The classic window, the coding
agent proposal review panel, and the acceptance checker dialog showed stock
message boxes. Replace them with the tokenised `ConfirmDialog` or with inline
text, and keep the same safety answers (Cancel is the default answer for both
confirmations).

1. `ui/main_window.py`: "Delete recording" and "Confirm replay" use
   `ui.components.dialog.ConfirmDialog`; `_show_error` writes to the existing
   status label and the log only.
2. `ui/review_view.py`: `_show_error` and `_warn` write to the existing
   message label and the log only.
3. `ui/verifier_dialog.py`: a refused save shows an inline red label with the
   plain reason; a successful save clears it.
4. `app.py` startup-failure `QMessageBox.critical` calls stay: the gap row
   allows startup-failure handling.

## Files allowed

- `ui/main_window.py`, `ui/review_view.py`, `ui/verifier_dialog.py`
- `tests/test_legacy_delete.py`, `tests/test_review_ui.py`
- `docs/gaps-and-risks.md`, `docs/ai_engineering_log.md`,
  `docs_recovery/DAILY_LOG.md`
- `tasks/TASK-037.md`

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `recorder/`
- `app.py`
- `docs/STATE.md` (line limit), `docs/PLAN.md`

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest -q tests/test_legacy_delete.py tests/test_review_ui.py tests/test_ui_text.py tests/test_styles.py
.venv/Scripts/python.exe -m ruff check .
.venv/Scripts/python.exe -m ruff format --check .
```

## Screenshots

- `python app.py --classic --screenshot shots/tmp/modals/classic-100.png` and
  `QT_SCALE_FACTOR=1.5` version, plus `--classic --diagnose` (classic window).
- The changed dialogs cannot be opened by `--screenshot`; they were captured
  with `tmp/capture_modals.py` (ignored) using the real classes:
  `delete-recording.png`, `confirm-replay.png`, `verifier-error.png`,
  `review-warn.png`. All viewed.

## Out of scope

- No change to the approval gate, policy, validator, or safety rules.
- No change to the shell pages (their modals were already migrated).
- No gate state change.

## Notes

- The two `ConfirmDialog` confirmations keep Cancel as the default button and
  fill the destructive "Delete" button; tests assert the dialog text, the
  action label, the Cancel default, and that no run/replay starts without the
  answer.
- Tests only plus viewed dialog captures; no real-desktop run.
- Merged to `pilot/integration` via PR #153 as `943812a` (2026-12-24); PR CI
  run `51631498811` passed in 11m56s with SonarCloud and pr-guards.
