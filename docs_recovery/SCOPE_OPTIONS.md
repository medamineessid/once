# Scope options — three focused purposes

Read-only proposal for commit `adb385c438307a725b7072cbbbf95a32e7b21847` (2026-11-27).
No tracked file was changed; this document is in the untracked `docs_recovery/` folder.

These are **options, not recommendations**. Each one uses only behaviour that exists at this
commit. No user research, market data, usage statistics, or pricing information was found in the
repository, so no demand is claimed and no user is invented. Where a path is reachable only from a
script or from the non-default `--classic` window, the option says so.

## How "end to end" is used here

A feature is called **end to end** only when a shipped entry point reaches it and leaves an
observable, persisted result. There are three reach levels in this repository:

| Reach level | Entry point | What I actually observed |
| --- | --- | --- |
| Default shell | `python app.py` → `ui/shell.py` | Offscreen Qt tests and one frozen-app screenshot; no real-desktop interaction |
| Classic window | `python app.py --classic` → `ui/main_window.py` | Offscreen Qt tests only |
| Script / controller | `scripts/*.py` or `WorkflowService` directly | Two real-desktop proofs, the supervised fix demo, and the approval probes |

The strongest option (A) has evidence at two levels — default-shell UI tests and real-desktop
script runs — but **I did not observe the two joined into one GUI-on-real-desktop run**. That gap is
stated in A's demo gaps rather than hidden.

## Common evidence base

These results apply to all three options; each option adds its own evidence below.

| Evidence | Result | Source |
| --- | --- | --- |
| Full test suite | `1012 passed, 4 skipped in 192.73s`, exit 0 | `docs_recovery/pytest_full.log`; command in `FEASIBILITY_EVIDENCE.md` §1.1 |
| Real-desktop Notepad record → approve → run | `RESULT: PASS`; both runs `SUCCEEDED`; 0 new windows | `docs_recovery/notepad_proof.log`; `docs_recovery/shots/after/notepad-flow.json` |
| Real-desktop Character Map record → approve → run | Both runs `SUCCEEDED`; `our_window_remains=false` | `docs_recovery/shots/after/core-flow.json` |
| Approval refusal | Bare, forged, and unapproved objects all refused; positive control ran | `docs_recovery/approval_refusal.log` |
| Frozen one-folder build | PyInstaller exit 0; `Once.exe --smoke-test` exit 0; screenshot 1600×1025, viewed | `docs_recovery/frozen-home.png`; build log outside the repo |
| Supervised fix demo, cancel | `CANCELLED: nothing was applied.` | `docs_recovery/run_demo_cancel.log` |
| Supervised fix demo, approve | Applied; pre- and post-merge verification passed; history survived restart | `docs_recovery/run_demo_approve.log` |

The four skips are: two real-desktop tests (`tests/test_app_starts.py:91`,
`tests/test_uia_adapter.py:548`) and two symlink tests (`tests/test_scanner.py:54`,
`tests/test_workflow.py:159`). They were skipped on this machine, not passed.

---

## Option A — Record once, replay one short desktop task

### Purpose

Let a person record one short Windows desktop task, read it back as plain steps, approve the exact
workflow, and replay it deterministically, with an honest run report and persisted history.

### Scenario (illustrative, not from user research)

A person records opening Notepad, typing `once test`, pressing `Ctrl+Z`, and closing without saving.
Once turns the events into four steps: launch, type, shortcut, close. The person approves the
workflow and runs it twice. Each run launches Notepad, types into the identified control, sends the
shortcut to the identified window only, closes the window it launched, and records `SUCCEEDED` in
Activity. This is the scenario `scripts/prove_notepad_flow.py` actually executed.

### What works today

