# Requirements draft — derived from implemented and tested behaviour

Read-only draft for commit `adb385c438307a725b7072cbbbf95a32e7b21847` (2026-11-27).
No tracked file was changed. Every requirement below is phrased as a property of the system, not as
a user request. The evidence is a file path plus a named automated test or a command output.

## Tag semantics

| Tag | Meaning in this draft |
| --- | --- |
| `[implemented and tested]` | The code path exists and a named automated test exercises it. Tests may use fakes; a live external service is called out separately. |
| `[implemented, untested]` | The code path exists, but no automated test exercises the behaviour (manual evidence may exist). |
| `[not implemented]` | No code path exists at this commit. |

"Tested" means an automated test in `tests/`; it does not mean a real desktop, live Chrome, or live
cloud-analysis run. Those gaps are listed in the last two sections.

## 1. Entry, shell, and startup

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-01 | Once shall start from `python app.py`, open its local SQLite store, and show the shell window by default; `--classic` shall open the older window. | Functional | `app.py:105-241`, `app.py:38`; `tests/test_app_entry.py::test_smoke_test_with_shell_flag_exits_zero`, `::test_smoke_test_with_classic_flag_exits_zero` | `[implemented and tested]` |
| R-02 | The shell shall expose Home, My automations, Activity, Settings, Review, Create automation, and Editor as navigable pages. | Functional | `ui/shell.py:217-223`; `tests/test_shell.py::test_page_navigation_switches_workspace`; `tests/test_app_starts.py::test_every_sidebar_page_can_be_shown` | `[implemented and tested]` |
| R-03 | `--smoke-test` shall build and close the real window without interaction and exit 0. | Functional | `app.py:230-241`; `tests/test_app_entry.py::test_smoke_test_with_shell_flag_exits_zero`, `::test_smoke_test_with_classic_flag_exits_zero` | `[implemented and tested]` |
| R-04 | `--screenshot <path>` and `--diagnose` shall render the selected page and exit 0. | Functional | `app.py:207-228`; no automated test. Manual: frozen app `--screenshot` exit 0, `docs_recovery/frozen-home.png` | `[implemented, untested]` |
| R-05 | Logging shall go to a rotating UTF-8 file under the app data folder; unhandled exceptions shall be logged without a console `print`. | Non-functional | `app.py:60-90`; `tests/test_app_entry.py::test_setup_logging_writes_a_rotating_utf8_file` | `[implemented and tested]` |
| R-06 | A startup failure over an unusable data directory or a corrupt database shall be explained, and the database shall not be silently replaced or deleted. | Non-functional | `app.py:105-241`; `tests/test_app_entry.py::test_startup_failure_over_an_unusable_data_directory_is_explained`, `::test_corrupt_database_explains_itself_and_is_never_silently_replaced` | `[implemented and tested]` |

## 2. Workflow model and persistence

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-07 | A workflow shall be an immutable ordered tuple of steps with unique IDs, known step kinds, a 100-step bound, and bounded names. | Functional | `engine/workflow.py:19-25`, `:229-235`, `:948-1063`; `tests/test_workflow.py::test_workflow_rejects_more_than_the_bounded_step_limit`, `::test_workflow_rejects_overlong_step_names`; `tests/test_workflow_validation.py::test_runner_rejects_duplicate_step_ids_before_execution` | `[implemented and tested]` |
| R-08 | Workflow JSON shall be versioned, reject unknown keys and invalid shapes, load older schemas, and refuse a newer schema with a clear message. | Functional | `storage/workflows.py:63-71`, `:292-320`; `tests/test_workflow_storage.py::test_load_rejects_unknown_or_invalid_json`; `tests/test_step_schema.py::test_every_older_schema_still_loads`, `::test_a_newer_schema_version_is_refused_with_a_clear_message` | `[implemented and tested]` |
| R-09 | A workflow save shall be atomic: an interrupted write shall keep the previous file. | Non-functional | `engine/fs.py:9-25`; `tests/test_storage_safety.py::test_interrupted_workflow_save_keeps_the_previous_file` | `[implemented and tested]` |
| R-10 | SQLite migrations shall back up an existing database before upgrading, refuse a newer database without modification, and roll back a failed migration. | Non-functional | `storage/database.py:152-201`; `tests/test_migrations.py::test_legacy_database_is_upgraded_and_backed_up_first`, `::test_newer_database_is_refused_without_modification`, `::test_failed_migration_rolls_back_the_original` | `[implemented and tested]` |
| R-11 | Every run, step result, and step evidence shall be persisted in one transaction and survive a restart. | Functional | `storage/history.py:71-104`; `tests/test_history.py::test_history_round_trips_run_and_step_results`, `::test_history_persists_step_evidence`, `::test_history_persists_failures_and_skipped_steps` | `[implemented and tested]` |
| R-12 | The runner shall execute steps in declared order, report progress for each completed step, and record the final outcome. | Functional | `engine/workflow.py:1065-1148`; `tests/test_workflow.py::test_workflow_runner_reports_progress_for_completed_steps` | `[implemented and tested]` |

