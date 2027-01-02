# User 2 tasks — engine, resolver, replay, policy

> **Coding agents — read this first (2026-12-28).** Owner policy: from 2026-12-28, until the
> owner says stop, User 2 and User 3 review each other's work for **everything** they do (not
> only the owner queue), and the daily load is higher to meet the release deadline. Your daily
> minimum: (1) two verdict comments on your owner-queue items (safety first) until the 8 items
> are done; (2) one cross-review verdict on any new User 3 work pushed that day; (3) advance the
> G2 run and the issue #143 data from your PC; (4) the daily line on PR #112 by 18:00. A missed
> daily minimum is a blocker. Never write a verdict for your own user's work. Details:
> `docs_recovery/REVIEW_QUEUE_2026-12-26.md` and `tasks/TASK-043.md`.
>
> **Owner policy (2026-12-28, TASK-044):** the owner stops writing product code and normal docs
> and keeps the gate role. You do not need the owner to start your lane work: order of work,
> branches, your own task briefs, gate runs and verdicts are yours to decide. The owner-only
> list (gate rows, `STATE.md`, `EVIDENCE.md`, `GATE_FREEZE.md`, merges into
> `pilot/integration`, the release, `AGENTS.md`) waits for the owner window: one 60-minute
> window each working day at 17:00 (same clock as the 18:00 daily line). Do not wait for the
> owner unless your item is on the owner-only list. Guardrails: gates first (no new code push
> while a gate run is in flight), the fix author never runs or reviews that gate, one fix round
> per gate. Details: `docs_recovery/REVIEW_QUEUE_2026-12-26.md` and `tasks/TASK-044.md`.
>
> **Owner attention rule (2026-12-29, TASK-045):** the owner keeps all ownership and wants
> only the major items. Routine work — a new task brief, `qa/` and `tests/`, routine docs,
> sync lines in `STATE.md`/`PLAN.md`, an append to the log — needs no owner step: one
> cross-review `APPROVE` from User 3 plus green `CI` and `pr-guards` is enough, and the
> author or the reviewer merges it into `pilot/integration` (never `main`). Major items
> (any PR to `main`; product code; `.github/`, guard and verification scripts; dependencies;
> `AGENTS.md`, run sheets, `EVIDENCE.md`, `GATE_FREEZE.md`, the gate table, gate rows;
> deadline and daily minimum) wait for the owner window. The full lists and the PR #156
> ruling are in `docs_recovery/REVIEW_QUEUE_2026-12-26.md`.
>
> **Document-every-step rule (2026-12-29, TASK-047):** write down every step in
> the same session: what you did, why, the exact command or action, the real
> result, and the next step. This includes failed attempts, reviews, gate runs,
> PRs and merges, and every GitHub issue you open, comment on or close (reason,
> evidence, link in the issue and in the repo record). An undocumented step is
> not finished. Append-only logs keep their old lines.

## Current assignment — balanced remaining lanes (2026-12-26)

**Read this first.** The frozen code head is `ad54891`
(`ad548918de213dd283a82813158cd58f937bcb20`, last code commit `c87bdf4`). It superseded
`421070b`, `6585635`, `e3e6c70`, `fed15d9` and `1ef35e1` before any gate run. **G2 is not
called; G3 Passed 2026-12-22 on `421070b` only; G4 withdrawn; G5 DEFER; release DEFER.** The
balanced plan is `docs_recovery/BALANCE_PLAN_2026-12-26.md`; the task brief is
`tasks/TASK-041.md`. Freeze: `docs_recovery/GATE_FREEZE.md`. G3's re-run on `ad54891` is
required before a release and belongs to User 3.

