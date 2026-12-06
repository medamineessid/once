# Safety note — the `ui/workers.py:161-182` run path that bypasses `ReplayPolicy`

Read-only analysis of commit `adb385c438307a725b7072cbbbf95a32e7b21847` (2026-11-27).
No repository file was changed. **This note describes the path; it does not fix it and does
not recommend a fix.**

## 1. The branch

`WorkflowWorker.run` selects one of three controller calls (`ui/workers.py:160-182`):

| Condition | Call | Policy applied |
| --- | --- | --- |
| `self._desktop_approval is not None` | `WorkflowService.run_desktop_approved` (`ui/workers.py:161-167`) | `DESKTOP_EXECUTION_POLICY` inside `ReplayExecutor` (`engine/desktop.py:29-32`, `engine/replay.py:147`) |
| `elif self._replay` | `WorkflowService.run_replay` (`ui/workers.py:168-174`) | `READ_ONLY_POLICY` inside `ReplayExecutor` (`engine/replay.py:45`, `:101-114`) |
| `else` | `WorkflowService.run_workflow` (`ui/workers.py:175-180`) | **none** — no `ReplayPolicy` object is constructed or checked |

The `else` branch is the subject of this note.

## 2. Call chain

```
ui/workers.py:176-180
  -> WorkflowService.run_workflow            controller/service.py:315-331
     -> WorkflowRunner.run                   engine/workflow.py:1065-1148
```

`WorkflowRunner.run` calls `self.validate(workflow)` at `engine/workflow.py:1080`, so the
workflow-model validator still applies. It does **not** call `ReplayExecutor.validate`
(`engine/replay.py:101-114`), which is where `ReplayPolicy.allowed_kinds` and
`ReplayPolicy.max_steps` are enforced.

## 3. What the branch can do

- **Validate the workflow model.** Step IDs, known `StepKind` values, duplicate IDs, the
  100-step bound (`engine/workflow.py:19-25`), and per-kind target rules
  (`engine/workflow.py:948-1063`) are checked before the loop starts.
- **Run engine-local steps.** `REPORT` returns `OBSERVED`, `FAIL` returns `FAILED`, and an
  empty workflow finishes `OBSERVATION_ONLY` (`engine/workflow.py:1297-1300`;
  `_final_status` at `:277-295`).
- **Run path/file-text checks only if a caller supplies `allowed_root`.** The checks return
  `INCONCLUSIVE` when the root is `None` (`engine/workflow.py:1338-1345` for
  `VERIFY_FILE_TEXT`, `:1421-1428` for `INSPECT_PATH`/`VERIFY_PATH_EXISTS`). The worker's
  `else` call does **not** pass `self._allowed_root` (`ui/workers.py:176-180`), so through
  `WorkflowWorker` these steps are `INCONCLUSIVE`.
- **Apply retries, cancellation, and skipped-step reporting** (`engine/workflow.py:1096-1222`).
- **Persist the run and its step results** when the service has history configured
  (`controller/service.py:329-330`).
- **Run up to 100 steps**, because `MAX_WORKFLOW_STEPS = 100` applies
  (`engine/workflow.py:19-25`), not the replay policy's `max_steps = 20`
  (`engine/replay.py:41`).

## 4. What the branch cannot do

- **It cannot perform desktop or browser actions.** `run_workflow` passes no
  `desktop_actions`, `browser_actions`, `window_inspector`, or `ui_element_inspector` to
  `WorkflowRunner.run` (`controller/service.py:323-328`). The runner's dispatch returns
  `INCONCLUSIVE` when the adapter is `None` (`engine/workflow.py:1273-1296`).
  Probe output (command in §8):

  ```
  TYPE_TEXT, no adapters: run=FAILED step=INCONCLUSIVE
  message=No desktop interaction provider was configured, so this action could not run.
  Nothing was changed on the desktop. after 1 attempt(s).
  ```