## 3. Execution outcomes and cancellation

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-13 | A controlled failure shall stop the run, mark later steps `SKIPPED` with a reason, and report the failure accurately. | Functional | `engine/workflow.py:1080-1148`; `tests/test_workflow.py::test_workflow_runner_stops_after_controlled_failure`; `tests/test_b1_run_outcomes.py::test_observation_never_hides_a_later_failure` | `[implemented and tested]` |
| R-14 | Cancellation shall be checked before each step starts; Stop and window close shall cancel and join the worker thread. | Functional | `ui/workers.py:26-70`, `:145-180`; `tests/test_run_controls.py::test_stop_cancels_the_live_automation_worker`; `tests/test_close_during_run.py::test_close_during_automation_run_cancels_and_joins_thread` | `[implemented and tested]` |
| R-15 | A run with no performed step shall be `OBSERVATION_ONLY`; a run mixing performed and observed steps shall be `PARTIALLY_PERFORMED`; a failure shall not be reported as observation-only. | Functional | `engine/workflow.py:83-95`, `:277-295`; `tests/test_b1_run_outcomes.py::test_S_report_only_run_is_observation_only`, `::test_a_report_after_real_work_is_partially_performed`, `::test_a_failed_run_does_not_report_observation_only` | `[implemented and tested]` |
| R-16 | Retries shall be bounded, record each attempt's evidence, fail after exhaustion, and honour cancellation between attempts. | Functional | `engine/workflow.py:1153-1222`; `tests/test_workflow.py::test_workflow_runner_retries_and_records_attempt_evidence`, `::test_workflow_runner_fails_after_exhausting_retries`, `::test_workflow_runner_cancels_between_retry_attempts` | `[implemented and tested]` |