1. **Run G2 on `ad54891` — external application + the `Edit` click (critical path; no record
   posted).**
   - Sheet: `docs/RUN_SHEET_G2.md`; brief: `tasks/TASK-025.md`.
   - On your own **English** Windows 10/11 PC: `git fetch origin`, then
     `git switch --detach ad54891`; paste `git log -1 --oneline` into the record. Read the
     sheet and brief from `origin/pilot/integration`, not from the checked-out `ad54891` tree.
     Discard any worktree at `6585635` or `421070b`; a run there is void.
   - Pre-checks on `ad54891`: `pytest -q` -> `1686 passed, 6 skipped`; the three
     `accept_*.py --fake` scripts -> `PASS`, `acceptance_claim: false`.
   - Follow the sheet end to end: Notepad record/approve/run, the `Edit` menu click (#96),
     wrong-window/stale/covered refusals, 150% scaling, kill switch, nothing left behind.
   - Paste the record template **verbatim** on PR #112, tag `@medamineessid`, and post your
     daily line. App-window captures only, under 300 KB. Do not edit the gate table or the
     harness. You did not author the code under test, so you may run G2.

2. **Issue #143 on your PC (start-path blocker).** Run the G2 sheet start check
   (`app.py --smoke-test`, `app.py`). If no window opens, post the exit code and the last 10
   lines of `%LOCALAPPDATA%\Once\logs\once.log` on issue #143 / PR #112, then use the sheet's
   recovery order (clear `QT_QPA_PLATFORM`, interactive session, fresh `.venv-g2` from
   `ad54891`). User 3 does the same start check on a clean PC to tell a machine problem from a
   head problem. A start check is not G2 evidence.

3. **Peer review of PR #154 (User 3's history grouping).** Read `ui/pages/activity.py`,
   `ui/components/formatting.py`, `tests/test_activity_page.py`, the six captures under
   `shots/u3-history/`, and the `tasks/TASK-039.md` path collision with the current
   `tasks/TASK-039.md`. Use `docs/REVIEW_PROMPT.md` and post one verdict comment on PR #154:
   APPROVE, REQUEST CHANGES, or ESCALATE. You own the history data shapes and storage, so this
   review is yours. A peer review is not a gate record.

4. **Human review of the owner's work (8 items; queue `docs_recovery/REVIEW_QUEUE_2026-12-26.md`).**
   Review the owner-authored changes since 2026-12-17: R1 TASK-030 editor safety class
   (`e6879b3`); R2 TASK-034 controller wait (`86c5399`); R3 **safety first** TASK-035 approval
   gate and pacing (`ce86190`/`61ad55f`); R4 TASK-036 CI log base (`e82d986`); R5 TASK-038
   defect scan (`51a0371`); R6 TASK-039 G2 head docs (`d54c2f7`); R7 TASK-040 re-freeze and
   triage (`273bc16`); R8 QA-stack owner fixes (`c8678fc`/`2ba6108`). For each item read the
   diff, run the named tests, and post one verdict comment on PR #112 (APPROVE / REQUEST
   CHANGES / ESCALATE) per `docs/REVIEW_PROMPT.md`. The log's `Human review:` lines stay blank
   because the log is append-only; the queue is the record. A verdict is not a gate record.

5. **G5 participants (P1–P2), sessions after the G2 record is read.** Recruit at least two
   people who wrote no code **now**; once the owner reads G2, run 35-minute sessions on a flow
   you did not write (if the flow includes your code, User 3 observes); record rows `P1` and
   `P2` per `docs_recovery/G5_DECISION_PACK.md`; app-window captures only. G5 is blocked until
   then.

6. **G4 is withdrawn (owner decision 2026-12-21).** Do not run `docs/RUN_SHEET_G4.md`.
   Issue #96 closes only after an independent real-desktop `Edit` run (your G2 record).

7. **Standing cross-review and increased daily load (owner policy 2026-12-28; brief
   `tasks/TASK-043.md`).** Until the owner says stop, you review **every** item User 3
   (`@Hedi-Choukeni`) produces — PR, commit, brief, doc change, gate record, review verdict —
   not only PR #154. Post one verdict per item on the PR (or PR #112 for a commit or record)
   per `docs/REVIEW_PROMPT.md` (APPROVE / REQUEST CHANGES / ESCALATE) within one working day.
   Raise your daily target: two queue verdicts per working day (safety item first) until your
   8 queue items are done; one cross-review verdict on new User 3 work; one step on G2 and
   #143; your daily line on PR #112 by 18:00. A missed daily minimum is a blocker. A
   cross-review verdict is not a gate record.

8. **Freedom, fixed owner window and guardrails (owner policy 2026-12-28; brief
   `tasks/TASK-044.md`).** The owner stops writing product code and normal docs and keeps the
   gate role. Decide alone: order of work, branches, your own task briefs, gate runs and
   verdicts, one fix round if the fix is in your lane. Waits for the owner's one 60-minute
   window each working day at 17:00: gate rows, `STATE.md`, `EVIDENCE.md`, `GATE_FREEZE.md`,
   merges into `pilot/integration`, the release, `AGENTS.md`, the freeze, the deadline. Gates
   first: no new code push to `pilot/integration` while a gate run is in flight. The author of
   a fix never runs or reviews that gate; if one user fixes a failed gate, the other user runs
   it; a fix in the other lane goes to the other user, else it waits for the owner window. A
   second gate failure stops that gate and waits for the owner window.

