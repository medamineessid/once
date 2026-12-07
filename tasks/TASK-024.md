# TASK-024 — make the F1 harness launch and close only its own window

## Status (2026-12-07, implementation pass)

Implemented on branch `pilot/u1-f1-harness-launch` (this pass):
- `scripts/accept_f1.py` now exposes a `launch(scratch, fake)` hook that starts
  `C:\Windows\System32\charmap.exe`, waits (up to 20 s) for the visible window and
  returns the discovered window title, or stops the process and fails.
- Fake mode builds the workflow from a fake window title and cleans up nothing.
- The real workflow drives focus, click, double-click, right-click, scroll,
  keys, type and shortcut on the discovered window.
- The harness never runs steps before the launch window is known; cleanup stops
  only the process it started.
- A real run on 2026-12-07 (Character Map) returned `status: PASS`, run
  `SUCCEEDED`, `acceptance_claim: false`, exit 0; the started process was stopped
  afterwards (no leftover process).
- The click still targets the invokable button (`automation_id=103`); clicking
  the editor itself remains with User 2 via issue #96.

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
   the harness cannot prove it started a separate process/window; in the
   implemented version the harness launches its own process and fails (cleaning
   up) when the window does not open in time, before any step runs.
4. Target the launched window by the discovered title **or** its
   `process_id`; never hard-code `Untitled - Notepad`. Do not match a window by
   executable alone when more than one instance exists. The fake path uses a
   fake window title and must not assume `Untitled - Notepad`.
5. End-of-run cleanup closes only the PID the harness started, in a `finally`
   block, even when a step fails. Never use `taskkill /IM`, never close by
   executable name, never attach to another instance.
6. Keep the F1 vocabulary exercised: focus, click (a `Button` such as
   `automation_id=103`), double-click/right-click/scroll (grid
   `automation_id=108`), press keys, type text (Edit `automation_id=104`), and
   shortcut. Note in the report that clicking an `Edit` is covered by the
   separate provider issue (#96), not by this tour.
7. `--fake` stays green and prints `acceptance_claim: false`. The fake launcher
   and fake desktop actions must prove the wiring without a real window.
8. A real run starts the tour app itself, waits for the window, drives the steps,
   and stops only the started process. Do not capture the full desktop.

## Files allowed

- `scripts/accept_f1.py`
- `scripts/accept_common.py` (only the smallest launch/cleanup hook)
- `tests/test_accept_harness.py`

Do not edit `integrations/`, `engine/`, `ui/`, `recorder/`, or the provider
click guard. Do not edit `docs/ai_engineering_log.md` or `docs_recovery/`.

## Tests

Covered by the existing fake-harness suite plus the new launch tests:

- `test_harness_fake_run_prints_a_clear_json_report[accept_f1.py-PASS]`
- `test_accept_f1_workflow_matches_the_step_schema`
- `test_accept_f1_has_every_required_execution_method`
- `test_accept_f1_fake_launch_returns_a_valid_workflow_and_noop_cleanup`
- `test_accept_f1_fake_workflow_has_no_hard_coded_window_title`
- `test_accept_f1_real_launch_targets_the_window_it_started`

## Acceptance

- The five tests pass; `pytest -q` and Ruff are green.
- A fake run prints `PASS` with `acceptance_claim: false`.
- A real run, only on a clean desktop, prints each step result and exits 0;
  the launched app is gone afterwards and no other app was touched.
- G2 is **not** called by the implementer. The owner records the real output
  and calls the gate only after the provider click issue is resolved or
  explicitly scoped out.