## 4. Approval and desktop safety

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-17 | A workflow containing a mutating desktop step shall run only through a `DesktopApproval` produced by `approve_desktop_workflow`; bare, forged, or unapproved objects shall be refused. | Functional | `engine/desktop.py:29-65`; `controller/service.py:435-460`; `tests/test_desktop_controller.py::test_run_desktop_approved_refuses_unapproved_workflows`, `::test_run_desktop_approved_refuses_a_forged_approval`, `::test_desktop_approval_object_is_not_constructible_outside_the_gate` | `[implemented and tested]` |
| R-18 | The approval gate and the executor shall use the same policy allowlist; the read-only policy shall reject mutating desktop kinds. | Functional | `engine/desktop.py:29-34`; `engine/replay.py:27-60`, `:132-180`; `tests/test_desktop_engine.py::test_read_only_policy_rejects_mutating_desktop_steps`; `tests/test_replay.py::test_replay_policy_rejects_unsupported_execution` | `[implemented and tested]` |
| R-19 | A live desktop run shall be cancellable by `Ctrl+Alt+Q`; the run shall be reported `CANCELLED`, not `FAILED`. | Functional | `integrations/kill_switch.py:67`; `controller/service.py:461-467`; `tests/test_kill_switch.py::test_stop_combo_needs_ctrl_alt_and_q`; `tests/test_kill_switch_run.py::test_cancel_during_a_wait_returns_cancelled_not_failed` | `[implemented and tested]` |
| R-20 | A failed or cancelled run shall close only the applications it launched; a successful run shall not force cleanup. | Functional | `controller/service.py:481-494`; `tests/test_run_cleanup.py::test_failed_run_closes_launched_applications`, `::test_cancelled_run_closes_launched_applications`, `::test_successful_run_does_not_force_cleanup`; `tests/test_close_application.py::test_close_touches_only_the_launched_process_id`, `::test_close_refuses_an_application_this_run_did_not_launch` | `[implemented and tested]` |
| R-21 | The worker shall select `run_desktop_approved` when a `DesktopApproval` is present, `run_replay` when replay is requested, and `run_workflow` otherwise. | Functional | `ui/workers.py:161-182`; `tests/test_workers.py` covers only the `run_workflow` branch (`::test_worker_emits_completed_workflow`, `::test_worker_emits_failure_for_invalid_workflow`) | `[implemented, untested]` |

Note for R-21: the `run_workflow` branch does not pass `allowed_root` or a `ReplayPolicy`
(`ui/workers.py:175-180`; `controller/service.py:315-331`). `SAFETY_NOTE.md` describes the
consequences. The branch is not a file-mutation path today because the service injects no desktop
adapters into `run_workflow`.

## 5. Recording and proposal

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-22 | The recording service shall start one session at a time, stop it, persist the events, and refuse concurrent or missing sessions. | Functional | `controller/recording.py`; `tests/test_recording_service.py::test_recording_service_starts_stops_and_persists`, `::test_recording_service_rejects_concurrent_or_missing_sessions` | `[implemented and tested]` |
| R-23 | Password fields and password keystrokes shall be redacted at capture/persist time. | Functional | `recorder/redaction.py:9-18`; `tests/test_recorder.py::test_recording_store_redacts_password_data` | `[implemented and tested]` |
| R-24 | A recording shall produce a deterministic raw draft; window observations shall map to launch/close steps, and unknown events shall remain observations. | Functional | `recorder/drafts.py:34`; `tests/test_recorder.py::test_recording_round_trips_and_raw_draft_is_deterministic`; `tests/test_recording_provider.py::test_recording_provider_creates_reviewable_observation_steps`, `::test_window_observations_map_to_launch_and_close_steps`, `::test_unknown_processes_stay_report_observations` | `[implemented and tested]` |
| R-25 | A provider shall return either a bounded question or a draft that passes the workflow validator; malformed or unbounded output shall be rejected. | Functional | `ai/provider.py:61`; `ai/approval.py:34-60`; `tests/test_ai_provider.py::test_fake_provider_returns_bounded_question_then_validated_draft`, `::test_fake_provider_rejects_unbounded_interview`; `tests/test_ai_interview.py::test_interview_rejects_empty_answers_and_answers_after_completion` | `[implemented and tested]` |
| R-26 | Preview shall validate and render a proposal without executing it; only an `ApprovedProposal` shall be accepted by save and run. | Functional | `ai/approval.py:34-60`; `controller/service.py:347-407`; `tests/test_recording_flow.py::test_unapproved_proposal_cannot_be_saved_or_executed`; `tests/test_b3_review_wiring.py::test_clicking_approve_saves_through_the_existing_gate` | `[implemented and tested]` |

