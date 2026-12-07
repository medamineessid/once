# TASK-024 — make the F1 harness launch and close only its own window

## Goal

`scripts/accept_f1.py` must not depend on a pre-opened `Untitled - Notepad`
window and must never touch a person’s document. It launches its own scratch
application, targets that exact window/process, and closes only what it
started.

## Facts from the blocked attempt (2026-12-07)

- The real harness expected `Untitled - Notepad`. The desktop had a modified
  Notepad document open, so the focus step failed:
  `The identified window was not found within 5 seconds...`; every later step
  was `SKIPPED`; exit 1. No gate was called.
- `accept_f1.py` has **no** `LAUNCH_APPLICATION` step. The provider’s
  `close_application` refuses any app this run did not launch
  (`registered=false`), so the current harness cannot pass its own close step
  even with a clean Notepad window.
- The click step targets Notepad’s `Edit`. `click_element` refuses `Edit`
  controls by design today; that is a separate provider issue (#96) for User 2. The
  harness must not hide it by calling a failure a pass.
- WordPad is absent on this machine. Character Map (`charmap.exe`) is a
  classic, non-tabbed Win32 dialog. A read-only UIA probe found stable,
  language-independent automation ids: `Edit=104`, `Select=103`, `Copy=102`,
  grid `Pane=108`, window class `#32770`, title localized
  (“Table des caractères” on this French system).

## Required behaviour

1. Launch the tour application from the harness itself (or from a dedicated
   preparation hook in `accept_common.run_harness`), not from a human-opened
   window. Build the steps only after the window exists.
2. Default to Character Map on this machine: it has no user document, opens a
   separate process, and its `Select` button is invokable. Keep Notepad as an
   opt-in only when a tester deliberately opens a dedicated scratch window and
   passes `--window-title`; do not launch stock Notepad beside an existing
   document because modern Notepad may add a tab to that window.
3. Refuse before sending any input when the target app is already running and
   the harness cannot prove it started a separate process/window. The refusal
   must be plain language and must not close the existing instance.
4. Target the launched window by the discovered title **or** its
   `process_id`; never hard-code `Untitled - Notepad`. Do not match a window by
   executable alone when more than one instance exists.
5. End-of-run cleanup closes only the PID the harness started, in a `finally`
   block, even when a step fails. Never use `taskkill /IM`, never close by
   executable name, never attach to another instance.
6. Keep the F1 vocabulary exercised: focus, click (a `Button` such as
   `automation_id=103`), double-click/right-click/scroll (grid
   `automation_id=108`), press keys, type text (Edit `automation_id=104`), and
   close (the launched PID). Note in the report that clicking an `Edit` is
   covered by the separate provider issue (#96), not by this tour.
7. `--fake` stays green and prints `acceptance_claim: false`. The fake launcher
   and fake desktop actions must prove the wiring without a real window.
8. A real run is allowed only when the target app is not already running. It
   opens the app briefly and closes only that instance. Do not capture the full
   desktop.

## Files allowed

- `scripts/accept_f1.py`
- `scripts/accept_common.py` (only the smallest preparation/cleanup hook)
- `tests/test_accept_f1_harness.py` (new)

Do not edit `integrations/`, `engine/`, `ui/`, `recorder/`, or the provider
click guard. Do not edit `docs/ai_engineering_log.md` or `docs_recovery/`.

## Tests (fake only)

- `test_f1_refuses_when_the_target_is_already_running`
- `test_f1_targets_the_window_it_started`
- `test_f1_cleanup_closes_only_its_own_process`
- `test_f1_fake_run_never_claims_acceptance`
- `test_f1_has_no_hard_coded_untitled_notepad_title`

## Acceptance

- The five tests pass; `pytest -q` and Ruff are green.
- A fake run prints `PASS` with `acceptance_claim: false`.
- A real run, only on a clean desktop, prints each step result and exits 0;
  the launched app is gone afterwards and no other app was touched.
- G2 is **not** called by the implementer. The owner records the real output
  and calls the gate only after the provider click issue is resolved or
  explicitly scoped out.