- **It cannot read or verify paths through `WorkflowWorker`.** The worker does not pass
  `allowed_root` in the `else` branch (`ui/workers.py:176-180`). Probe output:

  ```
  INSPECT_PATH, no allowed_root: run=FAILED step=INCONCLUSIVE
  message=No authorized folder was provided for this path check. after 1 attempt(s).
  ```

  The same call succeeds when a caller passes `allowed_root` directly:
  `INSPECT_PATH, allowed_root supplied directly: run=SUCCEEDED step=VERIFIED`.

- **It does not consult smart replay.** `run_workflow` passes no `smart_replay` provider
  (`controller/service.py:323-328`); the runner only consults one when it is not `None`
  (`engine/workflow.py:1235-1236`). The app path does not read `ONCE_SMART_REPLAY` at all
  (`engine/smart_replay.py:49`, `:89-101`; `docs/STATE.md:25`).

- **It does not arm the kill switch.** Only `run_desktop_approved`
  (`controller/service.py:461-467`) and `run_replay` (`:517-523`) start it.

- **It does not perform the one-time application-approval step.** Only `save_approved`
  (`controller/service.py:362`) and `run_desktop_approved` (`:460`) call
  `approve_workflow_applications`.

- **It does not clean up launched applications or browsers.** `run_desktop_approved` has
  the `finally` cleanup (`controller/service.py:481-489`); `run_workflow` has no
  equivalent.

- **It does not reject a mutating workflow up front.** A `TYPE_TEXT` workflow sent through
  `run_workflow` is not refused with "Replay does not allow these step kinds"; it is
  validated, the step returns `INCONCLUSIVE`, and the run ends `FAILED`. The policy path
  refuses it before execution. Probe output:

  ```
  TYPE_TEXT through run_replay: REFUSED: Replay does not allow these step kinds: TYPE_TEXT.
  ```

- **It does not enforce the replay policy's 20-step bound.** The workflow-model bound of
  100 steps applies instead (`engine/workflow.py:19-25` vs `engine/replay.py:41`).

## 5. How the branch is reached

- **My automations (default shell).** `_run_row` asks the approval panel
  (`ui/pages/my_automations.py:522`). The panel returns `True` when
  `requires_desktop_approval` sees a mutating kind (`ui/components/approval_panel.py:141-149`;
  `engine/desktop.py:60-65`). A mutating workflow waits for the panel and then runs through
  `run_desktop_approved` (`:551-558`). A non-mutating workflow calls
  `_start_run(workflow)` with `approval=None` (`:528-529`), and `_start_run` builds
  `WorkflowWorker(..., desktop_approval=None)` (`:565-574`), so `replay=False` and the
  `else` branch runs.

- **Editor.** `_run_clicked` shows the approval panel for a workflow that needs desktop
  approval (`ui/pages/editor.py:329-332`); `_approve_and_run` emits a `DesktopApproval`
  (`:334-343`). A non-mutating workflow emits a plain `Workflow` (`:332`), which reaches
  `ui/shell.py:445-459` and the `else` branch.

- **Classic window (`--classic`).** `_run` passes `replay=True`
  (`ui/main_window.py:287-291`); `_run_demo` uses the bare path (`:314-315`); `_start_run`
  defaults `replay=False` (`:317-322`). The classic window also hosts
  `ProposalReviewPanel` (`ui/main_window.py:195`), which the default shell does not.

- **Any caller of the public service method.** `WorkflowService.run_workflow` is public and
  is called directly by `scripts/shot_activity_runs.py:49-51` (with an `allowed_root`, but
  still no adapters) and by tests. A caller can pass a mutating workflow; the runner will
  return `INCONCLUSIVE` for the OS steps because the service injects no adapters.

## 6. Why the practical blast radius is limited today

The branch is a policy bypass, but not currently a mutation path:

- `run_workflow` does not inject any OS adapter (`controller/service.py:323-328`), so
  desktop/browser steps cannot execute (`engine/workflow.py:1273-1296`).
- The default-shell call sites that use the `else` branch are the ones the approval panel
  or editor gate classifies as non-mutating (`ui/pages/my_automations.py:522-529`;
  `ui/pages/editor.py:329-332`).