| Capability | Evidence | Reach |
| --- | --- | --- |
| Start/stop a recording, persist events, redact passwords | `controller/recording.py`; `recorder/redaction.py:9-18`; `tests/test_recording_service.py::test_recording_service_starts_stops_and_persists`; `tests/test_recorder.py::test_recording_store_redacts_password_data` | Default shell controls (`ui/shell.py:549-560`), tested offscreen |
| Build a deterministic raw draft and map window events to launch/close/type/shortcut | `recorder/drafts.py:34`; `tests/test_recorder.py::test_recording_round_trips_and_raw_draft_is_deterministic`; `tests/test_recording_provider.py::test_window_observations_map_to_launch_and_close_steps` | Controller/script |
| Review steps and require approval before desktop mutation | `ui/components/approval_panel.py:141-149`; `engine/desktop.py:43-65`; `tests/test_b3_preview_policy.py::test_a_mutating_proposal_says_desktop_approval_is_required` | Default shell, tested offscreen |
| Refuse bare or forged approvals | `controller/service.py:435-460`; `tests/test_desktop_controller.py::test_run_desktop_approved_refuses_unapproved_workflows`, `::test_run_desktop_approved_refuses_a_forged_approval` | Controller |
| Replay launch/close/type/shortcut on a real desktop | `integrations/windows_desktop.py`; `docs_recovery/notepad_proof.log`; `docs_recovery/shots/after/notepad-flow.json` | Script/controller, real desktop |
| Persist every run and step result | `storage/history.py:71-104`; `tests/test_history.py::test_history_round_trips_run_and_step_results` | Controller |
| Stop a live run with `Ctrl+Alt+Q` | `integrations/kill_switch.py:67`; `tests/test_kill_switch.py::test_stop_combo_needs_ctrl_alt_and_q`; `tests/test_kill_switch_run.py::test_cancel_during_a_wait_returns_cancelled_not_failed` | Controller, tested with fakes; not real-desktop by me |
| Package and launch a one-folder build | PyInstaller exit 0; `Once.exe --smoke-test` exit 0; `docs_recovery/frozen-home.png` | Manual, one machine |

### Frozen scope (in)

- Windows 10/11 x64, one machine, one signed-in user.
- One linear workflow, up to 20 desktop steps under `DESKTOP_EXECUTION_POLICY`
  (`engine/desktop.py:23-34`) and up to 100 workflow-model steps (`engine/workflow.py:19-25`).
- Recorded or hand-built `LAUNCH_APPLICATION`, `CLOSE_APPLICATION`, `TYPE_TEXT`,
  `PRESS_SHORTCUT`, and `CLICK_UI_ELEMENT` when the target resolves uniquely.
- One-time executable approval plus per-workflow desktop approval.
- Local history, cancellation, kill switch, plain-language outcomes.
- One-folder PyInstaller build; no installer.

### Explicitly out

- Smart replay (`ONCE_SMART_REPLAY` is not wired; `engine/smart_replay.py:49`, `docs/STATE.md:25`).
- Browser automation, AI/cloud analysis, file management, scheduling, accounts, telemetry.
- Installer, code signing, auto-update, uninstall.
- Arbitrary click/type, password fields, elevated/admin applications, multi-monitor matrices.
- Any claim that the screen may change between recording and replay.

### Demo gaps (what a 10-minute demo cannot show today)

1. **No GUI-on-real-desktop run was observed by me.** The GUI path is tested offscreen
   (`tests/test_editor_page.py`, `tests/test_my_automations_page.py`); the real-desktop path is a
   script. The exact combination is not evidenced in this session.
2. **Smart replay is not wired.** A recorded step replays only while the target still matches; the
   finish-line "change the screen and replay finds it" demo from `docs/PLAN.md:8-15` cannot be shown.
3. **Typing and clicking need a descriptor.** Steps without one stay observation-only
   (`docs/known_limits.md:18-26`; `controller/service.py:66-121`).
4. **The real-desktop proof covers two applications on one machine**: Notepad and Character Map.
   Office, Electron, Java, elevated, and multi-monitor apps were not exercised.
5. **No 150% scaling, Alt-Tab guard, or real kill-switch run by me.** Those are checklist sections
   4–6 in `docs/REAL_DESKTOP_CHECKLIST.md`; they were not run.
6. **No installer, signature, or SmartScreen check.** The build is an unsigned one-folder directory.
7. **The frozen app was not exercised through record → approve → run**, only `--smoke-test` and
   `--screenshot`.