## 6. Verification and evidence

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-27 | Acceptance cases shall be strict JSON with bounded counts, known keys, and unique IDs; unknown or unsafe shapes shall be rejected. | Functional | `engine/acceptance.py`; `tests/test_verifier.py::test_acceptance_case_validation_rejects_unknown_and_unsafe_shapes`, `::test_acceptance_case_file_rejects_duplicate_ids_and_invalid_json` | `[implemented and tested]` |
| R-28 | A verifier command shall be an exact argv template with exactly one `{input}`, at most one `{checkout}`, a timeout of at most 300 seconds, and `shell=False`. | Functional | `engine/verifier.py:25-45`, `:237`; `tests/test_verifier.py::test_allowlisted_command_requires_one_input_and_bounded_timeout`; `tests/test_worktree_verification.py::test_allowlisted_command_supports_one_checkout_placeholder`, `::test_allowlisted_command_rejects_double_or_missing_checkout` | `[implemented and tested]` |
| R-29 | Field comparison shall support exact, tolerance, and case-insensitive matching, and shall report a missing required field as a failure. | Functional | `engine/verifier.py`; `tests/test_verifier.py::test_verifier_passes_exact_tolerance_and_case_insensitive_fields`, `::test_verifier_reports_mismatch_and_missing_required_field` | `[implemented and tested]` |
| R-30 | Evidence output shall be redacted for emails and secret-shaped values, bounded, and persisted with the run. | Functional | `engine/verifier.py:340-355`; `controller/service.py:540-560`; `tests/test_verifier.py::test_verifier_redacts_secret_and_email_in_evidence`; `tests/test_verifier_history.py::test_service_verifies_and_persists_acceptance_run` | `[implemented and tested]` |
| R-31 | Process failure and an interrupted evidence write shall be reported; an interrupted write shall keep the previous files. | Non-functional | `engine/verifier.py`; `tests/test_verifier.py::test_verifier_reports_process_failures`, `::test_interrupted_evidence_write_keeps_the_previous_files` | `[implemented and tested]` |

## 7. Coding-agent loop

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-32 | The agent shall run one configured argv with one `{evidence}` argument, `shell=False`, on a separate branch; a dirty repository shall be refused before git plumbing. | Functional | `controller/service.py:818-835`; `integrations/coding_agent.py:40-90`; `tests/test_coding_agent.py::test_request_fix_captures_agent_diff_on_a_separate_branch`, `::test_dirty_repository_is_refused_without_a_branch`, `::test_unbounded_agent_commands_are_rejected` | `[implemented and tested]` |
| R-33 | The proposed change shall be a bounded diff that includes new files; agent output shall never be persisted with the proposal. | Functional | `engine/agent_change.py:10-12`; `tests/test_coding_agent.py::test_oversized_diffs_are_truncated`, `::test_new_files_belong_to_the_reviewed_snapshot`, `::test_agent_output_is_never_persisted_with_the_proposal` | `[implemented and tested]` |
| R-34 | Pre-merge verification shall check out the exact commit into a disposable worktree and run the allowlisted checker; approval shall be refused without a passed, non-cancelled record. | Functional | `controller/service.py:572-665`, `:732-800`; `tests/test_worktree_verification.py::test_pre_merge_verification_runs_in_worktree_and_gates_approval`, `::test_approval_refused_without_or_with_failed_verification`, `::test_modified_diff_after_review_cannot_be_approved` | `[implemented and tested]` |
| R-35 | Apply shall require an explicitly approved change, use `git merge --ff-only`, refuse a moved base or stale tip, and never push. | Functional | `controller/service.py:872-905`; `integrations/coding_agent.py:150`; `tests/test_coding_agent.py::test_apply_requires_an_explicitly_approved_change`, `::test_apply_refuses_when_the_base_branch_has_moved`; grep finds no `push` | `[implemented and tested]` |
| R-36 | The bounded fix loop shall stop at the attempt limit, wall-time limit, or no-progress limit, and persist each decision. | Functional | `engine/loop.py:71`; `controller/service.py:789-815`; `tests/test_loop.py::test_loop_stops_at_attempt_limit`, `::test_loop_stops_when_wall_time_budget_is_exhausted`, `::test_loop_stops_on_no_progress_without_third_verification`, `::test_loop_policy_rejects_unbounded_or_zero_limits` | `[implemented and tested]` |

## 8. Architecture and non-functional