- The branch still validates the workflow model (`engine/workflow.py:1080`) and still
  records the run (`controller/service.py:329-330`).

The safety is therefore **structural, not policy-enforced**: it depends on the current
service wiring, not on a `ReplayPolicy` check in the branch. The branch itself does not
assert that the workflow is read-only.

## 7. What the tests cover

- `tests/test_workers.py` covers a `REPORT` workflow, history from the worker thread, and an
  invalid workflow. It does **not** assert that a mutating workflow is refused on the
  `else` branch.
- `tests/test_replay.py::test_replay_rejects_unallowlisted_actions` and
  `::test_replay_policy_rejects_unsupported_execution` cover the policy path, not the
  `else` branch.
- `tests/test_b1_run_events.py` uses a `SimpleNamespace(run_workflow=...)` fake to test
  event delivery (`tests/test_b1_run_events.py:248-249`, `:283-284`); it does not test
  policy.

## 8. Commands used for this note

```text
$ PYTHONDONTWRITEBYTECODE=1 ./.venv/Scripts/python.exe docs_recovery/probe_run_path.py
== service.run_workflow (what ui/workers.py:176 calls) ==
TYPE_TEXT, no adapters: run=FAILED step=INCONCLUSIVE message=No desktop interaction provider was configured, so this action could not run. Nothing was changed on the desktop. after 1 attempt(s).
INSPECT_PATH, no allowed_root: run=FAILED step=INCONCLUSIVE message=No authorized folder was provided for this path check. after 1 attempt(s).
INSPECT_PATH, allowed_root supplied directly: run=SUCCEEDED step=VERIFIED message=Path inspected.

== service.run_replay (the policy-gated path the worker skips) ==
TYPE_TEXT through run_replay: REFUSED: Replay does not allow these step kinds: TYPE_TEXT.
```

The probe is at `docs_recovery/probe_run_path.py`; it writes only its stdout and a
temporary folder under `docs_recovery/`.

## 9. Cannot confirm

- **Whether the `else` fallback is deliberate.** No docstring or decision record states why
  `run_workflow` is the fallback for a non-approved, non-replay run. The code is clear; the
  intent is not documented.
- **Whether a future caller will keep the adapter wiring unchanged.** This note describes
  commit `adb385c`; it cannot speak for later commits.

---

## 2026-11-29 update — decisions taken, not yet implemented

The analysis above is still the accurate description of `adb385c`. The following decisions are now
part of the pilot. They are **decisions and task assignments**, not claims that the code is fixed.
The owners and gates are in `PILOT_PLAN.md`; the acceptance tests are in `PILOT_REQUIREMENTS.md`.

### D-S1 — Close the `run_workflow` bypass

- **Decision:** `WorkflowService.run_workflow` validates against `READ_ONLY_POLICY` and refuses any
  mutating step. `run_desktop_approved` remains the only path that can execute a mutating desktop
  step.
- **Reason:** the current safety is structural (no adapters injected), not policy-enforced. A future
  caller or a wiring change would turn the fallback into a mutation path.
- **Owner:** User 2. **Gate:** G1. **Test:** `tests/test_run_path_policy.py`.
- **Evidence:** `scripts/probe_policy_bypass.py` prints `REFUSED`.

### D-S2 — Per-use cloud consent

- **Decision:** `analyze_recording` defaults to `allow_cloud=False` and uses the local deterministic
  provider. Cloud analysis requires a per-use dialog that names the provider, the endpoint, and the
  data sent. The choice is not persisted.
- **Reason:** the default shell calls `analyze_recording` directly (`ui/shell.py:578`), and the
  function selects a provider and reads a key without a consent parameter. External key
  configuration is not the same as per-use consent.
- **Owner:** User 2 (backend), User 3 (dialog). **Gate:** G1/G4.
- **Test:** `tests/test_consent.py`, `tests/test_consent_ui.py`.
- **Evidence:** `scripts/probe_consent.py` shows zero poster calls without consent.

### D-S3 — Explicit safety classes