### Effort estimate

**ESTIMATE — not measured: 60–120 engineer-hours.** Basis: one engineer already familiar with the
code, six productive hours per day, including tests and documentation, excluding installer,
signing, user research, and support. Work included: join the GUI and real-desktop paths in one
repeatable scenario, run the real-desktop checklist on two or three Windows machines, fix
locale/DPI defects found, package, and write the demo script. Confidence: **low**; no velocity data
exists in the repository.

### Risks

- **UI Automation fragility.** The adapter depends on control names, class names, and patterns
  (`integrations/windows_desktop.py`); app updates can break a recorded step. The engine fails
  closed, but the demo can stall.
- **Evidence is narrow.** Two apps, one machine, one OS build (Windows 11 `10.0.26300`), French
  Windows titles observed in the Notepad proof. Windows 10 and other locales are unverified.
- **Approval classification is a hard-coded set.** `MUTATING_DESKTOP_KINDS` in `engine/replay.py`
  must list every mutating kind; a new kind that is omitted would not trigger the approval panel.
- **The `run_workflow` fallback is structural, not policy-enforced.** `ui/workers.py:161-182` can
  reach `WorkflowRunner` without `ReplayPolicy`; today the service injects no OS adapters, so the
  blast radius is limited. See `SAFETY_NOTE.md`.
- **Packaging is unproven on a clean machine.** The exe is unsigned, the build used a WSL path that
  PyInstaller rewrote to `C:\mnt\c\...`, and the intended throwaway `LOCALAPPDATA` was not
  forwarded to the Windows process (see `FEASIBILITY_EVIDENCE.md` §7).
- **Documentation overclaims.** `docs/STATE.md:22` says "real desktop (Notepad)", while
  `docs/REAL_DESKTOP_CHECKLIST.md:3` says the checklist was never run and `docs/evidence/` does not
  exist. The claim is not backed by a completed human checklist.
- **A local-only demo must have no cloud key configured.** The default shell's stop-recording path
  calls `analyze_recording` (`ui/shell.py:578`), which selects Gemini or Anthropic when a credential
  is present (`ai/analyze_recording.py:78-89`). No per-use consent dialog was found. If the frozen
  scope excludes cloud analysis, the demo environment must not carry a key.

### Unverified assumptions

- **Demand:** that anyone wants to automate a short, same-screen desktop task. No interviews,
  surveys, issue threads, or usage data were found.
- **Skill:** that a non-technical person can read the approval panel and understand
  observation-only steps.
- **Environment:** that Windows 10 behaves like the Windows 11 machine used here.
- **Stability:** that the recorded applications do not update their UI Automation tree between
  record and replay.
- **Willingness:** that a person will accept an unsigned one-folder build.

---

## Option B — Allowlisted acceptance verification with redacted evidence

### Purpose

Run a fixed, allowlisted command over strict JSON cases, compare the declared fields, and produce a
redacted evidence bundle plus a persisted outcome, so a developer can decide whether a fix is
needed.

### Scenario (illustrative, not from user research)

A developer has a small invoice extractor with a seeded defect. One case expects
`total = 105.0`; the extractor returns `100.0`. Once runs the checker, reports the failing field,
writes a redacted evidence bundle, and persists the run. This is the scenario
`scripts/run_demo.py` actually executed.

### What works today