| ID | Requirement | Type | Evidence | Status |
| --- | --- | --- | --- | --- |
| R-37 | `engine/` shall not import PySide6, `ui`, `controller`, or `storage`; `ui/` shall contain no filesystem-mutation calls. | Non-functional | `tests/test_architecture.py::test_S9_engine_does_not_import_pyside_or_upper_layers`, `::test_S8_ui_contains_no_filesystem_mutation_calls` | `[implemented and tested]` |
| R-38 | External commands shall be exact argv with `shell=False`; network access shall be limited to the opt-in cloud-analysis endpoints (Gemini or Anthropic) and loopback Chrome DevTools. | Non-functional | `engine/verifier.py:237`; `integrations/coding_agent.py:69-90`; `ai/analyze_recording.py:158-180`; `ai/gemini.py:57`; `integrations/chrome_devtools.py:108`; `integrations/devtools_ws.py:45`; `tests/test_analyze_recording.py::test_anthropic_provider_uses_its_endpoint_and_version_header`, `::test_unknown_provider_name_falls_back_without_any_request`; `tests/test_ai_provider.py::test_gemini_is_disabled_by_default` | `[implemented and tested]` |
| R-39 | Tests shall operate inside pytest `tmp_path` and shall not touch real home, Desktop, Documents, or Downloads folders. | Non-functional | `tests/test_fixtures.py::test_S12_fixtures_stay_inside_tmp_path`; `tests/conftest.py` fixtures | `[implemented and tested]` |
| R-40 | A PyInstaller one-folder build shall launch and render the shell. | Non-functional | `once.spec`; manual PyInstaller exit 0; `Once.exe --smoke-test` exit 0; `docs_recovery/frozen-home.png` (1600×1025) | `[implemented, untested]` |

## Implemented, but not verified end to end

These are real code paths with unit tests, but the repository has no automated or observed
end-to-end proof of the live service. They are not "not implemented"; they are not yet proven.

| Capability | Evidence | Missing proof |
| --- | --- | --- |
| Smart replay resolver | `engine/smart_replay.py`; `tests/test_smart_replay.py::test_the_flag_is_off_by_default`, `::test_a_clear_winner_is_performed_and_the_evidence_is_recorded` | The flag is read only in `engine/smart_replay.py:49`, `:89-101`; no `app.py`, `controller/`, or `ui/` caller (`docs/STATE.md:25`). |
| Live Chrome automation | `integrations/chrome_devtools.py`; `tests/test_chrome_devtools.py::test_launch_succeeds_and_registers_the_session`, `::test_navigate_reports_final_url_and_load_state` | Tests use fake HTTP/WebSocket. No live Chrome run; `docs/PLAN.md:25` marks A5 NOT STARTED. |
| Live cloud analysis (Gemini or Anthropic) | `ai/analyze_recording.py:70-180`; `ai/gemini.py:20-60`; `tests/test_analyze_recording.py::test_valid_provider_answer_becomes_a_validated_draft`, `::test_anthropic_provider_uses_its_endpoint_and_version_header` | Tests inject a fake poster; no live call and no live Windows Credential Manager test. The default shell calls `analyze_recording` at `ui/shell.py:578`, so the cloud path is reachable. |
| GUI + real-desktop record/replay | GUI tests in `tests/test_editor_page.py`, `tests/test_my_automations_page.py`; real-desktop scripts `scripts/prove_notepad_flow.py`, `scripts/prove_core_flow.py` | I observed the two halves separately, not one GUI-on-real-desktop run. |
| Real-desktop kill switch | `tests/test_kill_switch.py`, `tests/test_kill_switch_run.py` | Tests use fakes; no real `Ctrl+Alt+Q` run by me. |
| Default-shell acceptance verification | `controller/service.py:540-560`; `tests/test_verifier_history.py` | No `ui/` caller; only `scripts/run_demo.py` and tests. |
| Default-shell agent proposal review | `ui/review_view.py:51`; `tests/test_review_ui.py` | `ProposalReviewPanel` is constructed only in `ui/main_window.py:195` (classic window), not the default shell. |