> **Historical:** this file was the two-week plan (2026-11-29) superseded by the closed gate
> sprint `docs_recovery/GATE_SPRINT_PLAN.md` and the 5-day handover plan
> `docs_recovery/NEXT_WINDOW_PLAN.md`; its role and ownership sections still apply.

Status: proposed, 2026-11-29. Owner: **User 2 / `@AzerNaouai`** (mapping agreed 2026-11-30).
Read `PILOT_PLAN.md` §5 (interface contract) and `GUIDELINES.md` before starting.
Baseline commit: `adb385c438307a725b7072cbbbf95a32e7b21847`.

## Role

You own the deterministic engine and the safety boundary:

- the policy and approval gate;
- the resolver wiring and the UIA adapter;
- the F1 replay actions;
- the safety classification;
- the override store and retry-from-step;
- the consent backend.

You do **not** own the recorder capture, the Qt pages, the screenshots, or the acceptance scripts.
You review User 3's data shapes and User 1's evidence.

**Load:** 10 days. **Branch prefix:** `pilot/u2-`. **Daily target:** `pilot/integration`.

## Before D1: confirm the baseline

```text
./.venv/Scripts/python.exe -m pytest -q
```

Expected: `1012 passed, 4 skipped`. The four skips are two real-desktop and two symlink tests.

Confirm the three defects that shape this plan:

```text
grep -n "descriptor=" ai/provider.py
# expected: no match — drafts never attach a descriptor

grep -n -A8 "def _process_name" integrations/uia_adapter.py
# expected: returns the window title, not the process name

sed -n '161,182p' ui/workers.py
# expected: the else branch calls run_workflow with no policy
```

Write the confirmation in `docs_recovery/DAILY_LOG.md` with the exact lines. If a defect is already
fixed, say so and adjust the task.

---

## D1 — U2-1 (0.5 day): contract and baseline

**Goal:** agree on the shapes before writing code.

**Do:**

- [ ] Read `PILOT_PLAN.md` §5.1–§5.10.
- [ ] Create `pilot/u2-safety` from `pilot/integration`.
- [ ] Run the baseline suite and the three defect checks above.
- [ ] Post the confirmed contract in the daily log: event fields, step kinds, target JSON, policy,
      safety classes, override table, consent signature.
- [ ] Raise any disagreement before G0. After G0, a change needs a written note and both owners.

**Acceptance:** G0 checklist complete; the baseline result and defect lines are in the log.

## D1 — U2-2 (0.5 day): close the policy bypass

**Goal:** no mutating desktop step can run through the fallback path.

**Files:** `controller/service.py`, `ui/workers.py`, `tests/test_run_path_policy.py`,
`tests/test_workers.py`.

**Do:**

- [ ] Make `WorkflowService.run_workflow` validate against `READ_ONLY_POLICY` and refuse a mutating
      step. Use `ReplayExecutor(READ_ONLY_POLICY).validate(workflow)` or an equivalent explicit
      check; do not rely on the absence of adapters.
- [ ] Keep `run_desktop_approved` as the only mutating path.
- [ ] In `ui/workers.py`, the `else` branch keeps calling `run_workflow`; the refusal must surface as
      a plain `failed` message, not a traceback.
- [ ] Add `tests/test_run_path_policy.py`:
  - `test_run_workflow_refuses_type_text`
  - `test_run_workflow_refuses_click_without_approval`
  - `test_run_workflow_still_runs_read_only_steps`
  - `test_run_desktop_approved_still_runs_after_approval`
- [ ] Add `tests/test_workers.py::test_worker_refuses_mutating_workflow_without_approval`.
- [ ] Check `scripts/shot_activity_runs.py`; if it uses a mutating workflow, change it to a read-only
      one or to the approved path. Do not leave a script that depends on the bypass.

**Acceptance:** the new tests pass; the full suite is green; the failure message says the automation
changes the desktop and must be reviewed and approved first.