| Capability | Evidence | Reach |
| --- | --- | --- |
| Strict acceptance-case JSON with bounded counts and duplicate-id refusal | `engine/acceptance.py`; `tests/test_verifier.py::test_acceptance_case_validation_rejects_unknown_and_unsafe_shapes`, `::test_acceptance_case_file_rejects_duplicate_ids_and_invalid_json` | Controller |
| Exact argv allowlist, one `{input}`, optional `{checkout}`, timeout ≤ 300 s, `shell=False` | `engine/verifier.py:25-45`, `:237`; `tests/test_verifier.py::test_allowlisted_command_requires_one_input_and_bounded_timeout`; `tests/test_worktree_verification.py::test_allowlisted_command_supports_one_checkout_placeholder` | Controller |
| Per-field exact/tolerance/case-insensitive comparison; missing required field reported | `engine/verifier.py`; `tests/test_verifier.py::test_verifier_passes_exact_tolerance_and_case_insensitive_fields`, `::test_verifier_reports_mismatch_and_missing_required_field` | Controller |
| Redacted, bounded evidence bundle persisted to SQLite | `engine/verifier.py:340-355`; `controller/service.py:540-560`; `tests/test_verifier.py::test_verifier_redacts_secret_and_email_in_evidence`; `tests/test_verifier_history.py::test_service_verifies_and_persists_acceptance_run` | Controller |
| Process failure and interrupted write reported without losing the previous file | `tests/test_verifier.py::test_verifier_reports_process_failures`, `::test_interrupted_evidence_write_keeps_the_previous_files` | Controller |
| Real subprocess run over a seeded defect | `docs_recovery/run_demo_cancel.log`: `verification passed: False`; `total expected 105.0 got 100.0` | Script |

### Frozen scope (in)

- Local, headless verifier only.
- Strict JSON case files, synthetic invoice cases, one allowlisted command.
- One `{input}` placeholder and at most one `{checkout}` placeholder.
- Per-field comparison, redacted bundle, SQLite history.
- A developer runs it from `scripts/run_demo.py` or the controller API.

### Explicitly out

- A default-shell page or button for verification (there is no caller; see below).
- Scheduling, background runs, multiple checkers, arbitrary commands.
- Real invoice corpora, accuracy/precision/recall claims, cloud analysis.
- Live coding-agent integration, automatic fixes.
- A case editor or evidence viewer.

### Demo gaps (what a 10-minute demo cannot show today)

1. **No shipped GUI trigger.** `verify_acceptance` is called only from `scripts/run_demo.py` and
   tests (`grep -rn "verify_acceptance" --include=*.py .`). The Settings page can store a checker
   configuration (`ui/components/verifier_panel.py`), but it does not run verification.
2. **The demo is a terminal script.** A non-technical user cannot start it.
3. **Only synthetic cases.** `docs/decisions.md` D12 says synthetic cases are the initial ground
   truth; no real invoice sample exists.
4. **No evidence viewer.** The bundle is JSON on disk / in SQLite, not a screen.
5. **No accuracy metric.** One seeded defect is shown; no precision, recall, or corpus coverage.
6. **The "fix" is a deterministic rule generator**, not a coding agent (`scripts/run_demo.py:1-16`).

### Effort estimate

**ESTIMATE — not measured: 80–160 engineer-hours.** Basis: one engineer familiar with the code,
including tests and documentation. Work included: a default-shell verification page (choose checker
and cases, run, show per-field results, open/export the bundle), a small case editor or importer,
demo fixtures, and tests. Excludes scheduler, cloud, real invoice corpus, and accuracy validation.
Confidence: **low**.

### Risks

- **No UI means low reach.** The capability exists but an ordinary user cannot find it.
- **Untrusted subprocess output.** The verifier bounds and redacts tails, but the checker runs as
  the user with no sandbox (`engine/verifier.py:237`).
- **Redaction is pattern-based.** Emails and secret-shaped `key=value` pairs are covered
  (`engine/verifier.py:340-355`); other secret formats are not proven.
- **Synthetic-only ground truth.** A pass on synthetic cases does not establish real-world accuracy.
- **Allowlist misconfiguration.** The command is fixed but still chosen by the user; a destructive
  checker would be allowed if the user configures it.
- **Evidence is only as good as the checker.** A checker that silently returns wrong JSON can make a
  case pass or fail incorrectly.

### Unverified assumptions

- **Demand:** that a developer wants a GUI over a CLI for this. No user research exists.
- **Inputs:** that a deterministic checker and JSON cases are available.
- **Representativeness:** that synthetic invoice cases resemble real documents. Not verified.
- **Trust:** that the user will read the evidence bundle rather than only the pass/fail line.

---