## Not implemented

| Capability | Evidence | Status |
| --- | --- | --- |
| File-management planner, validator, executor, approval, and undo | No `engine/planner.py`, `validator.py`, `approval.py`, `executor.py`, `recovery.py`; `grep -rn "approve_plan"` finds nothing; `engine/models.py` types are unused; `send2trash` is imported nowhere | `[not implemented]` |
| Smart-replay flag wiring into the app path | `engine/smart_replay.py:49`, `:89-101`; no `app.py`, `controller/`, or `ui/` reader; `docs/STATE.md:25` | `[not implemented]` |
| Default-shell UI for acceptance verification and agent proposals | `grep -rn "verify_acceptance"` → `scripts/run_demo.py`, tests; `grep -rn "request_agent_fix"` → `scripts/run_demo.py`, tests; `ProposalReviewPanel` only in `ui/main_window.py:195` | `[not implemented]` |
| Explicit per-use consent before cloud analysis | `ui/shell.py:578` calls `analyze_recording` directly; `ai/analyze_recording.py:78-89` selects a provider and reads a key with no consent parameter; `ai/gemini.py:30` has an `enabled` flag, but `analyze_recording` does not use it; no consent dialog is found in `ui/`, `controller/`, or `ai/` | `[not implemented]` |
| Windows installer, code signing, auto-update, uninstall | `once.spec` builds a one-folder directory; no installer script; `grep -rn -i "auto-update"` finds only `AGENTS.md` and a task note; `docs/PLAN.md:35` marks C3 NOT STARTED | `[not implemented]` |
| Scheduler, background runs, accounts, cloud sync, telemetry, plugin marketplace | No code or configuration keys; `AGENTS.md:82`, `AGENTS.md:187`; grep finds no telemetry/account/billing code | `[not implemented]` |
| Permanent deletion of user files | No file-management executor; `send2trash` unused; the only `unlink` calls are app-data cleanup in `engine/fs.py:23`, `controller/service.py:1095`, `recorder/storage.py:102` | `[not implemented]` |
| Multi-branch workflows or loops inside a workflow | `engine/workflow.py:229-235` models a linear tuple | `[not implemented]` |
| Dark mode / theme switching | `ui/styles/__init__.py` defines one theme | `[not implemented]` |

## Five least-sure items in this draft

1. **R-21's routing may be intentional or an oversight.** No test asserts the three-way selection,
   and no decision record explains why `run_workflow` is the fallback.
2. **R-40 is manual only.** The frozen app launched and rendered, but no automated test builds or
   launches it, and I did not exercise record → approve → run in the frozen app.
3. **The real-desktop requirements (R-17 to R-20) are tested with fakes**, except the Notepad and
   Character Map scripts. The live behaviour of clicks, Alt-Tab, and the kill switch is not proven by
   the suite.
4. **The live Chrome and cloud-analysis paths are unverified.** The tests fake the transport; no
   live Gemini or Anthropic call was made, and no in-app consent gate was found.
5. **The "not implemented" list is a snapshot at `adb385c`.** I did not check later commits or
   branches; the working tree has a pre-existing line-ending-only change in `ui/pages/home.py`.

---

## 2026-11-29 direction update — from evidence snapshot to pilot requirements

This section is an addition, not a replacement. R-01 to R-40 above remain the evidence snapshot at
`adb385c`; they are still the best description of what the code did on 2026-11-27. The forward
requirements are now in `PILOT_REQUIREMENTS.md`, and the work split is in `PILOT_PLAN.md`.

### The chosen direction

Once is a **general assisted desktop recorder**: it records what a person does, repeats it in the
order it happened, and when the screen has changed it stops, asks the person to point at the right
control, remembers the choice, and retries from the failed step. It is not a demo with a fixed
script, and it is not a finite list of supported apps. The boundary is applications that expose
usable UI Automation metadata.