**Evidence:** test output; the `run_workflow` refusal message.

## D2 — U2-3 (0.5 day): consent backend

**Goal:** no recording data leaves the machine unless the caller explicitly allows it.

**Files:** `ai/analyze_recording.py`, `controller/service.py`, `tests/test_consent.py`,
`tests/test_analyze_recording.py`.

**Do:**

- [ ] Add `allow_cloud: bool = False` to `analyze_recording`. When false, return
      `deterministic_recording_provider().analyze(request)` before any provider selection, key read,
      or poster call.
- [ ] When true, keep the existing provider selection, redaction, and fallback.
- [ ] Add `WorkflowService.analyze_recording(request, *, allow_cloud=False)` that delegates. The UI
      must call the service, not the module, once User 3 wires the dialog.
- [ ] Do not persist the consent choice.
- [ ] Tests:
  - `test_no_consent_never_calls_the_poster` (poster raises if called)
  - `test_consent_calls_the_configured_provider`
  - `test_no_key_falls_back_to_local`
  - `test_unknown_provider_falls_back_without_a_request`
  - `test_local_draft_is_valid_even_when_the_cloud_answer_is_invalid`

**Acceptance:** the tests pass; the local path has no network import side effect.

**Evidence:** test output; `docs_recovery/probe_consent.py` output from User 1.

## D2 — U2-4 (0.5 day): safety classes

**Goal:** a click is not automatically destructive; a delete is never automatically performed.

User 3 needs this helper on D4 to build drafts. It is small and pure, so it comes early.

**Files:** new `engine/safety.py`, `engine/workflow.py`, `tests/test_safety_class.py`.

**Do:**

- [ ] Implement a pure `classify_safety(kind, *, element_name=None, key=None,
      preceding_kinds=()) -> SafetyClass`.
- [ ] Rules from `PILOT_PLAN.md` §5.5:
  - read-only kinds → `READ_ONLY`;
  - click/double/right/type/launch → `REVERSIBLE`;
  - a click whose label matches the destructive list → `DESTRUCTIVE`;
  - `PRESS_KEYS` with `delete` or `shift+delete` → `DESTRUCTIVE`;
  - close after a save step → `REVERSIBLE`; close without a save → `DESTRUCTIVE`.
- [ ] Keep the destructive list in one module, case-insensitive, with the recorded UI language
      variants. Add a test that the list is not empty and has no duplicates.
- [ ] Do not weaken the resolver's `DESTRUCTIVE` rule. The fix is to classify correctly, not to
      bypass it.
- [ ] Tests:
  - `test_click_on_save_is_reversible`
  - `test_click_on_delete_is_destructive`
  - `test_close_after_save_is_reversible`
  - `test_close_without_save_is_destructive`
  - `test_delete_key_is_destructive`
  - `test_scroll_and_focus_are_read_only`
  - `test_a_destructive_step_stops_without_an_ask_callback`

**Acceptance:** a Save click resolves and acts; a Delete click stops with "needs confirmation"; the
tests fail if every click is classified `DESTRUCTIVE`.

**Evidence:** test output; a table of the classifications in the log.

## D3 — U2-5 (1 day): descriptors and the process-clue defect

**Goal:** a recorded click carries a re-resolvable descriptor, and the resolver does not disqualify
the right window.

**Files:** `integrations/uia_adapter.py`, `tests/test_uia_adapter.py`,
`tests/test_recording_provider.py`.

**Do:**

- [ ] Fix `UiaTargetAdapter._process_name()`. It currently returns the window title. Either:
  - return the real process name (add `process_name()` to `UiaSurface` and implement it in
    `PywinautoSurface` without a new dependency), or
  - return `None` so no `PROCESS` clue is emitted, and document why.

  The second is the safe interim choice. The test must prove that a recorded descriptor with
  `PROCESS=notepad.exe` is not disqualified by a window titled `Untitled - Notepad`.
- [ ] Confirm `descriptor_from_event` refuses a password field and an element with no identity clue.
- [ ] Add tests:
  - `test_a_recorded_notepad_click_descriptor_does_not_disqualify_the_window`
  - `test_a_moved_control_is_found_by_identity`
  - `test_a_renamed_control_stops_instead_of_guessing`
  - `test_descriptor_from_event_returns_none_for_password`
  - `test_descriptor_from_event_returns_none_without_identity`
  - `test_descriptor_clues_are_independent_groups`