## Option C — Supervised coding-agent fix loop on a separate branch

### Purpose

Send redacted evidence to a configured coding agent, receive a diff on a separate branch, verify the
exact commit in a disposable worktree, require explicit human approval, and apply with a fast-forward
merge only. Once never pushes.

### Scenario (illustrative, not from user research)

A repository has a failing extractor. Once runs the configured agent command, shows the exact diff,
checks out the proposed commit in a disposable worktree, and runs the allowlisted checker. The person
types `approve`; Once merges with `git merge --ff-only`, reruns the checker, and records both
verifications. This is the scenario `scripts/run_demo.py` executed in both the cancel and approve
variants.

### What works today

| Capability | Evidence | Reach |
| --- | --- | --- |
| Run one fixed agent argv with `{evidence}`, `shell=False`, on a separate branch; refuse a dirty repo | `controller/service.py:818-835`; `integrations/coding_agent.py:40-90`; `tests/test_coding_agent.py::test_request_fix_captures_agent_diff_on_a_separate_branch`, `::test_dirty_repository_is_refused_without_a_branch` | Controller/script |
| Bound the diff, include new files, never persist agent output with the proposal | `engine/agent_change.py:10-12`; `tests/test_coding_agent.py::test_oversized_diffs_are_truncated`, `::test_new_files_belong_to_the_reviewed_snapshot`, `::test_agent_output_is_never_persisted_with_the_proposal` | Controller |
| Verify the exact commit in a disposable worktree; block approval without a pass | `controller/service.py:572-665`, `:732-800`; `tests/test_worktree_verification.py::test_pre_merge_verification_runs_in_worktree_and_gates_approval`, `::test_approval_refused_without_or_with_failed_verification` | Controller |
| Apply only an explicitly approved change with `--ff-only`; refuse a moved base; no push | `controller/service.py:872-905`; `integrations/coding_agent.py:150`; `tests/test_coding_agent.py::test_apply_requires_an_explicitly_approved_change`, `::test_apply_refuses_when_the_base_branch_has_moved` | Controller |
| Persist the full lifecycle across restart | `tests/test_worktree_verification.py::test_full_lifecycle_survives_a_restart`, `::test_recorded_approval_survives_a_restart_and_can_be_applied` | Controller |
| Bound the fix loop by attempts, wall time, and no-progress | `engine/loop.py:71`; `tests/test_loop.py::test_loop_stops_at_attempt_limit`, `::test_loop_stops_when_wall_time_budget_is_exhausted`, `::test_loop_stops_on_no_progress_without_third_verification` | Controller |
| Real end-to-end demo, cancel and approve | `docs_recovery/run_demo_cancel.log`: `CANCELLED: nothing was applied.`; `docs_recovery/run_demo_approve.log`: applied, pre/post-merge passed, history survived | Script |

### Frozen scope (in)

- One local git repository, one configured agent command, one allowlisted checker.
- Separate `once/agent/<id>` branch; bounded diff; disposable worktree.
- Pre-merge verification of the exact commit; explicit human approval; `--ff-only` apply; post-merge
  verification.
- Persisted proposal, decision, verification, and worktree state.
- No push, no rebase, no automatic merge.

### Explicitly out

- A default-shell agent-review page (the classic window has one; the default shell does not).
- Multiple agents, multi-repo orchestration, cloud execution.
- Push, pull-request creation, rebase, conflict resolution.
- Automatic approval or approval without a passed pre-merge verification.
- Live-agent safety evaluation; the demo uses a deterministic fake agent.

### Demo gaps (what a 10-minute demo cannot show today)

1. **No default-shell UI.** `ProposalReviewPanel` is constructed only in `ui/main_window.py:195`
   (the `--classic` window, "Agent proposals" tab). The default shell's Review page handles proposed
   automations (`ui/pages/review.py`), not agent diffs.
2. **No default-shell trigger for `request_agent_fix`.** Callers are `scripts/run_demo.py` and tests
   (`grep -rn "request_agent_fix" --include=*.py .`).