The pilot's promise is the F1 action vocabulary, not full fidelity. Full fidelity (drag, clipboard
content, canvas apps, IME, touch) is a roadmap with tiers F0–F3 in `CAPABILITY_MATRIX.md`.

### What changes in the requirement set

| Old snapshot | New requirement |
| --- | --- |
| R-21 described a three-way worker branch without judging it | **P0-03**: the `run_workflow` fallback must use the read-only policy and refuse mutating steps. The branch is a safety defect, not a routing choice. |
| R-17 to R-20 covered approval, policy, kill switch, and cleanup | **P0-03, P0-08, P0-11**: approval stays; add explicit safety classes and a cancel test between new F1 actions. |
| The "implemented, but not verified end to end" table listed smart replay as unwired | **P0-05, P0-06, P0-07**: wire the resolver, add pick/repair, and retry from the failed step. |
| The "not implemented" table listed no per-use cloud consent | **P0-09**: no recording data leaves the machine without a per-use consent dialog. |
| R-40 was a manual build note | **P0-13**: `--data-dir`, a one-folder smoke test, and an isolated data folder. |

### The new P0 set

The full table, acceptance tests, and proof levels are in `PILOT_REQUIREMENTS.md` §3. The short
version:

1. Record an arbitrary sequence of supported actions.
2. Review every step in plain language; mark what cannot be repeated.
3. Approve before any desktop mutation; the fallback refuses.
4. Replay the F1 actions: left, double, right, type, scroll, expanded keys, focus, close.
5. Re-find a moved control by identity, or stop.
6. Stop and let the person point with `Ctrl+Alt+P`; do not click during the pick.
7. Retry from the failed step with a fresh approval; link the runs in history.
8. Classify safety: clicks are reversible; delete-like actions are destructive.
9. Stay local by default; cloud needs per-use consent.
10. Persist every run, step, repair, and approval; report failures accurately.
11. Cancel before the next step; report `CANCELLED`.
12. Plain-language errors; no stack traces or internal IDs.
13. A one-folder build with an isolated data folder.

### Two defects that change the feasibility answer

Both were found by reading the code at `adb385c`; neither is fixed in this documentation change.

1. **Drafts never attach a descriptor.** `ai/provider.py` builds `CLICK_UI_ELEMENT`, `TYPE_TEXT`,
   and `PRESS_SHORTCUT` steps without `descriptor=`. `SmartReplay.handles()` requires a descriptor,
   so smart replay can never handle a recorded step even when `ONCE_SMART_REPLAY=1`. The resolver
   exists and is tested, but the product path never reaches it.
2. **The UIA adapter's process clue is the window title.** `UiaTargetAdapter._process_name()`
   returns `self._surface.window_title()`. The resolver treats `PROCESS` as an app-scope clue and
   disqualifies a candidate whose process value does not intersect the recorded value. A recorded
   `notepad.exe` descriptor will therefore disqualify a window titled `Untitled - Notepad`, and
   smart replay will find nothing.

A third defect is a consequence of the current default: `WorkflowStep.__post_init__` derives
`DESTRUCTIVE` for every non-read-only kind, including a click. The resolver then stops on every
click unless a person confirms. The pilot must classify clicks as `REVERSIBLE` and reserve
`DESTRUCTIVE` for delete-like actions; otherwise "repeat what the user did" is not achievable.

### What the old requirements still prove

R-01 to R-40 are not invalidated. They prove the shell, storage, approval gate, cancellation,
history, verifier, and build foundations are real. The pilot builds on them; it does not replace
them. Where the old table says "implemented and tested," the pilot keeps the test. Where it says
"implemented, untested," the pilot either adds the missing proof or marks the capability as a known
limit.

### The proof-level rule

Every new claim in this folder names its level: L0 unit, L1 integration, L2 real desktop scripted,
L3 real desktop GUI-driven, L4 human checklist. A claim without a level is not accepted. This is
the fix for the current mismatch between `docs/STATE.md` (which claims a real desktop) and
`docs/REAL_DESKTOP_CHECKLIST.md` (which says the checklist was never run).