- [ ] Do not edit `ai/provider.py`; User 3 wires `descriptor_from_event` into the draft in U3-5.
      Send User 3 the exact call signature.

**Acceptance:** the resolver can score a candidate for a recorded click without an app-scope
mismatch. The test fails on the old `_process_name`.

**Evidence:** test output; a one-line note in the log explaining which fix was chosen.

## D4 — U2-6 (1 day): wire smart replay into the approved path

**Goal:** an approved run uses the resolver by default; the flag is a kill switch, not a hidden
opt-in.

**Files:** `controller/service.py`, new `integrations/smart_replay_provider.py` (or
`controller/smart_replay.py`), `tests/test_smart_replay_wiring.py`.

**Do:**

- [ ] Implement a composite `SmartReplayProvider`:
  - `handles(step)` is true only when `step.descriptor` is not None, the kind is supported by the
    UIA adapter, and the target JSON has a window title.
  - `run_step(step, cancel_check)` builds `PywinautoSurface(step.target)`, `UiaTargetAdapter(...)`,
    and `SmartReplay(adapter, options)`, then delegates.
  - `options` is enabled by default, `unattended=False`, `ask_user=None`. An ambiguous or
    destructive step stops; the repair panel handles it.
  - `ONCE_SMART_REPLAY=0` disables it; any other value (including unset) enables it for approved
    runs.
- [ ] Pass the provider in `WorkflowService.run_desktop_approved` to `_desktop_replay.execute`.
- [ ] Do not pass it to `run_replay` or `run_workflow`.
- [ ] Tests:
  - `test_approved_run_uses_smart_replay_by_default`
  - `test_env_zero_disables_smart_replay`
  - `test_step_without_descriptor_uses_the_deterministic_adapter`
  - `test_step_without_window_title_declines_smart_replay`
  - `test_ambiguous_target_stops_without_clicking`

**Acceptance:** a hand-built workflow with a descriptor and a fake adapter resolves and acts; the
same workflow with `ONCE_SMART_REPLAY=0` uses the old adapter; no descriptor uses the old adapter.

**Evidence:** test output; a log line naming the provider chosen for a step.

## D5 — U2-7 (1 day): double-click and right-click

**Goal:** two new replay kinds with policy, validation, and refusal tests.

**Files:** `engine/workflow.py`, `engine/replay.py`, `integrations/windows_desktop.py`,
`integrations/uia_adapter.py`, `tests/test_replay.py`, `tests/test_desktop_engine.py`,
`tests/test_uia_adapter.py`.

**Do:**

- [ ] Add `DOUBLE_CLICK_UI_ELEMENT` and `RIGHT_CLICK_UI_ELEMENT` to `StepKind`.
- [ ] Validate the target JSON shape; a missing window or element is refused before execution.
- [ ] Add both to `MUTATING_DESKTOP_KINDS`; the approval gate then covers them.
- [ ] Add `double_click_element` and `right_click_element` to the `DesktopActions` protocol and
      `PywinautoDesktopActions`.
  - Double-click: verify the element, then two left clicks at its centre within the system
    double-click time; or `double_click_input()` if available.
  - Right-click: verify the element, then one right click at its centre. Do not invoke the element.
- [ ] Add both to `UIA_STEP_KINDS` and to `UiaTargetAdapter._attempts_for`; add
      `double_click_point`/`right_click_point` to `UiaSurface` and `PywinautoSurface`.
- [ ] Tests:
  - `test_double_click_is_performed_twice_at_the_target`
  - `test_right_click_opens_the_context_menu_without_invoking`
  - `test_double_click_requires_approval`
  - `test_right_click_is_refused_by_the_read_only_policy`
  - `test_double_click_without_a_target_is_rejected_before_execution`

**Acceptance:** the fake surface records exactly two left clicks and one right click; the read-only
policy refuses both; the approval gate allows both.

**Evidence:** test output; a real-desktop double-click and right-click run on D6, before G2.

## D6 — U2-8 (1 day): scroll, expanded keys, focus

**Goal:** the rest of F1, with bounded parameters and a key grammar that cannot send OS-level
combinations.

**Files:** `engine/workflow.py`, `engine/replay.py`, `integrations/windows_desktop.py`,
`integrations/uia_adapter.py`, `tests/test_keys.py`, `tests/test_replay.py`,
`tests/test_cancel_f1.py`.