3. **The agent is a deterministic fake.** `scripts/run_demo.py:1-16` says a "deterministic rule-based
   fix generator" stands in for a coding agent.
4. **No repo picker or checker setup in the default shell.** The demo builds a temporary repo and
   configures the checker in code.
5. **No push or PR.** Deliberate, but it means the last mile is manual.
6. **No real-agent evaluation.** Large diffs, ambiguous changes, and agent failures are tested with
   temp repos and fakes, not a live coding agent.

### Effort estimate

**ESTIMATE — not measured: 100–180 engineer-hours.** Basis: one engineer familiar with the code,
including tests and documentation. Work included: a default-shell agent-proposal review page, repo
and checker setup, a safe demo repository, restart recovery, and end-to-end tests. Excludes push/PR,
multi-agent support, cloud execution, and a live-agent safety study. Confidence: **low**.

### Risks

- **The agent is untrusted.** The diff is data, but a human must review it; approval fatigue is a real
  failure mode.
- **Git edge cases are complex.** Dirty states, hooks, branch hijacking, stale worktrees, and
  interrupted runs are tested (`tests/test_coding_agent.py`, `tests/test_worktree_verification.py`),
  but the matrix is large.
- **No sandbox.** The agent runs as the user with a fixed argv; a malicious or compromised agent can
  still change the repository on its branch.
- **No push means no review platform.** The team must move the branch/PR manually, outside Once.
- **Classic-window dependence.** The only GUI evidence is on the escape-hatch window, which
  `docs/STATE.md:21` says is kept "for one release cycle".
- **Truncation.** Diffs over 100,000 characters are truncated (`engine/agent_change.py:10-12`); a
  large refactor may not be reviewable.
- **Demo agent ≠ real agent.** The passing demo does not establish that a real coding agent produces
  a reviewable diff for the same evidence.

### Unverified assumptions

- **Demand:** that a team wants a test-gated agent loop rather than a normal PR workflow. No team
  interviews or usage data were found.
- **Agent compatibility:** that a real agent can consume the evidence bundle and work on the
  branch/argv contract.
- **Review quality:** that a person will read the diff carefully every time.
- **Repository shape:** that the target repo has a deterministic checker and a clean base branch.

---

## Comparison

| | A — record/replay a desktop task | B — acceptance verification | C — supervised agent fix loop |
| --- | --- | --- | --- |
| Default-shell trigger | Yes, tested offscreen | **No** | **No** |
| Classic-window trigger | No (classic has its own run path) | No | Yes, tested offscreen |
| Script/controller trigger | Yes | Yes | Yes |
| Real-desktop evidence observed by me | Yes, script; Notepad + Character Map | Not applicable | Not applicable |
| GUI + real desktop joined in one run | **Not observed** | Not applicable | Not applicable |
| New UI work needed for a demo | Low–medium | High | High |
| Estimate (not measured) | 60–120 h | 80–160 h | 100–180 h |
| Strongest evidence | Two real-desktop proofs, approval gate, frozen build | Real subprocess verification, redaction tests | Cancel/approve demo, worktree gate, restart tests |
| Weakest link | GUI/real-desktop join; smart replay absent | No UI caller; synthetic-only cases | No default-shell UI; fake agent |

## What none of the three options includes

These are outside all three frozen scopes and are listed so the boundary is explicit:

- File-management planning, execution, or undo; `send2trash` is declared but imported nowhere.
- Smart-replay wiring into the app path.
- A Windows installer, code signing, auto-update, or uninstall.
- Accounts, cloud sync, telemetry, plugin marketplace, scheduler.
- Live Chrome or live cloud-analysis validation (Gemini or Anthropic).
- User research, pricing, market sizing, or demand claims.

## Five things I am least sure about in this document

1. **Whether A's GUI and real-desktop halves actually compose.** I observed them separately; the
   joined path is inferred from shared controller calls, not run.
2. **Whether the real-desktop proofs generalize.** Two apps, one machine, one OS build, French
   Windows titles. Windows 10 and other apps are unverified.
3. **Whether the 60–120 / 80–160 / 100–180 hour ranges are meaningful.** They are estimates with no
   velocity data; the repository contains no effort log.