- **Decision:** every step carries a safety class. Clicks, double-clicks, right-clicks, typing, and
  launching are `REVERSIBLE` after workflow approval. Delete-like labels, the `delete` key, and a
  close without a preceding save are `DESTRUCTIVE` and always stop. Scroll and focus are
  `READ_ONLY`.
- **Reason:** the current default derives `DESTRUCTIVE` for every non-read-only kind, so the
  resolver stops on every click. That makes "repeat what the user did" impossible while adding no
  real safety: the approval already covers the workflow. The genuine risk is a delete-like action,
  not a click on Save.
- **Owner:** User 2. **Gate:** G1. **Test:** `tests/test_safety_class.py`.
- **Note:** the resolver's `DESTRUCTIVE` rule is not weakened. It is applied to the right steps.

### D-S4 — Retry requires a fresh approval

- **Decision:** repairing a target produces a new workflow; retrying from the failed step calls
  `approve_desktop_workflow` again and shows the new target before the run. A retry without a fresh
  approval is refused. A changed workflow fingerprint invalidates the stored override.
- **Reason:** a repaired target redirects a click. The original approval was for the old target.
  Reusing it would let a repair change what the run does without a new human decision.
- **Owner:** User 2 (engine), User 3 (confirmation UI). **Gate:** G3.
- **Test:** `tests/test_repair.py::test_retry_requires_a_fresh_approval`.

### D-S5 — Pick by hotkey, not by clicking

- **Decision:** the repair pick uses `Ctrl+Alt+P` while the cursor is over the control. The pick
  reads the element; it does not click it. A click-to-pick mode is not used because the click may
  activate the control and create an unapproved side effect.
- **Reason:** the repair happens after the run has stopped; a click during the pick would be an
  action outside the approved workflow.
- **Owner:** User 3. **Gate:** G3. **Test:** `tests/test_pick_mode.py`.
- **Refusals:** password fields, elements with no identity clue, and Once's own window.

### D-S6 — No mid-run ask; stop and repair

- **Decision:** the pilot does not block the worker thread on a question dialog. An ambiguous or
  destructive step stops the run with a plain reason; the repair panel is the asking surface.
- **Reason:** a blocking callback across the Qt worker boundary is hard to cancel and easy to leak.
  The stop-and-repair model is simpler and keeps the kill switch responsive.
- **Owner:** User 3 (panel), User 2 (engine). **Gate:** G3.

### D-S7 — Every new action kind needs all six pieces

- **Decision:** a new action kind is not "done" until it has: a recorder event field or kind, a
  workflow step kind, a policy entry, an executor implementation, a safety class, and a plain review
  sentence — plus success and refusal tests.
- **Reason:** the current gaps (button identity, double-click, scroll) exist because the recorder,
  the workflow, and the executor evolved separately. The six-piece rule prevents a half-wired
  action.
- **Owner:** User 2 and User 3 jointly. **Gate:** every F1 gate.

### D-S8 — Smart replay is the product path, not a hidden flag

- **Decision:** approved desktop runs use the resolver by default. `ONCE_SMART_REPLAY=0` is the kill
  switch. The env-var opt-in is not the product behaviour.
- **Reason:** the product promise is "re-find or stop." A resolver that is off by default cannot
  deliver it, and a user will not set an environment variable.
- **Owner:** User 2. **Gate:** G2. **Test:** `tests/test_smart_replay_wiring.py`.
- **Prerequisite:** fix the missing descriptor and the process-clue defect first. Turning the flag
  on without them would produce a run that stops on every step for the wrong reason.

### What is still not verified

- None of D-S1 to D-S8 is implemented at the time of writing. They are decisions and task
  assignments.
- The blast-radius analysis in §6 is true for `adb385c`. After D-S1, the fallback refusal is
  policy-enforced; the note should be updated with the new test output.
- The consent gate is a code path, not a legal or privacy review. A real cloud deployment needs a
  data-retention and jurisdiction review that this repository cannot provide.
- The safety-class keyword list is a heuristic. It is conservative, but it cannot know what an
  arbitrary button does. The approval gate and the stop-on-destructive rule are the backstop.