**Do:**

- [ ] Add `SCROLL_UI_ELEMENT`, `PRESS_KEYS`, `FOCUS_WINDOW` to `StepKind` and
      `MUTATING_DESKTOP_KINDS`.
- [ ] Key grammar:
  - `ALLOWED_KEY_NAMES` exactly as in `PILOT_PLAN.md` §5.3.
  - `ALLOWED_MODIFIERS = ("ctrl", "alt", "shift")`.
  - One key, up to three modifiers, max length 32.
  - Refuse `win`, `alt+f4`, `alt+tab`, `ctrl+alt+delete`, `ctrl+shift+escape` by name.
  - Reject an empty key, a multi-character key that is not named, and duplicate modifiers.
- [ ] Scroll: direction in `up/down/left/right`, notches 1–10. Use UIA ScrollPattern first, then a
      bounded wheel at the element centre. Refuse if the element has no scroll pattern and no
      usable point.
- [ ] Focus: resolve by title and/or process; if more than one window matches, refuse. `set_focus`,
      then verify the foreground handle.
- [ ] Tests:
  - `test_key_grammar_accepts_ctrl_end`
  - `test_key_grammar_accepts_f5`
  - `test_key_grammar_rejects_win_r`
  - `test_key_grammar_rejects_alt_f4`
  - `test_key_grammar_rejects_duplicate_modifiers`
  - `test_scroll_notches_are_bounded`
  - `test_scroll_direction_is_validated`
  - `test_focus_ambiguous_window_fails_closed`
  - `test_focus_verifies_the_foreground_window`
  - `test_cancel_between_scroll_and_click` (cancel is observed before the next step starts; the run
    is `CANCELLED`, not `FAILED`)

**Acceptance:** the grammar tests pass; scroll and focus fail closed on bad input; the policy matrix
includes all three.

**Evidence:** test output; the grammar table in the log.

## D7 — U2-9 (0.5 day): override storage

**Goal:** a picked target survives a restart and is invalidated when the workflow changes.

**Files:** `storage/database.py`, new `storage/overrides.py`, `tests/test_overrides.py`.

**Do:**

- [ ] Add a migration for `target_overrides` exactly as in `PILOT_PLAN.md` §5.7.
- [ ] Implement `OverrideStore`:
  - `put(workflow_id, fingerprint, step_id, descriptor, source) -> str`
  - `get(workflow_id, fingerprint, step_id) -> StepDescriptor | None`
  - `delete(workflow_id, step_id) -> bool`
  - `list_for_workflow(workflow_id) -> tuple[OverrideRecord, ...]`
- [ ] Serialize the descriptor with the existing clue format; validate on read; a corrupt row is
      ignored with a logged warning, not a crash.
- [ ] Tests:
  - `test_override_round_trips_across_a_restart`
  - `test_a_changed_workflow_fingerprint_invalidates_the_override`
  - `test_a_corrupt_override_is_ignored_not_applied`
  - `test_delete_removes_only_the_selected_step`

**Acceptance:** the four tests pass; the migration backs up an existing database as the other
migrations do.

**Evidence:** test output; the migration test line.

## D7 — U2-10 (0.5 day): retry from the failed step

**Goal:** the pilot's thesis: repair, retry from the step, fresh approval, honest history.

**Files:** `engine/workflow.py`, `controller/service.py`, `storage/history.py`,
`tests/test_repair.py`.

**Do:**

- [ ] Add `start_at_step_id: str | None = None` and `overrides: Mapping[str, StepDescriptor] | None
      = None` to `WorkflowRunner.run`.
  - Apply overrides with `dataclasses.replace(step, descriptor=override)` before execution.
  - Steps before the start are `SKIPPED` with "Not repeated: completed in an earlier run."
  - An unknown step ID raises `WorkflowValidationError` before any action.
  - Record `override_applied=<id>` in the step evidence.
- [ ] Add `WorkflowService.repair_step(workflow, step_id, descriptor, source) -> Workflow` that
      replaces the descriptor, validates, and returns a new workflow.
- [ ] Add `WorkflowService.retry_from_step(approval, failed_run_id, step_id, overrides)`:
  - build the updated workflow;
  - call `approve_desktop_workflow` again;
  - run with `start_at_step_id` and the override;
  - write the `repairs` row;
  - return the run.