4. **Whether any of these purposes has demand.** No user research, pricing, or market data exists in
   the repository; the scenarios are illustrative only.
5. **Whether B or C is truly "end to end" for a user.** Both work through scripts; B has no GUI
   caller, and C's only GUI is the non-default classic window.

---

## 2026-11-29 update — the chosen direction

The three options above are still accurate as descriptions of what the code could do at `adb385c`.
The direction is now chosen: **Option A, widened from "one short task" to a general assisted
recorder for the F1 action vocabulary.**

### What was chosen

- **A general recorder, not a fixed demo.** A person records any sequence of supported actions, in
  the order they actually did them. There is no fixed script and no fixed app list.
- **A working app, not a scripted proof.** The default shell records, reviews, approves, replays,
  stops on a changed screen, repairs, and retries. The classic window and the scripts remain, but
  they are not the product path.
- **Breakage detection as the core promise.** The resolver, the stop, the pick, the stored override,
  and the retry are the product. A replay that only works when nothing changed is a macro, not this
  product.
- **Fidelity tiers instead of a full-fidelity claim.** F0 is what exists; F1 is the two-week pilot;
  F2 and F3 are the roadmap. Full fidelity in two weeks is not feasible and is not claimed.

### What "one short task" became

Option A said "record once, replay one short desktop task." That was a proof scope, not the product
scope. The pilot keeps the same proof method but widens the input:

- any order of actions;
- any task composed of the F1 vocabulary (left click, double-click, right-click, type, scroll,
  expanded keys, focus, close, copy/paste shortcuts);
- any UIA-capable app used for the conformance sample;
- a human present for approval and repair.

The limit is the **action vocabulary**, not the order and not the app list. That is the honest
answer to "expect the unexpected, no defined order nor actions."

### What was deferred

- **Option B (acceptance verification with evidence)** is real code with real tests, but it has no
  default-shell caller. It stays as an integration for a later milestone. It is not deleted and not
  claimed as a pilot feature.
- **Option C (supervised coding-agent loop)** is real code, but its only GUI is the classic window
  and its demo agent is a fake. It stays out of the pilot. The safety work on approvals and
  branches remains valuable and is not reverted.
- **File management** remains unimplemented. The safety contract in `AGENTS.md` still applies, but
  there is no planner, validator, executor, or undo to test.

### What changed in the evidence base

- The detection/action matrix in `CAPABILITY_MATRIX.md` now records the exact gaps: button identity,
  double-click, right-click, scroll, drag, expanded keys, clipboard content, screenshots, IME.
- Copy/paste is documented as **shortcut fidelity only**: the shortcut is recorded and replayed; the
  clipboard content is never stored. This is a deliberate safety choice, not an oversight.
- Two wiring defects were found: drafts never attach a `descriptor`, and the UIA adapter uses the
  window title as the process clue. Both would block the pilot's core promise; both are P0 tasks in
  `PILOT_PLAN.md`.
- A third issue: every click is currently classified `DESTRUCTIVE`, so the resolver would stop on
  every click. The pilot adds explicit safety classes.

### What did not change

- The 60–120 hour estimate for Option A is still an estimate, not a commitment. The two-week plan is
  three people at 8.5 / 10 / 10 days, with a cut list and gates.
- The demand is still unproven. Five interviews and three demos are part of the pilot; a no-go is a
  valid result.
- The GUI-plus-real-desktop join is still not proven. That is exactly what G2–G4 exist to prove.
- The four skipped tests are still skipped, not passed.

### Where the forward plan lives

- `PURPOSE.md` — the one sentence and the non-goals.
- `PILOT_REQUIREMENTS.md` — P0/P1/P2/out, acceptance tests, fidelity tiers.
- `PILOT_PLAN.md` — roles, phases, gates, interface contract, risks, falsification.
- `GUIDELINES.md` — how the three people work and what counts as evidence.
- `USER1_TASKS.md`, `USER2_TASKS.md`, `USER3_TASKS.md` — the exact checklists.
