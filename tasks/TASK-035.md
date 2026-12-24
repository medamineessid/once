# TASK-035 — Confirm destructive steps per run; human-credible replay pacing; name the failed step

Lane: `engine` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/engine`, `lane/ui` · Size: `M`

## Goal

Fix the real-desktop replay failure after visible actions and the robotic replay
speed, generically:

1. **Truthful diagnosis.** The owner's latest run opened Notepad, typed text,
   pressed Ctrl+N, then failed at `Close Notepad` with a generic
   `Automation could not finish. Status: FAILED`. Read-only inspection showed
   the `CLOSE_APPLICATION` step is classified `DESTRUCTIVE`; the runner always
   refused it, and "Confirm the step separately" had no UI or API path. Add an
   explicit, per-run confirmation for named `DESTRUCTIVE` step ids stored on the
   `DesktopApproval` only. Unconfirmed destructive steps still refuse. Smart
   replay's destructive handling is unchanged.
2. **Readable failure.** The editor failure banner now names the failed step and
   shows a plain cleaned reason; My automations run details include the cleaned
   failure reason. The editor approval details use plain words for step kinds,
   not internal names.
3. **Reasonable pacing.** `DESKTOP_STEP_PACING_SECONDS = 0.6` in
   `controller/service.py` is passed to the runner only through
   `run_desktop_approved`; the runner pauses only between successful visible
   mutating desktop steps, not after the last step and not when cancelled. The
   engine default stays `0.0` so existing engine tests do not sleep.

## Files allowed

- `engine/desktop.py`, `engine/replay.py`, `engine/workflow.py`
- `controller/service.py`
- `ui/components/approval_panel.py`, `ui/pages/editor.py`,
  `ui/pages/my_automations.py`, `ui/pages/repair.py`, `ui/shell.py`,
  `ui/strings.py`
- `tests/test_workflow.py`, `tests/test_desktop_controller.py`,
  `tests/test_recording_flow.py`, `tests/test_b2_approval_panel.py`,
  `tests/test_editor_page.py`
- docs listed below

## Files forbidden

- `storage/`, `recorder/`, `ai/`, `integrations/`
- `.github/`, `scripts/`

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
.venv\Scripts\python.exe -m pytest -q tests/test_workflow.py tests/test_desktop_engine.py tests/test_desktop_controller.py tests/test_recording_flow.py tests/test_b2_approval_panel.py tests/test_editor_page.py tests/test_repair_panel.py tests/test_recording_provider.py tests/test_safety_class.py tests/test_smart_replay.py tests/test_close_application.py
.venv\Scripts\python.exe -m pytest -q
ruff format --check .
ruff check .
```

## Screenshots

Affected UI: editor approval panel, My automations approval panel, repair
panel checkboxes, editor failure banner. Capture from the real `app.py` window
path at 100% and 150%, inspect every image, and state what was viewed.

## Out of scope

- No gate claim. G3 stays **Passed 2026-12-22**; G2 stays **not called**; G4 is
  withdrawn; G5 and release stay **DEFER**. The gate-frozen head remains
  `421070b`.
- Old saved workflows and recordings are not rewritten. The owner's existing
  four-step workflow can run once they tick the confirmation for `Close
  Notepad`.
- No arbitrary sleeps and no app-specific hacks; pacing is bounded and generic.

## Notes

- Evidence: owner run `ec5b328b-4cfb-4965-9ae4-ac32a12c6cbb` (and
  `af8a2a2c-7e5d-4b25-a751-752311f69cbf`) on 2026-12-23; steps 0–2 succeeded,
  step 3 `observation-20` FAILED with the destructive refusal message.
- Owner-authored (AI-assisted). Tests only; the real Notepad re-run is the
  owner's next check.
- Visual check at 960×600 required wrapping the editor body in `ScrollPage` and
  splitting the editor actions into two rows to stop overlap/clipping; the
  editor tests (`88 passed`) and captures at 960×600, 1280×800, 1600×1000 and
  150% cover it.
- Status: merged to `pilot/integration` via PR #152 as `2978378` (2026-12-24;
  CI run `51566957515`, SonarCloud and pr-guards passed). Branch commits were
  `ce86190`, `61ad55f`, docs `3de6ede`, CI gate fix `e82d986`. Real-desktop
  re-run remains not verified.
- Checks: original full suite `1674 passed, 6 skipped in 195.89s` (exit 0);
  after merging `pilot/integration` `6ba87f4`: `284 passed, 1 skipped in 20.57s`
  (targeted), `1674 passed, 6 skipped in 282.75s` (full), docs tests
  `63 passed in 6.62s`, Ruff `451 files already formatted` / `All checks passed!`;
  both append-only logs PASS.
- Next real-desktop check (not yet done):
  1. Close the old Once process.
  2. Start Once again (`Once.cmd` or the Desktop shortcut).
  3. Open the saved automation and press **Run**.
  4. Tick `I confirm: step "Close Notepad" may delete or change data.`
  5. Press **Approve and run**.