- [ ] A retry without a fresh approval is refused. A retry of a workflow whose fingerprint changed
      is refused with a plain message.
- [ ] Tests:
  - `test_retry_starts_at_the_failed_step`
  - `test_prior_steps_are_marked_not_repeated`
  - `test_retry_requires_a_fresh_approval`
  - `test_retry_refuses_a_stale_override`
  - `test_history_links_failed_repair_and_retry`
  - `test_retry_survives_a_restart`

**Acceptance:** the six tests pass; the retry report never claims a prior step ran.

**Evidence:** test output; a JSON run report with the skipped prior steps and the override evidence.

## D8 — U2-11 (1 day): integration, part 1

**Goal:** the engine works through the real UI, and the second app is attempted.

**Do:**

- [ ] Pair with User 3 on the repair panel wiring; fix interface mismatches in the controller, not
      in the UI.
- [ ] Run the repair acceptance with User 1 on D9, after G3.
- [ ] Start `scripts/accept_second_app.py` with User 1. Fix resolver gaps only when they are general
      (identity clues, process scope, window binding), never with an app-name branch.
- [ ] If a gap cannot be fixed generally, write the exact failing step in `KNOWN_LIMITS.md`. That is
      a boundary, not a bug to hide.
- [ ] Re-run the full suite after every merge.

**Acceptance:** the repair loop works through the GUI; the second app is attempted and the failing
step, if any, is documented.

## D9 — U2-12 (1 day): integration, part 2

**Goal:** G4 is called with evidence, not hope.

**Do:**

- [ ] Finish the second-app fixes or the boundary documentation.
- [ ] Re-run the F1 tour and the repair loop after the integration merges.
- [ ] Fix any regression found by User 1's acceptance. A regression blocks G4.
- [ ] Run the full suite and the coverage report.
- [ ] Write `docs_recovery/evidence/u2-summary.md` for the tasks completed so far.

**Acceptance:** G4 evidence is ready for User 1's independent run on D10; the suite is green; the
summary is current.

## D10 — U2-13 (1 day): build, suite, evidence, handoff

**Do:**

- [ ] Run `./.venv/Scripts/pyinstaller.exe once.spec --noconfirm`; fix hidden imports for the new
      modules.
- [ ] `dist/Once/Once.exe --smoke-test --data-dir <temp>` exits 0.
- [ ] Full suite: `./.venv/Scripts/python.exe -m pytest -q`.
- [ ] Coverage: `--cov=engine --cov=storage --cov=controller --cov-report=term-missing`; report the
      real number.
- [ ] Finish `docs_recovery/evidence/u2-summary.md`: each task, test, result, level, commit.
- [ ] Handoff note: what is not done, which P1 items were cut, and the exact failing boundary.

**Acceptance:** the suite is green, the build launches, and every P0 engine row has evidence.

---

## PR sequence

| PR | Branch | Contents | Gate |
| --- | --- | --- | --- |
| 1 | `pilot/u2-safety` | bypass fix + tests | G1 |
| 2 | `pilot/u2-consent` | consent backend + tests | G1 |
| 3 | `pilot/u2-safety-class` | `engine/safety.py` + tests | G1/G2 |
| 4 | `pilot/u2-descriptors` | process-clue fix + descriptor tests | G2 |
| 5 | `pilot/u2-smart-replay` | composite provider + default-on | G2 |
| 6 | `pilot/u2-actions-1` | double + right click | G2 |
| 7 | `pilot/u2-actions-2` | scroll + keys + focus | G2 |
| 8 | `pilot/u2-overrides` | migration + store | G3 |
| 9 | `pilot/u2-retry` | retry engine + history | G3 |
| 10 | `pilot/u2-integration` | fixes from the real runs | G4 |

Each PR: one logical change, green suite, evidence, and a second reviewer.

## Definition of done

- [ ] Every P0 engine row in `PILOT_REQUIREMENTS.md` has a test at the stated level.
- [ ] The bypass and consent probes refuse.
- [ ] Smart replay is on by default for approved runs and off for the fallback.
- [ ] All F1 kinds have a policy entry, an executor, a safety class, and a refusal test.
- [ ] A retry cannot run without a fresh approval.
- [ ] The full suite is green and the build launches.
- [ ] `docs_recovery/evidence/u2-summary.md` is complete.
