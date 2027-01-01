# Daily log — pilot

Owner: User 1 (`@medamineessid`). Entries are written by whoever performed the work and must say
which checks were actually run. An entry is not evidence that a gate passed.

## 2026-11-30 — D1 preparation (owner work carried out by the AI agent; owner review pending)

- **Purpose, checked against `PURPOSE.md`:** "Once records what you do on your desktop and repeats
  it faithfully — and when the screen has changed, it stops and asks instead of guessing." One
  sentence, no app list, no runtime LLM.
- **P0 list:** `PILOT_REQUIREMENTS.md` §3, P0-01 through P0-13, adopted without removals. Nothing is
  ticked; `EVIDENCE.md` has one empty row per P0.
- **Interface contract:** `PILOT_PLAN.md` §5 adopted as written. The owner confirmed it; confirmation
  from User 2 and User 3 at kickoff is still pending, so **G0 is prepared, not accepted**.
- **Roles:** User 1 `@medamineessid` 8.5 days; User 2 `@AzerNaouai` 10 days (engine, resolver,
  replay, policy); User 3 `@Hedi-Choukeni` 10 days (recorder, review/repair UI, history).
- **Branches:** `pilot/integration` and `pilot/u1-acceptance` created from `6bd5e04`. The docs
  package remains in open PR #40, which is still awaiting a human review.
- **U1-2:** wrote `scripts/probe_policy_bypass.py` and `scripts/probe_consent.py` with four tests
  in `tests/test_probe_scripts.py`. Both probes fail against the unfixed baseline as intended;
  output is in `evidence/safety-probe-baseline.log`. This is **not** G1.

### Falsification rules, in my own words

1. If the approval bypass or the cloud-consent gate cannot be shown green with a probe and tests,
   feature work stops. A desktop app that cannot enforce its own rules is not ready.
2. If a renamed file breaks the workflow and a human cannot point at the new control and retry from
   that step, the general-product claim is wrong. Write the failure and change the product claim;
   do not add a guess.
3. If the second app needs special-case code, this is a per-app tool. Narrow `PURPOSE.md` and say
   so instead of adding an app-name branch.
4. If fewer than three of five people recognise the pain and can name a task they would record, do
   not widen the product. Write the demand result and keep it personal or stop.

A written stop with evidence is a result. Continuing after a failed gate is the failure.

### Next

Run D2 acceptance only after User 2's safety PRs merge and G1 is called. Do not record F1 evidence
before G2, repair evidence before G3, or second-app evidence before G4.

## 2026-11-30 — D2/U1-4: acceptance harness scripts (fake-mode proof only)

- **What exists:** `scripts/accept_common.py` plus `accept_notepad.py`, `accept_f1.py`,
  `accept_repair.py`, and `accept_second_app.py`. Each creates a fresh scratch data folder, runs
  through a persisted `WorkflowService`, prints one JSON report, and exits 0 only for its own PASS
  verdict. Every report includes `acceptance_claim: false`.
- **What was actually run:** each script with `--fake` (inert desktop adapters, no desktop
  mutation). Six tests in `tests/test_accept_harness.py` passed.
- **Results:** `accept_notepad` PASS (4 steps SUCCEEDED, gate G2); `accept_second_app` PASS (7 steps
  SUCCEEDED/VERIFIED, gate G4); `accept_f1` NOT_READY — missing `DOUBLE_CLICK_UI_ELEMENT`,
  `RIGHT_CLICK_UI_ELEMENT`, `SCROLL_UI_ELEMENT`, `PRESS_KEYS`, `FOCUS_WINDOW`; `accept_repair`
  NOT_READY — missing `FOCUS_WINDOW`, the `Ctrl+Alt+P` pick mode, and fresh approval for a retry.
- **Meaning:** this proves the harness logic, not the product features. No real desktop run, no
  Notepad/Calculator interaction, and no gate acceptance occurred. The NOT_READY verdicts are the
  honest consequence of the gate rule: F1 and repair are not implemented in this checkout.
- **`--data-dir`:** added to `app.py` (the one allowed User 1 code exception) so a later real run
  can use an isolated data folder. It needs User 2's review.

## 2026-12-01 — Integration: User 3's recorder work published through an owner PR

- **Why:** User 3 (`@Hedi-Choukeni`) pushed `pilot/u3-events` (head `1aa080a`) and opened PR #43
  against `main`. Its `CI` job passed; only `pr-guards` failed, because `recorder/`, `controller/`,
  `integrations/`, and `docs/ai_engineering_log.md` are owner-only paths and the body had no
  `Task:` line. The guard reserves those paths for owner-authored PRs, so the same commits were
  republished through an owner-authored PR (#46, `pilot/u3-owner-publish` -> `pilot/integration`).
  The merge commit `144f0d5` has `1aa080a` as a parent; no User 3 code was changed.
- **Conflict:** the only merge conflict was the append-only engineering log. Both sides appended
  entries; both sets were kept and the result was checked as a byte-for-byte superset of
  `origin/main` (1819 -> 2251 lines) before committing.
- **Consent probe (L2):** `scripts/probe_consent.py` now exits 0 with
  `0 network calls / 1 network call` on the merged branch. Without consent, `analyze_recording`
  returns the local provider before reading any key; with consent, exactly one request reaches the
  poster. Output is in `evidence/consent-probe-u3.log`.
- **Policy probe (L2):** `scripts/probe_policy_bypass.py` still exits 1 with `BYPASS STILL OPEN`.
  The fallback path attempts the mutating `TYPE_TEXT` step. **G1 is still not called.**
- **P0-09 stays Partial:** the contracted test names
  (`test_no_consent_never_calls_the_poster`, `test_consent_calls_the_configured_provider`,
  `test_no_key_falls_back_to_local`) do not exist on the branch. Equivalent behaviour is covered
  under other names. The mismatch is recorded in `EVIDENCE.md`; User 3 should align the names or
  both owners should change the contract in `PILOT_REQUIREMENTS.md`.
- **Not done:** no real-desktop run, no screenshot review, no gate acceptance.

## 2026-12-01 — G1 policy: the fallback run path refuses desktop mutations

- **Why:** G1 was blocked on `probe_policy_bypass.py` printing `BYPASS STILL OPEN`. User 2 had no
  branch, pull request, or comment on the repository, and the pilot could not advance without this
  refusal. User 1 wrote it in `controller/service.py` (the application service; not engine,
  recorder, or UI code).
- **Change:** `WorkflowService.run_workflow` now raises `WorkflowValidationError` before the runner
  is called when any step kind is in `MUTATING_DESKTOP_KINDS`. The check is up front, so a read-only
  step before a mutating step does not run either. The approved path
  (`run_desktop_approved` with a `DesktopApproval`) is unchanged.
- **Tests:** new `tests/test_run_path_policy.py` with the contracted
  `test_run_workflow_refuses_type_text`, plus a click case, a mixed report-then-type case, and a
  read-only control; new `tests/test_workers.py::test_worker_refuses_mutating_workflow_without_approval`,
  also contracted by P0-03.
- **Observed:** `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0. Adversarial checks passed (click on the fallback,
  mixed workflow, Delete-labelled resolver target, unknown cloud provider, no key). Full suite
  `1105 passed, 4 skipped in 172.57s`. Output is in `evidence/g1-policy-probe.log`.
- **Authorship caveat:** this is an owner-authored policy fix, so it cannot be its own independent
  review. **G1 is not called.** P0-03 is Partial until User 2 or the human owner reads the diff and
  reruns both probes.

## 2026-12-01 — P0-09: the contracted consent test names now exist

- **Why:** the consent behaviour and probe passed, but the three test names frozen in
  `PILOT_REQUIREMENTS.md` §3 did not exist in `tests/test_consent.py`. P0-09 therefore stayed
  Partial even though the behaviour was verified.
- **Change:** User 3's two tests were renamed to the contracted names, and the missing no-key case
  was added:
  - `test_no_consent_never_calls_the_poster` (was `test_denied_consent_stays_local_even_with_a_configured_key`);
  - `test_consent_calls_the_configured_provider` (was `test_analyze_recording_uses_cloud_only_when_allowed`);
  - `test_no_key_falls_back_to_local` (new: consent given, no key, poster must not be called).
  No product code changed. The other consent tests remain.
- **Observed:** the three contracted tests pass (`3 passed`); `tests/test_consent.py` and
  `tests/test_consent_ui.py` -> `14 passed`; `probe_consent.py` -> `0 network calls / 1 network call`,
  exit 0.
- **P0-09:** now has both levels, L0 (the named tests) and L2 (the probe), recorded in
  `EVIDENCE.md`. The rename is mechanical; User 3 is asked to object if it misrepresents his intent.

## 2026-12-02 — User 2 interface review: five step kinds land, four defects fixed

- **Reviewed:** `feat/pilot-u3-interface-pr` at `85f4b1c`, the engine work for issue #44. Merged
  into `pilot/u2-interface-review` from `pilot/integration`, merge commit `cac84d8`, with the fixes
  in `b78a671`.
- **Kept:** the five step kinds (`DOUBLE_CLICK_UI_ELEMENT`, `RIGHT_CLICK_UI_ELEMENT`,
  `SCROLL_UI_ELEMENT`, `PRESS_KEYS`, `FOCUS_WINDOW`), bounded scroll notches, the descriptor
  capture helpers, and the controller route for descriptor steps.
- **Fixed:** `PRESS_KEYS` allowed `win` and used the wrong key-name grammar; `FOCUS_WINDOW` expected
  a nested window object instead of the flat shape in `PILOT_PLAN.md` §5.3; the five new kinds fell
  through to `press_shortcut` in the legacy dispatcher (they now fail closed); and
  `classify_safety` treated a click on **Delete** as reversible. Added the four contracted P0-08
  tests. Removed two duplicated statements left in `engine/workflow.py`.
- **Harness:** `accept_f1.py` now reports `NOT_READY` for the missing provider execution methods
  instead of building an invalid workflow. A step kind existing is not a capability that can run.
- **Not accepted:** User 2's log entry claiming an independent review of issue #50. Issue #50
  received one interface-status comment; the four G1 review steps were not performed. **G1 remains
  uncalled** and P0-03 stays Partial.
- **Observed:** full suite `./.venv/Scripts/python.exe -m pytest -q` -> `1175 passed, 4 skipped in
  155.86s`, exit 0; `ruff check` and `ruff format --check` clean. Settings screenshots regenerated
  at 100% and 150%, viewed, and pixel-identical to the committed versions (0% changed);
  `app.py --diagnose --page settings` reports Anton/Inter and 24×24 icons.
- **P0-08:** Partial. The four contracted tests pass, but the classifier fix is owner-authored and
  needs User 2's review.
- **Still open:** `accept_f1.py` stays `NOT_READY` until the desktop provider implements
  `focus_window`, `double_click_element`, `right_click_element`, `scroll_element`, and
  `press_keys`. No real-desktop run was performed.

## 2026-12-02 — post-merge rerun on `pilot/integration` (`88b0ea2`)

- **Why:** PR #52 merged, so the probes and suite were rerun on the merged commit rather than the
  review branch.
- **Observed:** `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` -> `0 network calls
  / 1 network call`, exit 0; full suite -> `1175 passed, 4 skipped, 1 warning in 156.52s`, exit 0.
  The skips are the two real-desktop tests and the two symlink tests; the warning is the
  pre-existing `tests/test_desktop_engine.py:174` escape sequence.
- **Not a gate:** this is an owner run. G1 still needs User 2's four review steps in issue #50;
  P0-03 and P0-08 stay Partial. Output is saved in `evidence/integration-88b0ea2.log`.
- **Follow-ups filed:** issue #50 reopened for the G1 review, issue #53 for User 2's review of the
  owner fixes, comments on PR #51 (superseded by #52) and PRs #43/#45 (which is current).

## 2026-12-02 — branch cleanup and cold-start handoff

- **Moved forward while waiting on reviews:** audited the open collaborator PRs. #43 and #45 share
  head `1aa080a`, already an ancestor of `pilot/integration`; #51's head `85f4b1c` is also an
  ancestor after #52. Closed all three with the `git merge-base --is-ancestor` evidence; the
  branches are kept. No code was rewritten.
- **Fake harnesses on merged integration:** `accept_notepad` PASS, `accept_second_app` PASS,
  `accept_f1` NOT_READY (five provider methods), `accept_repair` NOT_READY (pick mode and retry
  approval). All carried `acceptance_claim: false`.
- **Handoff:** added `HANDOFF.md` with the verified state, gate table, role assignments, exact
  resume commands and the rules that must not be broken.
- **Not done:** no gate was called and no engine, recorder or UI code was written. G1, P0-03 and
  P0-08 still wait on User 2 or the human owner.

## 2026-12-02 — read-only defect audit while waiting

- **Found #56:** an unexpected smart-replay provider error escapes `WorkflowRunner.run`; the
  desktop and browser branches already convert the same errors into `FAILED` step results. A
  one-line reproduction is in the issue.
- **Found #57:** `classify_safety` reads `kind`, but `RawDraftAction` carries `source_event`. Every
  real draft action is therefore `DESTRUCTIVE`, including a click on Save and a window focus.
  Failing closed is safe, but it makes the #44 mapping unusable as described and leaves P0-08's
  "click on Save is reversible" false for real drafts.
- **Docs:** corrected the `docs/STATE.md` next step that still said A1 had to be wired; added both
  defects to `HANDOFF.md`. Issue #44 received a correction, since `RawDraftAction` cannot be passed
  to `classify_safety` until #57 is fixed.
- **Not done:** no engine code was written for either defect. Both are assigned to User 2. No gate
  was called.

## 2026-12-03 — collaborator work integrated; #60 filed

- **User 2's UIA fix:** reviewed draft PR #61 and cherry-picked only `2105f13` onto
  `pilot/integration` through PR #62 (`6cac950`). `PywinautoSurface` now matches the nested
  `window` identity in workflow step targets and still accepts the legacy flat shape. The
  controlled Qt surface and opt-in acceptance test came with it. Targeted run:
  `30 passed, 2 skipped in 2.48s`; the two skips are the real-desktop tests.
- **User 3's U3-12:** reviewed and merged PR #63 (`0c6f3f3`). The visible-text token check now
  scans the shell pages, sidebar, banner, footer, tooltips/status tips, and every public string in
  `ui.strings`; documented placeholders are allowed. `tests/test_ui_text.py` -> `3 passed`.
  The branch had to be merged with `pilot/integration` because both sides appended to the
  engineering log; the log stays append-only (`check_log_append_only.py origin/main ... --mode
  prefix` -> PASS).
- **Found #60:** `classify_safety` has no reversible `PRESS_KEYS` class, so `ctrl+c` and `ctrl+end`
  are `DESTRUCTIVE`. Only `delete`/`shift+delete` should be. Reproduced and assigned to User 2.
- **Observed on merged integration (`0c6f3f3`):** full suite `1179 passed, 5 skipped in 710.31s`,
  exit 0 (two real-desktop, two symlink, and the new opt-in smart-replay test); both probes pass;
  fake harnesses unchanged: `accept_notepad` PASS, `accept_second_app` PASS, `accept_f1`
  NOT_READY, `accept_repair` NOT_READY. All fake reports carry `acceptance_claim: false`.
- **Not a gate:** no real-desktop run was performed and G1 remains uncalled. PR #61 stays open as
  User 2's draft until a person runs the opt-in test on an interactive Windows session.

## 2026-12-04 — A3 opt-in smart-replay test passes on a real desktop

- **First run failed in the harness, not the product.** The test targeted the helper window by
  `process_id=child.pid`, but the venv `python.exe` is a launcher: `Popen.pid` was the launcher
  (52088) while the Qt window belonged to a grandchild (57384). UIA never matched the target, so
  the test stopped before it acted. Two more harness defects surfaced after that: UIA exposes the
  accessible name, not `setWindowTitle`, so the `WINDOW_TITLE` postcondition never changed; and
  `StepResolution.decision` is a string, so comparing it with `is` failed even when it was correct.
- **Fixed the harness only** (`be9b6dd`): target the controlled window by its stable `class_name`
  (`ReplaySurface`), update the accessible name together with the title, and compare the serialized
  decision by value. Product code was not changed. Filed #65 for the original defect and asked
  User 2 to review/close the owner-authored fix.
- **Observed:** `cmd.exe /c "cd /d <once-repo> && set ONCE_REAL_DESKTOP=1&&
  .venv\Scripts\python.exe -m pytest -q tests\test_smart_replay_real_desktop.py"` ->
  `1 passed in 11.71s` on Windows 11 build 10.0.26300.10075; re-ran at the final commit ->
  `1 passed in 14.85s`. Without the flag: `30 passed, 2 skipped in 1.27s` for the two related
  test files; `ruff check` and `ruff format --check` clean.
- **What it proves:** a saved, approved, descriptor-bearing workflow is reloaded, resolves its
  target after the target control is reordered, clicks it through UI Automation, reruns, and
  persists both runs in history. That is A3 evidence for the approval → rerun loop and the desktop
  adapter against a controlled local Qt window.
- **What it does not prove:** no external application was driven. This is not G2, F1 or a gate;
  the five F1 provider methods are still missing and `accept_f1.py` stays `NOT_READY`. G1 remains
  uncalled because #50 still lacks the four review steps.
- **Merged:** PR #66 (`abcde87`) after CI, SonarCloud and pr-guards passed. Re-ran the opt-in test
  on the merged branch -> `1 passed in 16.22s`. #65 stays open for User 2's independent review.

## 2026-12-04 — P0-05: identity replay in Calculator (L0 + scripted L2)

- **Why:** P0-05 was still "Not started" because the two test names contracted in
  `PILOT_REQUIREMENTS.md` did not exist, and no real Calculator run had been recorded. The resolver
  and adapter already implemented the behaviour; this change adds the missing proof only. No
  product code changed.
- **Added to `tests/test_uia_adapter.py`:**
  - `test_a_moved_control_is_found_by_identity`: the old point now holds `num8Button`; replay must
    choose the moved `num7Button` by automation id, name and role and must not use its old
    coordinates.
  - `test_a_renamed_control_stops_instead_of_guessing`: the recorded id and name are gone and a
    different button sits exactly on the recorded point; the run must stop with nothing clicked.
  - `test_a_real_calculator_control_is_found_after_the_layout_changes` (skipped unless
    `ONCE_REAL_DESKTOP=1`): records seven in Standard, switches to Scientific, replays through
    `SmartReplay`/`UiaTargetAdapter`, and checks Calculator's display changes from 0 to 7.
- **Observed:** L0 command -> `2 passed in 0.09s`; L2 command -> `1 passed in 3.48s` on Windows 11
  build `10.0.26300.10075`; `ruff check` and `ruff format --check` clean. Exact log:
  `evidence/p0-05-calculator-l2.log`.
- **Branch verification (`3bb8d3d` code; docs in PR #69):** full suite -> `1181 passed, 6 skipped
  in 164.85s`, exit 0; `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0. Outputs: `evidence/full-suite-3bb8d3d.log`,
  `evidence/p0-05-branch-probes.log`. The skips are three pre-existing real-desktop tests, the new
  Calculator test, and the two symlink tests.
- **What it proves:** a moved control is re-found by identity rather than by its old point, and a
  control that lost its id and name stops instead of being guessed. The L2 run proves the same path
  in a real external application for one click: resolution `RESOLVED` with `AUTOMATION_ID` and no
  `POSITION`, display 0 -> 7.
- **What it does not prove:** this is not G2, F1, L3 or a gate. It is one click in Calculator, not
  the external-application tour, and the person-owned `REAL_DESKTOP_CHECKLIST.md` was not run.
- **Status:** P0-05 moves to **L0 + L2, Partial**. The tests and the run are owner-authored, so
  User 2 or the human owner must independently rerun them before it can be called passed. PR #69
  carries the change; no gate was called.

## 2026-12-04 — PR #69 merged; post-merge verification

- **Merged:** PR #69 (`6c3cda2`) into `pilot/integration` after CI, SonarCloud and pr-guards passed.
  The only CI failure was `docs/PLAN.md` at 121 lines; it was shortened to 120 without losing the
  P0-05 row, then all checks passed.
- **Post-merge:** full suite on the merged head in a clean worktree -> `1181 passed, 6 skipped in
  231.15s`, exit 0; `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0. Logs: `evidence/full-suite-6c3cda2.log`,
  `evidence/post-merge-6c3cda2-probes.log`.
- **Not changed:** no product code changed in this step. P0-05 stays **Partial** until its
  owner-authored tests and L2 run are independently rerun. No gate was called.

## 2026-12-04 — Windows agent-timeout test flake (#71)

- **Why:** `test_timed_out_agent_with_partial_output_parks_and_restores` failed once in three local
  runs because its 0.5 s timeout could fire before the child Python wrote the files the test checks.
  `test_timed_out_agent_with_mixed_changes_parks_every_change` used the same 0.5 s timeout and has
  the same race.
- **Change:** both tests now use a 2.0 s timeout, still far below the scripts' 30 s sleep. The
  timeout assertion and every parked-output assertion are unchanged. Test-only; no product code.
- **Observed:** both tests -> `2 passed` in three consecutive runs (22.55 s, 21.08 s, 21.48 s);
  full suite on `d5fb5c4` -> `1181 passed, 6 skipped in 318.45s`, exit 0. Log:
  `evidence/full-suite-d5fb5c4.log`.
- **Disclosure:** owner-authored test-only change; User 2 should review the timing change under
  issue #71. No gate was called.

## 2026-12-04 — PR #72 merged; post-merge verification at `5df5127`

- **Merged:** PR #72 (`5df5127`) into `pilot/integration` after CI, SonarCloud and pr-guards passed.
  It raises the two timed-out-agent test timeouts from 0.5 s to 2.0 s without changing any
  assertion or product code.
- **Post-merge:** full suite on the merged head in a clean worktree -> `1181 passed, 6 skipped in
  327.15s`, exit 0; `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0. Logs: `evidence/full-suite-5df5127.log`,
  `evidence/post-merge-5df5127-probes.log`.
- **Still blocked:** G1 (#50) still needs User 2's or the human owner's four independent review
  steps; no gate was called. P0-05 remains **Partial**.

## 2026-12-04 — G1 independent review returned REQUEST CHANGES (#74)

- **Review:** User 2 reviewed `684b9c0` at `5eb816a`. The policy placement passed: `run_workflow`
  refuses before the runner, read-only workflows still run, and the approved route is separate.
  Both probes, `CLICK_UI_ELEMENT` refusal, `REPORT` -> `TYPE_TEXT` refusal, and the policy/worker
  tests passed.
- **Blocking HIGH (#74):** `DesktopApproval` is a public frozen dataclass and
  `run_desktop_approved` checks only `isinstance`. A hand-made approval for a valid workflow can
  run without `approve_desktop_workflow`. Reproduced on `3fdf534`: a hand-made approval for a valid
  `TYPE_TEXT` workflow ran `SUCCEEDED`. The allowlist still applied, but factory provenance was
  bypassed.
- **LOW:** the mixed-workflow test asserted no desktop-provider calls but did not observe whether
  `REPORT` ran before the refusal. The patched test must assert the progress callback never fired.
- **Status:** G1 stays **not called**. User 2 reports a local patch; it must be pushed as a PR,
  reviewed, and the four steps re-run on the patched revision. No engine code was written by the
  owner. Recorded in #50 and #74, `EVIDENCE.md`, `HANDOFF.md`, `docs/STATE.md` and `docs/PLAN.md`.

## 2026-12-04 — P0-13 one-folder packaging passed (L1 + L2)

- **Build:** `python -m PyInstaller once.spec --noconfirm --clean` -> exit 0; log in
  `evidence/p0-13-build.log`.
- **Smoke test:** `dist\Once\Once.exe --smoke-test --data-dir <temp>\once-p013-data`
  -> `EXIT=0`, with isolated `logs`, `once.db`, `recordings`, `workflows`. No user-profile data was
  touched.
- **Defect found:** the first packaged screenshot rendered every glyph as a box because `once.spec`
  shipped `datas=[]`. The spec now collects `assets/fonts`; the rebuilt package renders Anton/Inter.
- **Visual check:** viewed `evidence/p0-13-home-100.png` and `evidence/p0-13-home-150.png` (both
  app-window captures, 56 KB and 93 KB). Text renders correctly; no boxes, clipping or overlap.
- **Tests:** named tests `2 passed in 2.06s`; full suite `1181 passed, 6 skipped in 184.39s`;
  Ruff `All checks passed!`, `361 files already formatted`.
- **Status:** P0-13 is **Passed** at L1 + L2. This is packaging evidence only and does not call a
  gate. G1 remains **not called** pending #74.

## 2026-12-05 — Handoff entrypoint for agent switching

- Added `docs_recovery/RESUME.md` as the stable "read first" entrypoint for a new coding agent.
- Updated `docs_recovery/HANDOFF.md` with current head (`b4331ed`), PR #77 owner-review status,
  and a required update protocol so handoff files stay current across agent switches.
- No product code changed. G1 remains not called.

## 2026-12-06 — Integrate the #74 approval-provenance fix (PR #79)

- **Lane audit:** User 2 = `@AzerNaouai` (id 184276666), User 3 = `@Hedi-Choukeni` (id 319868535).
- **User 2:** PR #77 (`20c1921`) code fix is correct and owner-verified, but `pr-guards` treats
  `engine/`, `controller/`, and `docs/ai_engineering_log.md` as owner-only, so it cannot pass as a
  collaborator PR. It was rebased onto `3cf2e26` and integrated through owner review branch PR #79;
  User 2's commit authorship is preserved. Owner wrote no engine/controller code.
- **User 3:** `hedi-work` @ `1aa080a` is already an ancestor of integration; no open PR and no
  revision required for merged work. Issue #41's checklist is stale (U3-10 consent and U3-12 token
  check are merged). U3-5 mapping remains blocked on #57/#60 and the five missing provider methods.
- **Verification on the integrated commit `aad2e35`:** targeted approval/policy tests `29 passed`;
  #74 reproduction refused; both probes green; full suite `1186 passed, 6 skipped in 252.54s`;
  Ruff clean. PR #79 opened.
- **Gate status:** G1 remains **not called** until User 2 or the human owner re-runs the four steps
  on the merged revision. P0-03 stays Partial.

## 2026-12-06 — #74 fix merged via PR #79 (post-merge verification)

- PR #79 merged as `2411c32`; User 2's commit `20c1921` author is preserved, and the owner wrote
  no engine/controller code. Collaborator PR #77 was closed as superseded.
- Post-merge verification on `2411c32`: `pytest -q` -> `1186 passed, 6 skipped in 247.36s`, exit 0;
  `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` -> `0 network calls / 1 network
  call`, exit 0. Targeted approval/policy tests -> `29 passed`.
- **G1 remains not called.** User 2 or the human owner must re-run the four review steps in #50 on
  `2411c32` and record exact commands/output. P0-03 stays **Partial**.

## 2026-12-06 — Mechanical G1 re-review harness

- Added `scripts/g1_review.py`: prints HEAD, runs `probe_policy_bypass.py`, `probe_consent.py`, and
  the six named policy/approval tests, and exits 0 only when all pass. It explicitly says it is
  evidence, not gate acceptance, and lists the reviewer steps that remain manual.
- Added `tests/test_g1_review.py`: pins the verdict rule (zero exit + expected output) and fails if
  any named test ID no longer exists.
- Why: #74 is fixed at `2411c32`, but G1 still needs User 2 or the human owner to re-run the checks
  on current integration. The harness makes that run one command without replacing the review.
- Verification: `pytest tests/test_g1_review.py tests/test_probe_scripts.py -q` -> `6 passed`;
  `scripts/g1_review.py` -> probes green, `6 passed`, exit 0; Ruff clean.
- **G1 remains not called.** P0-03 stays Partial until the reviewer records the result on #50.

## 2026-12-06 — G1 harness merged and pre-G1 release audit

- PR #81 merged as `ff607e1`. Post-merge `scripts/g1_review.py` exit 0; full suite
  `1188 passed, 6 skipped in 654.61s`.
- Release audit before G1 (review only): `main` is an ancestor of integration, 99 commits ahead,
  73 additions / 39 modifications / 0 deletions, no requirement or storage changes. The two
  committed settings captures (64,681 and 95,658 bytes) were viewed clean at 100% and 150%.
- Branch-protection finding: `main` requires a code-owner approval; the only code owner is the
  owner, so an owner-authored release PR cannot be self-approved. The first release PR should be
  opened by User 2 or User 3 and approved by the owner. Do not admin-merge.
- **G1 remains not called.** P0-03 stays Partial until User 2 or the human owner records the result.

## 2026-12-06 — G1 PASS

- User 2 (`@AzerNaouai`) posted independent verification on #50 at 12:38Z. They reviewed
  `684b9c0..2411c32` on a clean `4d7dcec` tree: harness exit 0, both probes green, six named G1
  tests passed, 56 additional targeted tests passed, all 13 mutating kinds refused, the mixed
  `REPORT` + `TYPE_TEXT` workflow refused before the runner, and forged approvals rejected. They
  stated the limitations: no full suite, no real-desktop automation, and the harness was absent at
  `2411c32` (run on `4d7dcec`; relevant files byte-identical).
- Provenance: the policy code `684b9c0` was written by User 1 and independently reviewed by User 2;
  the #74 fix `20c1921` was written by User 2 and independently reviewed by User 1 before
  integration. No author self-reviewed their own change.
- **Owner decision: G1 PASS.** P0-03 moves to **Passed**. The first `pilot/integration` -> `main`
  release is allowed.
- Release status: `main` is an ancestor, 99 commits ahead, no deletions/dependency/storage changes.
  Branch protection requires a code-owner approval; the only code owner is the owner, so a
  collaborator must open the release PR and the owner approves it. No admin merge.
- User 3 had no new branch, PR, or issue activity in this check.

## 2026-12-06 — U3-6 review page for the new actions

- Every F1 step kind now shows a plain sentence and a "what will happen" line; position-only and
  observation-only steps carry their honesty marks in the row.
- Replayable steps have an "Include this step" checkbox. Unchecked steps are filtered out before the
  existing approval gate, so they never reach the executor; observation-only steps have no checkbox.
- The 960px shell width was fixed: the clipped display title no longer forces a horizontal
  scrollbar, and list rows reflow so the include control and titles stay visible.
- Verification: `tests/test_review_page.py` -> `6 passed`; design/layout/text group -> `39 passed`;
  Windows CI (`scripts/verify.ps1`) -> `1196 passed, 4 skipped`, including `tests/test_review_page.py`;
  100%/150% screenshots viewed at 960x900 and 1600x1000, including bottom and skipped states.
- Live #44 Windows desktop acceptance remains pending; no real-desktop pass is claimed.

## 2026-12-07 — P0-08 completion integrated (PR #93)

- User 2's P0-08 implementation (PR #91, commits `210ba14`/`a9c5ace`) landed through the owner
  review branch as #93 (`46366b2`); the only merge conflict was the append-only engineering log.
- Verified on the merged head: four contracted tests `4 passed`; targeted safety/workflow/provider
  suites `187 passed, 1 skipped`; `scripts/g1_review.py` exit 0 (policy bypass REFUSED, consent
  0 / 1, 6 named tests); local full suite `1311 passed, 6 skipped in 163.06s`; CI and Sonar green.
- P0-08 moves to **Passed at L0**. G1 is not called for this revision; no real-desktop run claimed.
- Closed #44, #53, #56, #57 and #60. Review follow-up: the READ_ONLY-on-state-changing-kind refusal
  covers deterministic paths; smart replay relies on the resolver policy for those steps.

## 2026-12-07 — F1 harness rework, real F1 tour on Character Map

- The F1 harness (`scripts/accept_f1.py` + the shared launch hook in
  `scripts/accept_common.py`) now launches its own scratch application, waits for
  the visible window, drives the F1 steps on the discovered window, and stops
  only the started process. Fake mode uses a fake window title.
- Tests: `tests/test_accept_harness.py` green (fake launch, no hard-coded window
  title, real-launch target shape, fake run not claiming acceptance).
- Real run: `ONCE_REAL_DESKTOP=1 .\.venv\Scripts\python.exe scripts\accept_f1.py`;
  report `mode: real`, `gate: G2`, `acceptance_claim: false`, `status: PASS`,
  `run.status: SUCCEEDED`, all steps `SUCCEEDED`, exit 0; started process stopped
  afterwards (no leftover process).
- The tour clicked the invokable button (`automation_id=103`); it did not click an
  editor. The provider `Edit` refusal remains issue #96.
- G2 is still **not called**; this is harness evidence, not gate acceptance.

## 2026-12-07 — P0-05 rerun, blocked G2 attempt, retry/harness briefs

- CI recovered after the `startup_failure` window: run `47903292923` on `pilot/u1-g2-status-docs`
  completed green, and main dispatch `47910007784` ran. PR #94 merged as `46749ac`; PR #95 merged as
  `a404ebe` (integration head).
- P0-05 rerun with `scripts/p0_05_review.py` on `a239865`: L0 `2 passed in 0.33s`, L2 Calculator
  Standard → Scientific `1 passed in 5.60s`, `p005_exit=0`. The owner ran it, so this is not the
  independent confirmation P0-05 needs; P0-05 stays **Partial**.
- G2 attempt: a modified Notepad document was already open. The harness expects
  `Untitled - Notepad`; the focus step failed at 5 s and every later step was `SKIPPED`, exit 1.
  No input reached any application. G2 remains **not called**; nothing is claimed from the attempt.
- Inspection after the failure found two harness/provider defects: `accept_f1.py` has no
  `LAUNCH_APPLICATION` step, so its `CLOSE_APPLICATION` is refused (`registered=false`); and
  `click_element` refuses `Edit`/`Document` before reaching its center fallback, so the editor click
  would fail even with a clean window.
- Scoped `tasks/TASK-023.md` (retry/repair backend: overrides, start-at-step, fresh approval,
  repairs, history link) to unblock U3-8/U3-9, and `tasks/TASK-024.md` (F1 harness launches its own
  window and closes only its own PID). The provider click guard is filed as #96 for User 2.
- No owner-written engine/UI code. No gate was called.

## 2026-12-08 — Uninterrupted session: four items advanced (record of what was done)

Owner granted a broad, uninterrupted pass on 2026-12-08 and asked for everything to be
documented. Four branches were cut from `pilot/integration 582939f`; nothing is pushed, no PR is
open, and no gate was called.

- `pilot/u3-evidence-merge` (`8751880`) — TASK-022: `docs_recovery/evidence/u3-summary.md`,
  `scripts/capture_u3_evidence.py` and the six `shots/u3-evidence/` captures published; the stale
  #85/#87 rows corrected. Re-viewing the captures found a real overlap in the cloud-consent
  dialog (1 px at 100%, 23 px at 150%), recorded there and fixed on the next branch.
- `pilot/u2-96-edit-click-fallback` (`8b36276`) — issue #96 option A: `Edit`/`Document` use the
  existing verified centre fallback; every other non-invokable control is still refused. Provider
  file `69 passed`; full suite `1318 passed, 6 skipped`; Ruff clean. No real-desktop run; G2 not
  called.
- `pilot/u1-dialog-fit` (`068f08d`) — `fit_dialog_to_content()` in `ui/motion.py`, called by all
  four dialog surfaces, so a word-wrapped layout can no longer squeeze its last items. New
  geometry test; full suite `1315 passed, 6 skipped`; 100%/150% captures regenerated with the real
  Inter font and viewed (8 px gap at both scales).
- `pilot/u1-v2-v4-approval` (this branch) — V2/V4: the approval panel sits under the banner, its
  step list is bounded to 96–140 px, and the page scrolls it into view; the approval-pending state
  keeps the "Run" label and says "Waiting for your approval before this run starts.". New
  long-list geometry test plus pending-label assertions. `capture_ui_defects.py --out` captures at
  960x600 and 1920x1020 were regenerated and viewed; they are stored as
  `docs/ui-reference/my-automations-approval-after-*.png`.

Not done: nothing pushed, no PRs, no issue comments, no G2/G3 call, no real-desktop automation.

## 2026-12-08 — Row overflow, hero height, band rhythm, V9 detail, V3 toolbar (stacked on PR #104)

Intent: the four review PRs were published; next unblocked work was the UI polish the fresh
captures exposed. Branch `pilot/u1-row-overflow` is stacked on `pilot/u1-v2-v4-approval` (`9e1276f`)
because PR #104 edits `ui/pages/my_automations.py`; it is stacked rather than conflicting.

What the regenerated captures showed (before):
- 960x600 Home: the hero was squeezed below its own height, so the 128px display lines painted over
  the subtitle and both buttons; the one-line subtitle was also cut mid-word.
- 960x600 My automations: a long automation name pushed the status chip past the row edge and the
  Run / Open / Delete buttons out of the page entirely, so the actions were unreachable. Activity
  and Home had the same pattern (see V11 in `docs/UI_DEFECTS.md`).
- 960x600 My automations: the banner said only that some files could not be read (V9), the toolbar
  was present with nothing saved, and a one-step approval left 96px of empty tan area.
- Header bands: 4px between the micro label and the 72px title (V7).

Changes, in the order they were made:
1. `ui/components/labels.py` (new): `ElidedLabel` keeps the full text for data/tooltips, paints it
   elided, reports a zero minimum width, and owns the row's leftover width. Used by Home recent
   runs, Activity run rows and My automations rows (title and caption).
2. Home scrolls (`ScrollPage`) and the hero holds `sizeHint` height, so a short window scrolls
   instead of compressing the display type; the hero subtitle elides with a tooltip.
3. `hero_box_height()` returns max(0.85 line box, Anton cap height + 2): the 0.85 box is 109px
   against a 110px cap, which made the two display lines touch at 150%. The design test now pins
   the new invariant instead of the literal 109.
4. `band.py` uses one 12px rhythm (SPACING_MD) between micro, title and subtitle.
5. V9: `WorkflowService.unreadable_workflows()` returns (file name, plain reason), stripping
   absolute paths and naming invalid JSON; the banner lists up to four, then "…and N more.".
6. Approval panel fits the step list to its rows (fixed height, capped at 140px), so one step no
   longer leaves 96px empty.
7. The My automations toolbar hides while nothing is saved.

Defect found in my own first attempt, and fixed: with an `Ignored` size policy the title label has
no width when it sits next to a stretch, so all row names rendered blank at 1920. The title now
takes `stretch=1` in all three rows and `tests/test_row_overflow.py` asserts the painted text is
non-empty, so the blank-name regression cannot come back silently.

Verification actually run:
- `pytest -q` -> `1324 passed, 6 skipped in 212.41s` (exit 0), after a first run caught the design
  constant and a doc citation and both were corrected.
- `ruff check` on every changed file -> clean.
- Regenerated `scripts/capture_ui_defects.py` at 960x600 and 1920x1020, plus `QT_SCALE_FACTOR=1.5`,
  and viewed: `docs/ui-reference/home-hero-after-960x600.png`,
  `home-hero-after-1920x1020.png`, `home-hero-after-960x600-scale1-5.png`,
  `my-automations-rows-after-960x600.png`, `my-automations-rows-after-1920x1020.png`.
- `app.py --screenshot ... --page home` and `--page automations` exit 0; the Home capture was
  viewed and renders the hero at the real 1280x820 default without overlap.
- V10 (chip over the title) could not be reproduced at 960, 1920 or 150%; no code changed and the
  doc says so.
Not done: no gate called, no real-desktop run, nothing pushed yet at the time of writing.

## 2026-12-08 — D5 and D6 closed (same branch, PR #106)

Intent: after the V-items, the only open UI rows were the two PARTIAL D-items; both were small and
verifiable, so they went into the same branch instead of a new one.

- D5: the details line prefixed every message with `Error:` (`_show_page_error`, the delete failure
  and `_on_run_failed`), so it read like a log line next to a banner that already carried the
  severity. The prefix is gone; the plain sentence stays.
- D6: a run started on My automations wrote history but only that page refreshed, so Activity and
  Home kept the pre-run list until the user switched pages. The page now emits `run_recorded` from
  `_on_run_finished`; the shell refreshes `activity_page` and `home_page` from it.
- Tests: `tests/test_my_automations_page.py` (signal emitted, plain message) and
  `tests/test_shell.py` (both pages refreshed). `tests/test_shell.py` -> `34 passed in 21.63s`;
  `tests/test_my_automations_page.py` -> `24 passed in 1.30s`; `ruff check` clean on all four files.
- No gate called; no real-desktop run. Branch stays stacked on PR #104.

## 2026-12-08 — Activity list measured its rows instead of assuming ROW_HEIGHT (V12)

Intent: V11 fixed the Activity row layout, but that page had never been captured at 960, so it was
captured before claiming it: the elision worked, and a second defect showed up under it.

- `ui/pages/activity.py` set `_history_list` to `12 + runs * (ROW_HEIGHT + 12)`. A one-line caption
  row is shorter than `ROW_HEIGHT`, so three runs left ~150px of empty list box and pushed `Select a
  run to see details.` to the bottom of the page. The list now sums its real
  `sizeHintForRow(i)` values (capped at 520px, floored at one `ROW_HEIGHT`).
- Test: `tests/test_activity_page.py::test_the_run_list_is_as_tall_as_the_rows_it_holds`;
  `tests/test_activity_page.py` -> `10 passed in 1.73s`.
- Captures viewed: `docs/ui-reference/activity-runs-after-960x600.png` and
  `docs/ui-reference/activity-runs-after-1920x1020.png`; the details card now sits directly under the
  last run at 960.
- No gate called; no real-desktop run.
## 2026-12-08 — TASK-022 U3 evidence summary and captures landed

- Brought `docs_recovery/evidence/u3-summary.md`, `scripts/capture_u3_evidence.py` and the six
  `shots/u3-evidence/*.png` from `pilot/u3-evidence` onto a fresh `pilot/u3-evidence-merge` branch
  from `pilot/integration` `582939f` (PR #100 merge).
- Corrected the stale statements: U3-5 part 2 merged via PR #85 (`a7f6d75`), U3-6 merged via
  PR #87 (`d63e691`). U3-8, U3-9 and U3-11 stay **not done** with the same reasons.
- Every capture is app-window only and under 140 KB; all six were opened again.
- Re-ran the 100% capture script on the merged tree: exit 0, three files at `960x900`,
  `1600x1000` and `520x470`. The 150% regeneration run was stopped before it finished, so the
  committed 150% captures remain the 2026-12-06 originals; that is recorded in the summary.
- Found and recorded a real layout defect: the cloud-consent dialog's two buttons overlap, by 1 px
  at 100% (y=374 vs y=374) and 23 px at 150% (y=334 vs y=312 on a `520x355` dialog), measured with
  a geometry probe. No `ui/` change was made; TASK-022 out of scope. A fix needs its own brief.
- `ruff check scripts/capture_u3_evidence.py` -> `All checks passed!`. No gate was called.

## 2026-12-08 — Publish the four branches, refresh stale handoff docs

Intent: the four finished branches from the previous pass were only local. Publish them so the
collaborators can review, then correct the two stale statements the handoff still carried.

- Pushed `pilot/u3-evidence-merge`, `pilot/u2-96-edit-click-fallback`, `pilot/u1-dialog-fit`,
  `pilot/u1-v2-v4-approval` (each exactly 1 ahead / 0 behind `origin/pilot/integration` `582939f`)
  and opened PRs #101, #102, #103, #104 into `pilot/integration`. PR bodies state the branch's own
  test output, what was not verified, and that no gate was called.
- Corrected `docs_recovery/HANDOFF.md`: head/date, the four open PRs, the "five step kinds cannot
  execute" claim (they dispatch to provider methods since `a7f6d75`; the *real-desktop* tour is
  what is unproven), and the #74 line (fixed and merged as `2411c32`).
- Corrected `docs_recovery/RESUME.md` (current-state block) and `docs/STATE.md` (head, defects
  list, next steps). `STATE.md` stays at its 80-line governance limit.
- Verification: `pytest -q tests/test_governance_docs.py tests/test_docs_index.py
  tests/test_team_plan_docs.py` -> `25 passed in 1.77s`.

## 2026-12-08 — Handoff knows about PR #106 and the later fixes

Intent: #105's handoff was written before #106 existed, so a merged #105 would have hidden the
newer PR and the D5/D6/V11/V12 fixes.

- `docs_recovery/HANDOFF.md`: added the #105/#106 entries with their branch names and the fact that
  #106 is stacked on #104.
- `docs/STATE.md`: the known-defects list now says V3/V6/V7/V9/V11/V12 and D5/D6 are fixed on #106,
  and V10 was not reproducible. The file stays at its 80-line limit.
- Verification: `pytest -q tests/test_governance_docs.py tests/test_docs_index.py
  tests/test_team_plan_docs.py` (rerun below before the push).

## 2026-12-08 — Merge pass: PRs #101–#107 integrated; #105 is the final docs refresh

Intent: the owner authorized "do all necessary checks, fix all the issues and then merge". The
review PRs were merged into `pilot/integration` after CI and local verification; #105 was refreshed
to record the final state.

- Merged: #101 (`44e328b`), #102 (`c53f90a`), #103 (`aa7b13d`), #104 (`5c9ecaa`).
- #106 was opened against the stacked #104 branch, so GitHub merged it there as `efbfc07`; the
  follow-up PR #107 (`8732979`) carried the same 27-file change into `pilot/integration`.
- `docs_recovery/DAILY_LOG.md` conflicted on each refresh because every UI PR appends an entry; each
  conflict was resolved by keeping both entries, with no content dropped.
- Checks actually run: full `pytest -q` on the #106 stack -> `1328 passed, 6 skipped in 625.41s`;
  refreshed #104 -> 23 targeted tests passed; refreshed #106 -> 106 targeted tests passed and ruff
  clean on `ui/`, `controller/`, `tests/`, `scripts/`; docs governance -> 43 passed.
- CI, SonarCloud and pr-guards were green on #101–#104, #106 and #107. #105 is this docs-only
  refresh.
- No gate was called. #96's click fallback is merged but still needs an independent real-desktop
  run before the issue closes. V10 remains unreproduced. G2 remains not called.

## 2026-12-08 — Post-merge verification at 32b35a7

- Confirmed the final integration head after #105 merged: `32b35a7`.
- `pytest -q` -> `1333 passed, 6 skipped in 240.53s` (exit 0).
- `scripts/probe_policy_bypass.py` -> `REFUSED`, exit 0; `scripts/probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0; `scripts/g1_review.py` -> PASS, exit 0 (its manual
  reviewer steps remain the reviewer's job).
- `ruff check` / `format --check` on `app.py engine storage controller ui integrations tests scripts
  recorder` -> clean; the only `ruff check .` errors are untracked `tmp/` and `qtcheck.py` scratch.
- No gate was called. #96 and #18 stay open for independent real-desktop/visual verification.

## 2026-12-08 — Repair backend, repair panel, and honest G3 harness

Intent: "fix everything, then advance as much as possible" and then "document everything, build
a repair panel, prep G2/G3 runs".

- Backend (committed earlier as `d753fbb`, docs `2c73592`): migration 2 (`target_overrides`,
  `repairs`), `storage/overrides.py`, `workflow_fingerprint`, `start_at_step_id`/`overrides` in
  the runner, and `repair_step`/`save_override`/`retry_from_step`/`record_repair`/`list_repairs`
  in the controller. `retry_from_step` later gained `allowed_root` so a path check after the
  repaired step can be verified instead of returning INCONCLUSIVE.
- Panel (`08fc3d7`): `ui/pages/repair.py` plus an Activity **Repair** action on a run that has a
  failed step. The panel shows the failed step and its reason, reads the control under the pointer
  with Ctrl+Alt+P through `controller/pick.py` (never clicks it), saves the target for one step,
  approves the updated workflow through `engine.desktop.approve_desktop_workflow`, and retries
  off the GUI thread through a new `RepairRetryWorker`. A new pick supersedes a saved target, so
  the target that runs is always the one just picked and saved.
- Harness: `scripts/accept_repair.py --fake` now drives the real contract end to end with inert
  adapters: fail at the click, save an override, approve the updated workflow, retry from that
  step, and report `first_run_status: FAILED`, `prior_step_status: SKIPPED`,
  `repairs_recorded: 1`, `real_pick: false`, `real_click: false`. It still carries
  `acceptance_claim: false` and calls no gate.
- Defects found: (1) the old harness workflow was invalid twice — its click target used `path`
  instead of `window`/`element`, and its verify target was a JSON object instead of an absolute
  path; it had never run because the harness returned NOT_READY first. (2) Both mutating harness
  steps lacked a safety class, so the run stopped on the focus step. (3) `--scratch-root` produced
  a relative data dir, which the validator rejects for path steps. (4) At 728px the banner's
  unwrapped title pushed Dismiss off the page; the title now wraps and the panel keeps titles
  short. (5) The panel re-enabled **Save** after a retry and kept a stale override when a new
  control was picked; both are fixed.
- Checks actually run: targeted suites green (`tests/test_repair_panel.py` 10 passed; panel +
  harness + repair 33 passed; `tests/test_ui_text.py` + panel + harness 25 passed); `ruff check .`
  clean; `ruff format .` applied; full suite recorded in the PR/commit; `app.py --shell
  --smoke-test` exit 0; `app.py --screenshot --page repair` at 100% and 150% and the panel's
  picked/retried states at 100%, 150% and 728px were captured and viewed.
- No gate was called. G2 and G3 remain not called; `docs/RUN_SHEET_G2.md` and
  `docs/RUN_SHEET_G3.md` are prepared for an independent reviewer.
- Follow-up commit: added the two tests that were missing from the first pass — Activity's
  **Repair** action opening the panel through the shell (and staying hidden on a run with no
  failed step), and `retry_from_step(allowed_root=...)` verifying a path step that comes after the
  repaired step. The G2 sheet also records the one behaviour the code review could not settle:
  the centre-click fallback does not check which window is topmost at the click point.

## 2026-12-08 — Centre click now checks the window under the point

- `integrations/windows_desktop.py`: the coordinate fallback for `Edit`/`Document` and patternless
  controls re-resolves the element, then reads the top-level window under the computed centre
  (`Desktop.from_point(...).top_level_parent()`). It clicks only when that window has the same
  title, class and process as the window the element was resolved in; a covered point is refused
  with "another window is in front", and an unreadable point is refused rather than clicked.
  Success evidence now carries `topmost=verified`; refusals carry `topmost=covered` or
  `topmost=unreadable`.
- Tests: two new named tests (covering window, unreadable point) plus `topmost=verified` in the
  existing `Edit` success test; `tests/test_windows_desktop.py` -> `71 passed`.
- This is tests-only evidence until the G2 run confirms an ordinary `Edit` click still lands;
  `docs/RUN_SHEET_G2.md` step 3 now asks for exactly that.

## 2026-12-08 — A repair retry can be stopped, and the plan is current again

- `retry_from_step` accepts `cancel_check` and passes it to `run_desktop_approved`, so the footer
  **Stop** and `Ctrl+Alt+Q` now stop a repair retry like every other run. `RepairRetryWorker` owns
  the cancel event, `RepairPage.worker` exposes the live worker, and `MainWindow._stop_active_run`
  includes it. A cancelled retry is reported `CANCELLED` (the pending step is `SKIPPED` with
  "Skipped because the workflow was cancelled."), performs no action, and is still linked in
  `repairs`.
- Tests: `test_a_cancelled_retry_is_reported_and_still_linked` (service),
  `test_the_repair_worker_carries_a_cancel_check` and
  `test_the_shell_stop_reaches_a_live_repair_retry` (wiring). Repair files now collect 35 tests.
- `docs/PLAN.md` head and status paragraph refreshed to `32be044`: the repair loop is implemented
  and tests-only, G2/G3 are not called, and the run sheets are waiting for a reviewer. No task
  checkbox was ticked.

## 2026-12-08 — A live repair retry is owned at close and navigation

- `RepairPage.shutdown` now calls `cancel_and_join`, which sets the retry's cooperative cancel flag
  and joins the thread (or registers it for a safe exit) instead of only quitting its event loop.
  Closing the window during a retry can no longer leave the engine acting while the database closes
  or detach an uncancelled `QThread`.
- `MainWindow._open_repair` refuses to open another run while `repair_page.worker` is live and shows
  "A repair is still running", so finished results are never displayed under a different failed
  step.
- Tests: `test_closing_the_window_cancels_and_joins_a_live_retry`,
  `test_activity_repair_does_not_replace_a_running_retry`. Repair files now collect 37 tests;
  `pytest -q` -> `1377 passed, 6 skipped in 193.10s`; `ruff check .` clean. Captures of the busy
  shell were viewed at 960/1280/1600 logical width and at `QT_SCALE_FACTOR=1.5`, plus the repair
  page at 100%/150%. No real desktop action; G2/G3 not called.

## 2026-12-08 — A saved repair target survives a restart

- `WorkflowService.saved_override_for_step` returns a stored target only when applying it to the
  current workflow reproduces its stored `workflow_fingerprint`. Reopening the panel after leaving
  it, or after restarting Once, now restores the descriptor, saved-override id and repaired
  workflow, enables retry, and shows "Saved target restored". The restart test loads the workflow
  from its JSON file, because the picked descriptor exists only in SQLite.
- An edited workflow no longer offers the old target: the panel shows "The saved target is out of
  date", leaves retry disabled, and runs nothing. The panel banner is cleared when the empty state
  is shown, and the no-failure warning is now shown after that reset so it stays visible.
- `docs/RUN_SHEET_G3.md` step 6 now expects the restored-target and out-of-date messages.
- Tests: `test_a_saved_target_is_found_after_a_restart`,
  `test_a_saved_target_is_not_found_after_the_workflow_changes`,
  `test_a_saved_target_is_restored_when_the_panel_reopens`,
  `test_a_saved_target_is_not_restored_after_the_workflow_changes`, plus the banner assertion in
  `test_a_run_that_did_not_fail_offers_nothing_to_repair`. Repair/override files collect 41 tests;
  `pytest -q` -> `1381 passed, 6 skipped in 179.94s`; `ruff check .` clean. Restored-target captures
  were viewed at 100%/150% and 960/1600 logical width; the stale warning at 100%/150%. No real
  desktop action; G2/G3 not called.

## 2026-12-08 — Sonar new-code gate cleared on the repair stack

- Grouped the two over-parameterised constructors instead of suppressing S107: `PointerInput`
  in `PywinautoDesktopActions` and `RepairStores.for_connection` in `WorkflowService`.
  `storage/overrides.py` now maps rows through `dict(row)`, and the redundant `JSONDecodeError`
  catch is gone. Three test-only findings were also fixed.
- Tests: `pytest -q` -> `1381 passed, 6 skipped in 147.46s`; `ruff check .` clean. PR #109 at
  `ad40b84` is green on CI, pr-guards and SonarCloud (0 new-code issues, reliability A), merge
  state CLEAN. Nothing merged. No real desktop action; G2/G3 not called.

## 2026-12-09 — The integration branch now carries the repair stack

- Found while measuring the branch lead: the 14 repair commits existed only on the local
  `pilot/integration` and on the pushed `pilot/repair-loop`. `origin/pilot/integration` was still
  `5008f39` (PR #108), so the documented resume command
  `git switch pilot/integration && git pull --ff-only` produced a tree with no migration 2, no
  `ui/pages/repair.py`, no `storage/overrides.py` and no fingerprint/`start_at_step_id` runner.
- Fix: `git push origin pilot/integration` fast-forwarded the remote `5008f39..43c0a40`. Pre-flight
  and the verified result are in `docs/integration-publish-plan.md`: ancestor check exit 0, remote
  had no commit the local branch lacked (`0 14`), branch not protected, no `*.db`/`*.env`/binary in
  the diff, all 8 captures under 300 KB.
- Verified after the push: `origin/pilot/integration` is `43c0a40` (branch API), local and remote
  agree (`0 0`), `pilot/repair-loop` is 2 ahead (`ad40b84`, `3e9ad63`), integration is 83 ahead of
  `main`. PR #109 stayed open and CLEAN; GitHub still showed its cached base `5008f39` right after
  the push, while `compare/43c0a40...3e9ad63` already reported `ahead_by: 2, files: 12`. The cache
  did not clear within ~10 minutes, through a second push (`2184fa8`, CI `48241472592` pass) and a
  PR-body edit: the PR page still listed 17 commits and 45 files. The PR body now states the real
  3-commit delta and how to read it; `docs/integration-publish-plan.md` keeps the full record.
- Gap left open: `.github/workflows/tests.yml` triggers on `push` to `main` and on pull requests,
  so a push to `pilot/integration` runs no CI; the tree's evidence is PR #109's green run
  `48179437654` and the local `1381 passed, 6 skipped`. No real desktop action; G2/G3 not called.

## 2026-12-09 — CI on the integration branch, a recomputed PR, and #109 merged

- `pilot/integration` had no check of its own head: `.github/workflows/tests.yml` triggered on
  `push` to `main` and on pull requests only. `8ce8d6d` adds `pilot/integration` to the push
  branches, and `tests/test_ci.py` now pins both names instead of `main` alone. Verified after the
  merge: push run `48245596926` on `31d5b75` -> `success` in 6m18s.
- PR #109's page kept a stale base (`5008f39`, 18 commits, 45 files) through three pushes and a body
  edit. Closing and reopening the PR recomputed it: base `43c0a40`, 5 commits, 16 files, `+366/-68`.
  Reopening also started pull-request run `48244558890` -> `success` (CI 7m26s, SonarCloud,
  pr-guards).
- `gh pr merge 109 --merge` merged the review commits into `pilot/integration` as `31d5b75`
  ("Merge pull request #109 from medamineessid/pilot/repair-loop"). `main` is untouched at
  `c0561d3`; a release PR still needs an independent code-owner review. No gate was called and no
  real desktop action was performed; G2/G3 remain not called.

## 2026-12-09 — Audit: stale scope claims in the docs and one UI comment

Read-only audit after the merge, with four contradictions corrected (no behaviour change):

- `AGENTS.md` said "the repair UI is not built yet"; `ui/pages/repair.py` exists, is routed from
  Activity, and has a test file. It now says the loop is tested only with no real-desktop run.
- `docs/known_limits.md` said "No permanent deletion ... anywhere in the app", while
  `WorkflowService.delete_automation` unlinks the workflow JSON and `delete_runs` deletes run rows
  after the confirmation dialog. The page now describes what the code does; its header was also
  five weeks stale (`main f2e6ca3`, 2026-11-26).
- `docs_recovery/EVIDENCE.md` listed P0-06, P0-07, P0-10 and P0-11 as "Not started" although pick
  mode, the repair loop, restart persistence and cancellation are implemented and tested. Their
  rows now link the owner-run tests (16 passed on 2026-12-09) as Partial; none claims L3 or an
  independent check.
- `ui/strings.py`'s module comment still described smart replay as observation-only and typing as
  "spec and lab only" (2026-11-23). Typing is the `TYPE_TEXT` step kind and smart replay is behind
  its Settings switch.

Also updated: `docs/STATE.md`, `docs/README.md`, `docs/PLAN.md` heads, and the plan doc's cached PR
count (17 -> 18 commits, matching the GitHub observation).

## 2026-12-09 — Plan after the merge, and the stale "what next" text it exposed

`docs/repair-loop-next-plan.md` records the ordered steps after PR #109: keep the published state
honest (S1, done), two owner scope rulings (S2 smart replay global vs per-app, S3 acceptance-checker
copy), the G3 real-desktop run (S4), an independent Notepad `Edit` run for #96 (S5), and the release
PR to `main` (S6, blocked on a collaborator author).

Acting on S1 found four more stale claims, all corrected:

- `HANDOFF.md` still told User 2 the repair stack was "local-only (`57bf7cf`, 14 commits ahead of
  `origin`), so the owner must publish it" — it is merged and published.
- `RESUME.md` said integration was 99 commits ahead (it is 91) and that the "first `main` release"
  was still allowed, after `main` was released once at `c0561d3`.
- `docs/gaps-and-risks.md` still listed V2/V4 and V6/V7/V9/V10 as open, although #104 and #106
  fixed them and V10 was not reproduced; those rows are replaced by the two scope questions.
- Both handoff heads named `31d5b75`; they now name `56d732a`, and the verification table gains the
  integration-push CI row.

No behaviour changed; no gate was called.

## 2026-12-09 — Release readiness, architecture drift, and an honest checker card

Three fronts advanced after the plan landed:

- **S6 readiness is now measured, not assumed:** local full suite `1381 passed, 6 skipped in
  170.55s` (exit 0); `probe_policy_bypass.py` -> `REFUSED`; `probe_consent.py` -> `0 network calls /
  1 network call`; integration is 91 ahead, `134 files, +10691/-859`, zero deleted files, no
  dependency change. It *does* add migration 2, so RESUME's "no storage changes" was wrong and the
  release note must mention the schema upgrade.
- **Architecture drift:** `docs_recovery/ARCHITECTURE.md` still titled §5.5 "implemented, not wired
  into the app" and claimed `app.py`/`controller/`/`ui/` never read the flag. The controller does
  (`smart_replay_enabled`, `_active_smart_replay`). `CURRENT_SCOPE.md` (2026-11-27) now carries a
  historical-snapshot banner so nobody reads "smart replay not wired" as current.
- **S3 copy:** the Settings card said "The checker reruns acceptance cases…" while it runs a command
  the person configures. It now says so. Captures at 100% and 150% were generated and viewed: one
  line at 100%, clean two-line wrap at 150%, no clipped or overlapping text; `--diagnose` reports
  Anton/Inter and 24x24 icons. Whether the feature ships at all remains the owner's call, and it is
  recorded that way in `docs/gaps-and-risks.md`.

Nothing ran on a real desktop; G2/G3 are still not called.

## 2026-12-09 — Changelog caught up to the merged state

`CHANGELOG.md` still ended at 2026-11-26. It gains a 2026-12-09 section for the repair loop landing
(PR #109, `31d5b75`), the publish fast-forward, the CI trigger on `pilot/integration`, the
recomputed PR base, and the corrected claims (repair UI, deletion, evidence rows, checker copy). It
states that earlier December changes are in the engineering log rather than reconstructed, and its
header hash is `bfb9ff3`.

## 2026-12-09 — Release PR prepared, not opened

`docs/release-pr-pilot-integration.md` holds the `pilot/integration` -> `main` release: a copy-paste
body, the migration-2 note, the collaborator's pre-flight commands, and merge conditions verified
against the live settings. It is deliberately not an open PR — CODEOWNERS needs an owner review, the
owner is the only code owner, and GitHub forbids self-approval, so a collaborator must author it.

Facts in it were measured, not copied: `git rev-list` -> `0 94`, 138 files, `+10811/-867`, 0 deleted
files, no dependency changes; migration 2 creates `target_overrides` and `repairs` and backs the
database up to `once.db.v1.bak` first; `main` protection needs 1 approval + code-owner + `CI`, and
only merge commits are enabled. The diff figures are placeholders in the body because they move with
every commit.

## 2026-12-09 — UI audit harness made trustworthy (TASK-007)

Ported draft PR #12's harness onto current integration as `feat/ui-audit-harness` and fixed the
measurement, not the assertions. Visibility now follows the explicit-hide chain and every ancestor
scroll viewport; button colours come from the rendered window instead of `widget.grab()` (which
rendered transparent buttons black); scroll content below the fold is no longer "off-screen"; elided
labels are not "clipped"; dialogs are measured in their own coordinates; required elements prefer the
visible duplicate and search the root itself. Stale spec names were replaced (`heroSecondaryButton`,
`myAutomationsToolbar`, `bannerDismiss`, `tokenDialog`, `parameterDialog`), and the hero rule now
matches the right-hung accent line.

Result: 10 harness tests pass and fail on the broken fixtures. The real shell at 100% reports 9
findings that are real defects: parameter-dialog OK/Cancel contrast (1.08:1, 1.89:1), the details
title cut mid-word at 960px, the workflow list overlapping the details label at 1280x800, and a
running row's button at 1.69:1. Captures were viewed. TASK-007's "pass on the real shell" is not met;
fixing those three defects is UI work outside the brief.

## 2026-12-09 — UI audit harness: SonarCloud new-code debt cleared in code

SonarCloud listed 20 open new-code issues on PR #111: S3776 cognitive complexity in
`check_containment`, `check_text_clipped` and `check_buttons`; S1172 unused `page` rule
parameters; S8705/S8707 via the removed `--out` CLI path; S7632 bad suppression syntax;
S9100 yield-based fixture; duplicated-lines density 5.2% > 3%. Code now: rule signatures
drop the unused `page`, `--out` is gone (the audit child owns its temp folder and prints
its report path), the noqa comment is `# noqa: S603`, the `qt_app` fixture returns, and
every `Finding(...)` construction goes through `_finding` / `_widget_name`.

Verification: `ruff format --check .` -> `393 files already formatted`; `ruff check .` ->
`All checks passed!`; `pytest -q` -> `1391 passed, 6 skipped`; `pytest -q
tests/test_ui_audit.py` -> `10 passed`; `python scripts/ui_audit.py --scale 100
--offscreen` -> 9 findings (unchanged). The Sonar re-analysis after push is the open
question.

## 2026-12-13 — UI audit clean; G2 and G3 ready for their reviewers

Took `feat/ui-audit-harness` from "9 findings, some of them harness noise" to a clean
real-platform audit, and fixed the two real defects it found (the parameter dialog's
platform buttons, the details title cut mid-word). Measurement fixes: skip a stacked page
that is not current, settle the layout before measuring, allow only the designed
`BAND_CROP_PX` title overhang, and make `--scale`/`--offscreen` actually apply on the
single-scale path (it previously reported a scale it never set).

Verification: `ruff check .` -> All checks passed!; `ruff format --check .` -> 393 files
already formatted; `pytest -q` -> `1395 passed, 6 skipped in 149.91s`; `scripts/ui_audit.py`
on the real Windows platform (3 scales x 3 sizes) -> `total: 0`, exit 0; offscreen
100/125/150 -> `findings: 0` each with `"platform": "offscreen"`; details, automations and
parameter-dialog captures at 100% and 150% viewed.

Gate preparation: all four `accept_*.py --fake` harnesses report `"status": "PASS"` with
`"acceptance_claim": false` (wiring only, never evidence). G2 is assigned to User 2
(`tasks/TASK-025.md` + `docs/RUN_SHEET_G2.md`) and G3 to User 3 (`tasks/TASK-026.md` +
`docs/RUN_SHEET_G3.md`); both sheets were re-checked against this tree (labels in
`ui/strings.py`, `requirements*.txt`, the log path). **No gate was called: G1 PASSED;
G2-G5 not called.**

## 2026-12-13 — 10-day gate sprint adopted

Rules changed so the gates can close by 2026-12-23, because the observed cadence (owner
near-daily; Users 2 and 3 in roughly one-day bursts, last active 2026-12-07) cannot meet
a two-week full-time plan. Independence, not identity, is the only requirement to run a
gate; one runner may clear G2 and G3 in one sitting; the tested head is frozen per run;
each gate gets one fix round; every person posts a daily line on PR #111; only the owner
moves a gate row. Dates: G2/G3 2026-12-15, G4 2026-12-17, G5 2026-12-23, release PR
2026-12-22. The dated plan is `docs_recovery/GATE_PLAN_10_DAYS.md`; the old two-week day
plans are marked historical. Docs only; no gate was called.

## 2026-12-13 — sprint compressed 10 days → 4 (floor 3)

The earlier entry today set a 10-day calendar; it is superseded. Engineering was never
the constraint (each run is 1–3 h), and the padding only delayed the real risk. New
target: **G2 and G3 on D1 (2026-12-14), G4 on D2, G5 and the decision pack on D3, release
and retro on D4 (2026-12-17)**. Floor is 3 days (2026-12-16) if the G5 sessions are already
booked; 5 days (2026-12-18) if the D1 review changes the head and the runs move to D2
morning. Nothing was waived: independence, head freeze, one fix round on the next working
day, owner-only gate rows, real-desktop evidence, reviewed release PR. G4 now has its run
sheet (`docs/RUN_SHEET_G4.md`, Calculator harness). Plan: `docs_recovery/GATE_SPRINT_PLAN.md`.
Docs only; no gate was called.

## 2026-12-13 — D1 started early: gate fixed, code frozen at 1ef35e1

PR #111's Sonar gate was red on the previous head: the `--scale` value reached a path join and
the audit child's argv (S8707/S8705) and the capture script carried a copy of the fixture
builder (4.8% duplication, required ≤3%). Fixed the causes in `1ef35e1` — canonical scale, one
fixture module — no suppressions. Checks on that hash: SonarCloud passed, CI success,
`pr-guards` success, `1395 passed, 6 skipped`.

That hash is the frozen code the gates run on; runs check out `git switch --detach 1ef35e1`
(docs commits after it are docs only). G4 now has `docs/RUN_SHEET_G4.md`, and Users 2 and 3
were asked on PR #111 to review with `docs/REVIEW_PR111.md` (30 min) and say whether they can
run G2/G3 today. No gate was called; the merge of #111 waits for the review.

## 2026-12-14 — docs pass: personal-data neutralisation and README truth

Neutralised the real mailbox in `docs/archive/8266c03.diff` and the owner's
`C:\Users\<user>\...` paths across the tracked docs, evidence captures and the
`scripts/mvp_*probe*.py` setup;
the append-only engineering log keeps six older entries and is recorded as a known gap.
README now matches STATE: smart replay is wired behind the default-off Settings switch, the
repair loop is listed tests-only, and the UI audit is PR #111. Repaired the TASK-005 and
TASK-006 briefs. Verification: `ruff check .` -> `All checks passed!`;
`pytest -q` -> `1395 passed, 6 skipped in 182.18s`. Docs and dev probes only; no gate called.

### 2026-12-14 — gate preflight and PR triage (same day, later)

- **Run sheets:** G2, G3 and G4 now name the frozen hash `1ef35e1` and the detached checkout, so a
  runner cannot test the wrong head. Re-verified today: all four `accept_*.py --fake` harnesses
  report `PASS` with `acceptance_claim: false`; `g1_review.py` exit 0; the policy-bypass probe
  refuses the mutating step; the consent probe makes 0 calls without consent and 1 with.
- **Pristine delta:** `git diff --name-only 1ef35e1..HEAD` has nothing under `engine/`,
  `controller/`, `ui/`, `storage/`, `integrations/` or `tests/` — the freeze still describes the
  code under test.
- **Review queue:** `docs_recovery/REVIEW_QUEUE_2026-12-14.md`. #113/#115/#116 pass their targeted
  tests (`7`, `22`, `11 passed`) and fail `pr-guards` only on owner-only paths; #114 overclaims one
  regenerated capture; #110 reuses `tasks/TASK-025.md` and adds a second G4 sheet.
- **Blocked:** PR #111 still has 0 reviews. No gate was called.

## 2026-12-17 — D4: owner PR reviews, integration of U3 fixes, gate outcome

- **Reviewed and merged to `pilot/integration`:** #117 (`21c6237`, evidence template),
  #118 (`1c0d4bd`, privacy checklist), #119 (`92c3aa7`, pick-one dialog + read-only run
  report), #120 (`dba8e9c`, two new scenario-lab cases). Each had CI, SonarCloud and
  pr-guards green. Checks run locally by the owner: `tests/test_docs_truth.py` `1 passed`
  (#117, #118); `tests/test_run_report.py tests/test_shell.py tests/test_b4_status_labels.py
  tests/test_contrast.py` `81 passed` (#119); `tests/test_scenarios_lab.py` `8 passed`
  (#120). All six #119 captures were viewed: no clipped text, no internal ids, Activity
  highlight held. The audit script was not run for #119 because TASK-007 is not on that base.
- **#113, #115, #116 integrated via owner PR #121** (`089f3a1`): Hedi's commits were
  cherry-picked onto `pilot/integration` with authorship preserved; the three PRs failed
  `pr-guards` structurally on owner-only paths. No code was rewritten. Local checks:
  `tests/test_migrations.py tests/test_storage_safety.py tests/test_history.py
  tests/test_repair.py tests/test_controller_service.py` -> `37 passed`; `ruff check .` ->
  `All checks passed!`. #121 was green on CI, SonarCloud and pr-guards before merge.
  Old PRs #113/#115/#116 closed as superseded.
- **#114 reviewed: changes requested.** Only five of the six captures changed;
  `consent-dialog-scale1.png` (100%) is byte-identical to the base, so the "all six
  regenerated / both scales" sentences are not supported. Fix is the author's.
- **Gates:** no independent runner posted a record for G2, G3, G4 or G5. All four remain
  **not called**. The release PR #112 stays open; the owner decision is still to be written.
  #111 still has 0 reviews. Review queue: `docs_recovery/REVIEW_QUEUE_2026-12-17.md`.

## 2026-12-17 — D4 close: salvage #110, written release decision, preflight re-check

- **#110 closed as superseded; PR #122 opened** (`docs/salvage-feasibility-review`). Brings
  only `docs/feasibility-study.md` and `docs/pilot-review.md` from #110, with salvage status
  lines, plus `tasks/TASK-027.md` and a log entry; it drops #110's overwrite of
  `tasks/TASK-025.md`, its duplicate G4 sheet and its stale rewrites. On that branch:
  `tests/test_docs_index.py tests/test_docs_truth.py tests/test_governance_docs.py
  tests/test_team_plan_docs.py` -> `26 passed`; `ruff check .` -> `All checks passed!`;
  `ruff format --check .` -> `393 files already formatted`.
- **D4 decision written** (`docs_recovery/D4_RELEASE_DECISION.md`): **G5 DEFER** (0 real
  participants observed) and **release DEFER** (PR #112 unmerged), with the conditions to
  revisit the release. `EVIDENCE.md`, `HANDOFF.md`, `RESUME.md` and `STATE.md` updated to match.
- **Preflight re-check on `feat/ui-audit-harness` @ `a74e6cd`** (code still `1ef35e1`:
  `git diff --name-only 1ef35e1..HEAD` has 0 files under code or test dirs):
  `.venv/Scripts/python.exe -m pytest -q` -> `1395 passed, 6 skipped in 161.60s`;
  `ruff check .` -> `All checks passed!`; `ruff format --check .` -> `401 files already
  formatted`; `scripts/ui_audit.py --scale 100 --offscreen` -> `findings: 0`;
  `scripts/g1_review.py` -> both probes PASS; all four `accept_*.py --fake` -> `PASS` with
  `acceptance_claim: false` (wiring only, never gate evidence). Note: the system Python
  lacks `pynput`, so checks must use `.venv/Scripts/python.exe`; the earlier system-Python
  `accept_repair.py --fake` failure was that environment gap, not a product defect.
- **#114** still awaits the author's capture-claim fix; **#111** still has 0 reviews. No gate
  was called.

## 2026-12-10 — Release PR opened; U3 status corrected against the merged repair loop

Opened the `pilot/integration` -> `main` release PR as a collaborator (#112, head `6f71c22`) using
the body prepared in `docs/release-pr-pilot-integration.md`; no code and no extra commit were added.
`CI` passed on the release head (`1383 passed, 4 skipped`, `ALL CHECKS PASSED`), and `pr-guards`
passed through the release exemption. SonarCloud then failed the quality gate on five
`python:S6663` findings in `storage/history.py` (the `sqlite3.Row` string-key pattern). The one-file
fix is #113 (`dict(row)` in `_record`): `CI` pass (`1383 passed, 4 skipped`), SonarCloud pass,
and one expected structural `pr-guards` failure because `storage/` is owner-only for collaborators.
The release waits on the owner merging #113, then its body figures and checks will be refreshed.

Regenerated five captures on `6f71c22` (activity at 100% and 150%, consent at 150%) and viewed all
six; the 100% consent capture is unchanged from 2026-12-08.
The old consent-button overlap is gone; the dialog now measures 520x458 at 100% and 780x584 at
150%. `tests/test_contrast.py tests/test_ui_text.py` -> `33 passed`; `app.py --diagnose` reports
Anton/Inter and 24x24 icons. Corrected `docs_recovery/evidence/u3-summary.md`: U3-8 is implemented
(core flow, tests only), U3-9 is Partial (the failed/repair/retry link is stored and shown in the
panel, but Activity has no grouped story or resolution evidence), U3-11 is still not done, and
U3-12's captures are current. No gate is called and no live desktop run is claimed.

## 2026-12-17 — Closing owner pass: #111/#125/#126 merged, gate sheets re-frozen at `fed15d9`

- **Merged into `pilot/integration`:** #125 (`3806634`) and #126 (`64fc8a3`) docs PRs reviewed and
  merged; PR #111 approved by User 3 (`@Hedi-Choukeni`) on the UI half and merged as `fed15d9`.
  User 2's audit half of `docs/REVIEW_PR111.md` was not reviewed before merge; the two
  non-blocking doc corrections from User 3's review (saved-row title label, `5 passed` in
  `tests/test_parameters.py`) are applied to the review doc.
- **Re-freeze:** no gate run had been made on `1ef35e1`, so the run sheets G2/G3/G4 and
  TASK-025/TASK-026 now point at the code head `fed15d9`; `D4_RELEASE_DECISION.md`,
  `REVIEW_QUEUE_2026-12-17.md`, `EVIDENCE.md`, `HANDOFF.md`, `RESUME.md` and `STATE.md` updated.
- **Owner checks on `fed15d9`** (not gate evidence): `.venv/Scripts/python.exe -m pytest -q` ->
  `1409 passed, 6 skipped in 158.51s` (exit 0); `.venv/Scripts/ruff.exe check .` -> `All checks
  passed!`; `ruff format --check .` -> `412 files already formatted`;
  `scripts/ui_audit.py --scale 100 --offscreen` -> `findings: 0` (exit 0); `scripts/g1_review.py`
  -> exit 0; `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0; all four `accept_*.py --fake` -> `PASS` with
  `acceptance_claim: false`; `grep -rn "Calculator" --include=*.py engine integrations controller
  storage recorder` -> no matches.
- **Gates:** no gate was called. G2, G3, G4 and G5 remain **not called**; the D4 decision stays
  **G5 DEFER, release DEFER** (PR #112 unmerged; condition 1 now met, conditions 2–5 remain).
  Not verified: any real Windows desktop run or gate sheet in this pass.

## 2026-12-17 — Next-window assignments written for User 2 and User 3

- Added the current assignments at the top of `docs_recovery/USER2_TASKS.md` (G2 first, G4
  second, G5 help, optional PR #111 audit-half review) and `docs_recovery/USER3_TASKS.md` (G3
  first, G4 second, G5 help); added a matching "Next window assignments" section in
  `docs_recovery/HANDOFF.md`, pointed `docs_recovery/RESUME.md` at it, and named PR #112 as the
  place to post each record template in the G2/G3/G4 run sheets and TASK-025/TASK-026.
- Owner diagnostic note: this Windows PC is French (`fr-FR`). Running the G4 Calculator harness
  as an owner check stopped at `seven` because the window title was `Calculatrice`; the G4 sheet
  requires English UI and says to stop on another language. No code or harness was changed, the
  harness's Calculator was closed, no gate was called, and this is not gate evidence.

## 2026-12-17 — UI polish merged (#129): UI recheck fixes and freeze moved to `e3e6c70`

- **UI recheck:** fresh real `app.py` captures at 100% and 150% (`shots/tmp/ui-recheck-2026-12-17`,
  ignored) and the full real-Windows audit (`total: 0`) found four visible defects: the invisible
  Settings checkbox indicator, the clipped Home Build arrow at 150% (missing pixmap DPR), the
  full-width Repair "Go to Activity" action, and the blank Details canvas.
- **Fix (PR #129, code commit `e3e6c70`):** set the pixmap DPR in `render_icon_pixmap`; added
  tokenised `QCheckBox` indicator styles with a visible border and check mark; left-aligned the
  `EmptyState` action; hid the Details canvas until a workflow or proposal is loaded. Focused
  tests cover the DPR, stylesheet/asset, action width and canvas visibility.
- **Verification on `e3e6c70`** (not gate evidence): full suite `1412 passed, 6 skipped in 196.91s`
  (exit 0); Ruff clean; real-Windows UI audit `total: 0`; 12 fresh app captures at 100%/150%,
  crops, and the checked delete dialog capture viewed; `g1_review.py` exit 0; policy probe refused
  mutating workflow, consent probe `0 / 1`; four fake harnesses `PASS` with `acceptance_claim:
  false`. No gate called; G2-G5 remain **not called**, release stays **DEFER**.
- **Freeze:** active run sheets, TASK-025/026 and state/handoff docs moved from `fed15d9` to
  `e3e6c70`; `fed15d9` and `1ef35e1` were superseded before any gate run. Build this on a fresh
  docs branch; code PR #129 is already merged.

## 2026-12-18 — 5-day handover window: Users 2 and 3 take the remaining work

- **Decision:** Users 2 and 3 proposed to take the remainder because the contribution is uneven.
  Git snapshot (`--all --no-merges`): owner 593 of 656 commits (90.4%), including 87
  owner-authored commits with a Copilot co-author trailer and 12 with a Codebuff co-author trailer
  (the owner reports 86 + 11; ±1 counting difference); User 3 54 (8.2%), User 2 7 (1.1%),
  Copilot-author 2 (0.3%). Net lines: owner 127,909 of 140,597 (91.0%). Without any AI
  co-author trailer the owner's direct commits are 494 of 656 (75.3%). The owner accepted: the
  remaining work is the independent evidence work the owner cannot do (G2/G3/G4 runs, G5
  sessions, PR #112 upkeep).
- **New plan:** `docs_recovery/NEXT_WINDOW_PLAN.md` — D1 Fri 2026-12-18 → D5 Tue 2026-12-22,
  hard stop 18:00 on D5. User 2: G2 D1, G4 D2, G5 P1–P2; User 3: G3 D1, PR #112 fresh D2, G5
  P3–P4; owner reads records, updates gate rows/`EVIDENCE.md`, reviews as code owner and writes
  the decision. Daily line and records on PR #112.
- **Rules updated:** `AGENTS.md` (Gate run rules), `docs/COLLABORATOR.md`; active docs
  `docs/STATE.md`, `docs_recovery/USER2_TASKS.md`, `USER3_TASKS.md`, `HANDOFF.md`, `RESUME.md`,
  `D4_RELEASE_DECISION.md`, `GATE_SPRINT_PLAN.md` (historical note),
  `REVIEW_QUEUE_2026-12-17.md` (next actions superseded).
- **Checks:** docs tests `26 passed in 1.40s`; `ruff check .` `All checks passed!`; `ruff format
  --check .` `413 files already formatted`; `docs/STATE.md` 80 lines (limit 80). Code unchanged
  at `e3e6c70`; no gate called; G2–G5 remain **not called** and D4 stays **G5 DEFER, release
  DEFER**.

## 2026-12-21 — G2 frozen-head conflict resolved; QA Framework authorized

- **Resolution (issue #132):** confirmed `e3e6c70` (`e3e6c70bccd34f72c0322d690fbaa8317dcaecb9`)
  as the authoritative gate code head. The stale `fed15d9` text was the older docs copy inside
  the frozen commit (PR #130 corrected it on `pilot/integration` after the freeze). Active run
  sheets G2/G3/G4 and TASK-025/026 now say to read the sheet and brief from the docs head on
  `origin/pilot/integration`, not from the checked-out frozen tree; `docs_recovery/GATE_FREEZE.md`
  records the rule and `tests/test_gate_freeze_docs.py` guards it.
- **G2 baseline confirmed:** on `e3e6c70` full suite `1412 passed, 6 skipped`;
  `accept_notepad.py --fake`, `accept_second_app.py --fake`, `accept_f1.py --fake` each `PASS`
  with `acceptance_claim: false` (wiring only; never G2 evidence). Reviewer must not have authored
  PR #102/#103/#104/#106 and must use an English Windows 10/11 x64 PC at 100% and 150%.
- **QA Framework:** `tasks/TASK-028.md` authorizes the v1.1/v1.2 stacked work (baseline,
  evidence integrity, Git attribution, JUnit/parser hardening, protected CI workflow/test
  changes). Local branches remain unpushed; owner review required before merge.
- **Checks:** targeted docs/freeze tests `29 passed in 0.13s`; `ruff check .` `All checks
  passed!`; `ruff format --check .` `416 files already formatted`; `docs/STATE.md` 80 lines.
  Code unchanged at `e3e6c70`; no gate called; G2–G5 remain **not called**; D4 stays **G5
  DEFER, release DEFER**.

## 2026-12-21 — G3 dry-run blockers fixed; freeze moved to `6585635`; acceleration plan

- **Owner-side fix (not gate evidence):** PR #134 (`6585635`, merged as `414415c`; `tasks/TASK-029.md`)
  is owner-authored (AI-assisted; disclosed, independent review owed). It fixes User 3's
  2026-12-20 G3 dry-run blockers: editor kind selector and `FOCUS_WINDOW`, authorized-folder
  forwarding/persistence, repair retry with smart replay off (picked element identity copied
  into deterministic target), real process clue (`explorer.exe`), refusal of unnamed password
  fields via UIA property `30019`, honest failed-retry label, readable inspector combos and no
  horizontal scrollbar, and read-only `scripts/show_run_evidence.py` for run ids/`override_applied`.
- **Checks on `6585635`** (owner checks only; no real-desktop run): `.venv/Scripts/python.exe -m
  pytest -q` -> `1436 passed, 6 skipped in 218.86s` (exit 0); `ruff check .` -> `All checks
  passed!`; `ruff format --check .` -> `418 files already formatted`; four `accept_*.py --fake`
  -> `PASS` with `acceptance_claim: false` (repair block `first_run_status: FAILED`,
  `prior_step_status: SKIPPED`, `repairs_recorded: 1`, `real_pick: false`, `real_click: false`);
  `probe_policy_bypass.py` -> `REFUSED` (exit 0); `probe_consent.py` -> `0 network calls / 1
  network call` (exit 0); `g1_review.py` -> exit 0; `app.py --diagnose` -> exit 0 (Anton/Inter,
  24x24 icons). 100% app captures of the editor inspector and failed-retry repair history were
  viewed under `shots/tmp/g3-fixes/`; offscreen 960/1600 and 150% captures were layout-only
  because the offscreen platform has no bundled fonts; 150% native on this PC is screen-height
  constrained. No real desktop was touched.
- **Re-freeze:** `docs_recovery/GATE_FREEZE.md` now names `6585635`
  (`6585635999b29629dff85a8b0bd9ee455ab2c3c3`, superseded `e3e6c70`, `fed15d9`, `1ef35e1`
  before any gate run); G2/G3/G4 sheets and TASK-025/026 updated together (G3 sheet covers the
  real editor, Explorer row picking, evidence helper and honest history); PR #112 refreshed and
  announced.
- **Acceleration plan:** `docs_recovery/ACCELERATION_PLAN_2026-12-21.md` issued — G2 (User 2) and
  G3 (User 3) in parallel today; G4 after G2 in the same sitting (User 2, basis stated) or
  another independent runner; G5 recruitment now and sessions after G2 is read; owner reads
  records within 2 hours and writes the dated decision by 17:00 on 2026-12-22; hard stop 18:00.
- **Docs verification:** targeted `pytest -q tests/test_gate_freeze_docs.py tests/test_docs_index.py
  tests/test_docs_truth.py tests/test_governance_docs.py tests/test_team_plan_docs.py` -> `29
  passed in 0.17s`; `docs/STATE.md` 78 lines (limit 80); `docs/PLAN.md` 119 lines (limit 120);
  `ruff check .` `All checks passed!`; `ruff format --check .` `420 files already formatted`.
- **Gates:** no gate was called; **G2–G5 remain not called**; PR #112 stays open and **DEFER**
  (G5 DEFER, release DEFER).
- **Owner daily line 2026-12-21:** done — PR #134 merged, freeze `6585635`, docs and acceleration
  plan, #112 announcement; next — read G2/G3/G4 records within 2 hours, update rows/evidence,
  review #112 when green, read G5 rows; blocker — no gate runs posted yet and no G5 participant
  bookings yet; Users 2/3 to run G2/G3/G4 and recruit now.

## 2026-12-22 — Day 5: QA Framework merged, G3 editor safety blocker fixed, freeze moved to 421070b

- **QA Framework stack merged (PR #139, `6fa983a`).** User 2's #136/#137/#138 could not merge
  as collaborator PRs (#136 touches `.github/workflows/tests.yml`, an owner-only path; #137/#138
  lacked a `Task:` line). The owner opened PR #139 with User 2's commits preserved unchanged and
  fixed the two SonarCloud gate failures in `c8678fc`: the S5863 reliability bug on #136
  (`assert new_run_id() != new_run_id()`) and the 3.9% new-code duplication on #137 (shared
  `tests/qa_helpers.py` fixture; 4 duplicated blocks removed). Log entry `2ba6108`; docs update
  `5fa6bdf`. CI, `pr-guards` and SonarCloud passed (quality gate OK: reliability A, 0.6%
  new-code duplication). #137/#138 were closed as superseded; #136 was auto-marked merged.
  Tests only; no gate called.
- **G3 blocker fix merged (PR #140, merge `1cce42f`; head `421070b`, code commit `e6879b3`).**
  Decision: option 1 of User 3's two options. `WorkflowEditorSession.update_step` re-derives
  `safety` with `classify_safety` when the step kind changes and no explicit class was given, so
  an editor-built `CLICK_UI_ELEMENT` is `REVERSIBLE` and runs. Target-only edits keep the stored
  class, so a recorded `CLOSE_APPLICATION` with save evidence is not downgraded. Brief
  `tasks/TASK-030.md`; tests in `tests/test_controller_editor.py` (kind-change classes and an
  editor-built click running through `WorkflowRunner`) and `tests/test_editor_inspector.py`.
  Owner-authored (AI-assisted, disclosed); User 3 did not author it and may rerun G3.
- **Checks on `421070b`** (owner only, not gate evidence): full suite `1655 passed, 6 skipped in
  169.75s`; Ruff format/check clean; four `accept_*.py --fake` `PASS` with
  `acceptance_claim: false` (repair block `first_run_status: FAILED`, `prior_step_status:
  SKIPPED`, `repairs_recorded: 1`, `real_pick: false`, `real_click: false`); policy probe
  `REFUSED`; consent probe `0 network calls / 1 network call`; `g1_review.py` exit 0. CI,
  `pr-guards` and SonarCloud were green on PR #139 and PR #140.
- **Freeze moved to `421070b`** (`421070bf7cb5c9de137a3e1b91ca2b639a6118e0`): `GATE_FREEZE.md`,
  the G2/G3/G4 sheets and TASK-025/026 were updated together; `EVIDENCE.md`, `HANDOFF.md`,
  `RESUME.md`, `STATE.md` and `PLAN.md` were refreshed; the announcement is posted on PR #112
  before any run. G2–G5 remain **not called**; PR #112 stays unmerged (release DEFER).
- **Docs checks:** targeted docs tests `63 passed in 15.89s`; `docs/STATE.md` 77 lines (limit
  80); `docs/PLAN.md` 118 lines (limit 120).

## 2026-12-22 (afternoon) — G3 record posted: owner read prep, G4 withdrawal recorded, stale docs fixed

- **Trigger:** User 3 reported the G3 record posted on PR #112, the local suite matching the
  baseline, G2 is User 2's, G4 withdrawn, and G5 needs participants. Owner asked to advance what is
  possible and document every step.
- **List of what can move now (made before acting):** (1) verify the posted G3 record against the
  sheet, the frozen head and the independence rule for the owner read; (2) fix stale tracked docs
  that still say G3 has no record, G4 is ready to run, the frozen head is `6585635`, or G4 is still
  assigned; (3) record the G4 withdrawal that was only in a PR comment; (4) record the G5 blockers;
  (5) leave the G3 gate row and the release decision unmoved, because the owner must read and
  decide, G2 has no record, G4 is withdrawn and G5 has no participants.
- **Plan incoherences found and fixed before acting:** G3 status was stale in HANDOFF, EVIDENCE,
  STATE, PLAN, RESUME, D4, RUN_SHEET_G3 and TASK-026; G4 was still "ready" in GATE_FREEZE,
  RUN_SHEET_G4, HANDOFF, USER2_TASKS, ACCELERATION_PLAN and NEXT_WINDOW_PLAN while the owner had
  withdrawn it on PR #112 (2026-12-21); USER2_TASKS, USER3_TASKS, D4, ACCELERATION_PLAN and
  NEXT_WINDOW_PLAN still named head `6585635`; the G5 pack did not say its "G2 record read"
  precondition is unmet. Plan corrected to keep every gate "not called" and to mark G4 withdrawn.
- **Checks and evidence (this session, 2026-12-22):**
  - PR #112 G3 record by User 3 at 2026-12-22 12:45 UTC; correction at 13:31 UTC (local suite
    `1655 passed, 6 skipped`, matching the owner baseline; earlier 4 Chrome + 1 `git_sha` failures
    were environment-only). Record head: `421070b docs(log): record the G3 editor safety fix entry`.
  - `git log -1 --oneline 421070b` -> `421070b docs(log): record the G3 editor safety fix entry`;
    `git diff --name-only 421070b..origin/pilot/integration` -> only `docs/*` and `tasks/*` files
    (code head still `421070b`).
  - Independence basis for the owner read: repair files (`d753fbb`, `08fc3d7`, `7d46884`, `57bf7cf`,
    `6585635`) are owner-authored; User 3 authored `d9699ca` (`_validate_approved_overrides` in
    `controller/service.py`), on the approved run path exercised by the retry, so the owner must
    state that basis before calling G3.
  - Record template complete (all 17 lines); baseline `ba73c888` SUCCEEDED; failed run `0003305e`
    (`Could not find the 'once-g3-target' listitem in g3-run-final. after 1 attempt(s).`); retry
    `96536fbd` SUCCEEDED with step 1 `SKIPPED` / `Not repeated: completed in an earlier run.` and
    `override_applied=step-2`; restart restore and stale-target refusal verified.
  - `accept_repair.py --fake` on the tree -> exit 0, `status: PASS`, `acceptance_claim: false`,
    `first_run_status: FAILED`, `prior_step_status: SKIPPED`, `repairs_recorded: 1`, `real_pick:
    false`, `real_click: false`.
  - PR #112 head `1efa211`: `gh pr checks 112` -> CI pass, pr-guards pass; SonarCloud quality gate
    passed comment 12:24 UTC. Release DEFER.
  - Docs changes in commit `d255eb5` (16 files); docs tests `63 passed in 6.37s`;
    `ruff format --check .` `442 files already formatted`; `ruff check .` `All checks passed!`;
    `docs/STATE.md` 76 lines (limit 80); `docs/PLAN.md` 118 lines (limit 120).
- **Not done / not possible now:** G3 row not moved (owner decision pending); G2 not run and no
  record (User 2); G4 not run (withdrawn, no eligible runner); G5 blocked (participants and the
  G2-read precondition); independent review of PR #134/#140 still owed; release stays DEFER;
  nothing pushed.

## 2026-12-22 (afternoon, owner decision) — G3 called PASS; window-close decision written

- **Owner action taken:** read User 3's G3 record (PR #112, 12:45 UTC, correction 13:31 UTC, on
  frozen `421070b`) into a decision and called **G3 PASS 2026-12-22**. Independence basis stated:
  User 3 did not author the repair panel/backend, pick mode, override storage or history UI
  (owner-authored `d753fbb`, `08fc3d7`, `7d46884`, `57bf7cf`, `6585635`); `d9699ca` is an
  approved-override safety guard in the shared approval gate, not the repair behaviour under test.
- **Updated:** `docs_recovery/HANDOFF.md`, `docs_recovery/EVIDENCE.md` (G3 row; P0-06 and P0-07 to
  Passed at L0 + L3), `docs_recovery/D4_RELEASE_DECISION.md` (dated 2026-12-22 decision: G3 PASS,
  G2 not called, G4 withdrawn, G5 DEFER, release DEFER; gate-state table), `docs/STATE.md`,
  `docs/PLAN.md`, `docs_recovery/RESUME.md`, `docs_recovery/GATE_FREEZE.md`,
  `docs/RUN_SHEET_G3.md`, `tasks/TASK-026.md`, `docs_recovery/USER3_TASKS.md`, `AGENTS.md`
  (gate table, freeze pointer, known limitations).
- **Decision on remaining items:** G2 stays not called (no record from User 2); G4 stays withdrawn
  (no eligible independent runner); G5 stays DEFER (0 participants and "G2 record read" unmet);
  PR #112 head `1efa211` is green on CI, pr-guards and SonarCloud but release stays DEFER
  (conditions 2, 4, 5 open; condition 5 written). Independent review of PR #134/#140 still owed.
  No product code or test changed; no push.
- **Checks:** `wc -l docs/STATE.md docs/PLAN.md` -> 74 and 118 lines; docs tests `63 passed in
  2.30s`; `ruff format --check .` -> `442 files already formatted`; `ruff check .` -> `All checks
  passed!`; commit `0f4e1e1` (docs) plus the log commit.

## 2026-12-22 (evening) — Issue #143: G2 launch troubleshooting added to the run sheet

- **Report:** User 2 opened issue #143: on stale `6585635` `python app.py` is not on PATH, and
  `.venv\Scripts\python.exe app.py` returned to the prompt with no window and no output; his
  tests and fake harnesses passed. G2 stays Not called.
- **Owner check:** the current `421070b` launch works here: existing Python 3.14.3 venv and a
  fresh Python 3.12.6 venv (`requirements-dev.txt`) both ran `app.py --smoke-test` exit 0, and
  `app.py` stayed running until the timeout (exit 124; log `Once started (smoke_test=False,
  shell=False)`). `app.py` is identical between `6585635` and `421070b`. Root cause on User 2's
  machine is not known yet; no product code changed.
- **Action:** `docs/RUN_SHEET_G2.md` now has the corrected pip command, a before-step-1 start
  check, and issue #143 diagnostics (exit code, once.log tail, `QT_QPA_PLATFORM`, interactive
  desktop, fresh venv, crash code). Asked User 2 on issue #143 for the exit code and log tail and
  to move to `421070b`.
- **Checks:** docs tests `63 passed in 14.72s`; append-only log guard PASS; ruff clean.

## 2026-12-23 (early) — Owner recording test failed; shell-noise fix branch; PR #145 reopened and reviewed

- **Owner practice (not gate evidence):** checks 1–2 passed (Home/sidebar/Record+Build, no overlap;
  cloud consent dialog shows "Keep it local" and "Send this recording for analysis."). Recording
  failed in both local and cloud choices with "Automation could not finish." Read-only inspection
  of `%LOCALAPPDATA%/Once`: both saved drafts began with `FOCUS_WINDOW` `Rechercher`
  (`SearchHost.exe`; the Windows key is never recorded). Runs `892713e0-284e-4700-a548-5b2c1af2e4e6`
  and `8881bc2c-ff6d-4ff9-9102-ca2d340622ac` FAILED at `observation-1` with "The identified window
  was not found within 5 seconds, so focus was not changed." and skipped the rest. Earlier attempt
  `recording-1797979992928957600` has only two `WindowsTerminal` title events; cause not reproduced.
  Notepad closed without a save prompt and left a post-close `Fermer` click. See
  `docs/recording-walkthrough.md`.
- **Fix branch:** cherry-picked `520b87d` onto `origin/pilot/integration` as `dc29469` on
  `fix/recording-noise-2026-12-23`; added `tasks/TASK-032.md` and docs (`recording-walkthrough.md`,
  `first_run.md`, `REAL_DESKTOP_CHECKLIST.md`, `README.md`, `STATE.md`, `HANDOFF.md`, `RESUME.md`).
  Old saved workflows are not rewritten; delete and re-record. Tests only; no real-desktop replay;
  no gate called or moved; freeze stays `421070b`.
- **PR #145:** closed and reopened to trigger a fresh `pull_request` run (old run failed because its
  event payload had the old body); `pr-guards` passes; owner review APPROVED (AI-assisted review on
  the owner account; selector change matches `window_matches()` and the helper's accessible name;
  opt-in real-desktop run still pending).
- **Checks:** targeted tests `108 passed in 2.32s`; docs tests `63 passed in 4.67s`; ruff format
  `444 files already formatted`; ruff check `All checks passed!`; append-only guard PASS on both
  logs; STATE 76 lines, PLAN 118 lines.

## 2026-12-23 (later) — PR #145 and PR #146 merged; merged head checked

- **PR #145** (`fix/issue-65-window-selector`, User 2): CI pass `12m2s`, `pr-guards` pass,
  SonarCloud pass; owner code-owner review APPROVED; merged as `9c1e730` at 09:36:17Z. The
  opt-in `ONCE_REAL_DESKTOP=1` real-desktop run is still pending as the PR says.
- **PR #146** (`fix/recording-noise-2026-12-23`, owner-authored AI-assisted, brief
  `tasks/TASK-032.md`): CI pass `12m5s`, `pr-guards` pass, SonarCloud pass; merged as `538f211`
  at 09:36:25Z. Local `pilot/integration` pulled to `538f211`.
- **Merged-tree checks:** `app.py --smoke-test --data-dir tmp/smoke_merge` -> exit 0; targeted
  tests `108 passed in 0.70s`; docs tests `63 passed in 2.74s`; docs/log tests plus append-only
  guard PASS. No gate called or moved; gate freeze stays `421070b`.
- **Owner next:** restart Once, open **My automations**, delete both old `Recorded task draft`
  rows (11 and 10 steps; first step is the old `FOCUS_WINDOW` `Rechercher`), then re-record using
  `docs/recording-walkthrough.md`. Real-desktop replay of the fix is not verified yet.

## 2026-12-23 (later) — Second recording bug fixed; easy launcher and shortcut

- **Owner reports:** after one recording, **Start recording** only animates and does
  nothing until Once is restarted; also asks for an easier way to launch Once.
- **Cause (code inspection):** `RecordingService.stop()` set `_stopping = True` and
  cleared it only on failure (`if not completed`). After a normal stop the next
  `start()` raised `RuntimeError("A recording is already active.")`; `MainWindow._start_recording`
  caught it and only showed a banner. Fix: clear `_stopping` in `finally`
  (`controller/recording.py`).
- **Regression tests:** `tests/test_recording_service.py::test_recording_service_starts_a_second_session_after_stopping`;
  `tests/test_shell.py::test_record_button_starts_a_second_recording_without_restart`.
- **Launcher:** new `Once.cmd` (double-click; starts `.venv\Scripts\pythonw.exe app.py %*`,
  no terminal stays open; message and pause when `.venv` is missing); `run-shell.bat`
  delegates to it; `.gitattributes` adds `*.cmd text eol=crlf`. Desktop shortcut `Once.lnk`
  created on the owner PC, pointing to the repo `.venv\Scripts\pythonw.exe` with argument
  `app.py`. Test: `tests/test_launcher.py`. Docs: `README.md`, `docs/first_run.md`,
  `docs/recording-walkthrough.md`.
- **Checks:** targeted tests `42 passed in 30.03s`; docs tests `63 passed in 4.29s`;
  `ruff format --check .` -> `447 files already formatted`; `ruff check .` -> `All checks passed!`;
  `pythonw app.py --smoke-test --data-dir tmp/launcher_smoke` -> exit 0;
  `cmd /c Once.cmd --smoke-test --data-dir tmp/launcher_cmd_smoke` -> log line
  `Once started (smoke_test=True, shell=False)`; a copy without `.venv` printed the
  missing-environment message and exited 1. No real-desktop run; no gate called or moved;
  freeze remains `421070b`. Branch `fix/recording-restart-launcher-2026-12-23`;
  brief `tasks/TASK-033.md`.

## 2026-12-23 (later 2) — Notepad opened but typing failed; wait + typing-chunk merge

- **Owner run (real desktop, not gate evidence):** runs
  `8b770aae-cd34-44f1-85bb-e2735fb0528d` and
  `35414570-6b62-4865-8d99-5c2d4037fc37` on workflow
  `recording-recording-1798025025157686500.json` launched Notepad and failed at
  the first type step: `Nothing was clicked: "Type in Éditeur de texte" could not
  be found in the current view. Nothing was clicked. after 1 attempt(s).`
  Notepad stayed open. Read-only inspection: `smart-replay.json` has
  `{"enabled": true}`; `launch_application` returns right after `Popen`; the
  type step looked for the window immediately and found no candidates (with the
  window open later, the step resolves `RESOLVED`, score 60). The recording
  split `hello im alive` into four `TEXT_INPUT` chunks (`he`, `llo`, ` `,
  `im alive`) with changing titles (`Sans titre – Bloc-notes` → `*he – Bloc-notes`
  → `*hello – Bloc-notes`); each `TYPE_TEXT` replay clears the field.
- **Fix (branch `fix/notepad-typing-2026-12-23`, brief `tasks/TASK-034.md`):**
  `controller/service.py::desktop_smart_replay_step` gives a desktop
  smart-replay descriptor step with no wait budget a bounded `ELEMENT_PRESENT`
  wait (5 s, poll 0.2 s); `ai/provider.py` merges adjacent `TEXT_INPUT` chunks
  on the same control/application into one step with the first chunk's window
  title and the joined text. Tests:
  `tests/test_desktop_controller.py::test_desktop_smart_replay_step_waits_for_launched_window_when_no_wait_set`
  and `tests/test_recording_provider.py::test_slow_typing_chunks_merge_into_one_type_step_with_first_title`.
- **Checks:** targeted tests `49 passed in 3.88s`; docs tests pending in the PR;
  `ruff format --check .` -> `447 files already formatted`; `ruff check .` ->
  `All checks passed!`; the saved recording now maps to 3 steps (`Open Notepad`,
  one `Type in Éditeur de texte` with text `hello im alive` and window
  `Sans titre – Bloc-notes`, `Close Notepad`); resolver on the open blank
  Notepad window `RESOLVED`. The leftover blank Notepad from the failed run was
  closed. No real-desktop run; no gate called or moved; freeze remains
  `421070b`. Old saved `Recorded task draft` still has four split type steps:
  delete and re-record.

## 2026-12-23 (later 3) — Close Notepad failed after typing; confirmation, pacing, failure step name

- **Owner run (real desktop, not gate evidence):** workflow
  `recording-recording-1798027338651260100.json` (Open Notepad, Type `hello`,
  Press CTRL+N, Close Notepad). Runs `ec5b328b-4cfb-4965-9ae4-ac32a12c6cbb` and
  `af8a2a2c-7e5d-4b25-a751-752311f69cbf`: steps 0–2 SUCCEEDED; step 3
  `observation-20` (`Close Notepad`, `CLOSE_APPLICATION`, `descriptor: null`)
  FAILED with the destructive refusal (`This step can delete or change data, so
  Once stopped before performing it. Nothing was changed. Confirm the step
  separately or remove it, then run the workflow again. after 1 attempt(s).`).
  `CLOSE_APPLICATION` is `DESTRUCTIVE`; the runner had no per-run confirmation
  path, and the editor banner only said `Automation could not finish.`
- **Fix (branch `fix/confirm-destructive-step-2026-12-23`, brief `tasks/TASK-035.md`):**
  `engine/desktop.py` stores explicit confirmed destructive step ids on the
  `DesktopApproval` only; `engine/workflow.py`/`engine/replay.py` accept them
  and pace successful visible mutating steps; `controller/service.py` passes
  them with `DESKTOP_STEP_PACING_SECONDS = 0.6`; checkboxes gate approval/retry
  in the editor, My automations and repair panels; editor approval details use
  plain words; the failure banner names the failed step and cleaned reason and
  My automations includes the failure reason. Unconfirmed destructive steps
  still refuse; smart replay destructive handling is unchanged; old workflows
  are not rewritten.
- **Checks:** final full suite `1674 passed, 6 skipped in 195.89s` (exit 0);
  targeted UI tests `49 passed in 6.46s` after the plain-word test update; `ruff format --check .`
  -> `449 files already formatted`; `ruff check .` -> `All checks passed!`;
  docs tests `63 passed`. Captures from the real window path at 960×600,
  1280×800, 1600×1000 and 150% viewed for editor approval, editor failure
  banner, My automations approval and repair. The 960×600 capture caught the
  editor overlapping/clipping; `ui/pages/editor.py` now wraps the body in
  `ScrollPage` and splits its actions into two rows, and the editor layout tests
  `88 passed` after that change. Checkboxes and disabled Approve render, no
  overlap or horizontal clipping, no enum names. Tests only; the real Notepad
  re-run is the owner's next check. No gate called or moved; freeze remains
  `421070b`.

## 2026-12-24 — Replay fix prepared for PR; stale docs fixed; 12 task issues closed

- Merged `origin/pilot/integration` `6ba87f4` into `fix/confirm-destructive-step-2026-12-23` as `5859e5c`; only the append-only engineering log conflicted and the base stays a byte prefix.
- Updated stale `docs/gaps-and-risks.md` and `docs/known_limits.md`; closed issues #15–#19 and #20–#26 with evidence comments; left #33, #34, #41, #96 and #143 open.
- Checks: targeted suite `284 passed, 1 skipped in 20.57s`; full suite `1674 passed, 6 skipped in 282.75s`; Ruff `451 files already formatted` / `All checks passed!`; docs tests `63 passed in 6.62s`; both append-only checks PASS. Viewed 960×600 and 150% captures for the four affected UI surfaces. Real desktop not re-run; no gate called or moved; freeze remains `421070b`.

## 2026-12-24 — CI append-only gate fix

- PR #152 CI run `51564409503` failed only on the engineering-log gate because `scripts/verify.ps1` compared against `origin/main`, which is no longer a prefix after the main-only README log entry (PR #151).
- `scripts/verify.ps1` now uses the PR base merge base, the prior push head, or locally the newest merge base with `origin/main` / `origin/pilot/integration`; prefix mode stays strict. New test in `tests/test_ci.py`; brief `tasks/TASK-036.md`.
- Verification: `pytest -q tests/test_ci.py` -> `9 passed`; `ruff` clean; full local `scripts/verify.ps1` -> `pytest -q` `1675 passed, 6 skipped in 273.28s`, all required checks PASS including append-only against `6ba87f4`. No gate called or moved.

## 2026-12-24 — PR #152 merged to pilot/integration

- PR #152 merged as `2978378` at 2026-12-24T16:44:30Z after CI `51566957515` (13m9s), SonarCloud and pr-guards passed. First CI run `51564409503` failed only on the engineering-log base; fixed by `e82d986` (`TASK-036`).
- State/handoff docs now name `2978378`; open issues are #33, #34, #41, #96, #143; PR #112 stays open and DIRTY (release DEFER). Real desktop re-run of the saved Notepad task remains not verified; no gate called or moved.

## 2026-12-24 — Remaining modal QMessageBox sites migrated (TASK-037)

- Replaced the non-startup `QMessageBox` calls in `ui/main_window.py`, `ui/review_view.py`, and `ui/verifier_dialog.py` with the tokenised `ConfirmDialog` or inline text; startup-failure `QMessageBox.critical` in `app.py` stays as the gap row allowed.
- Tests updated to assert the dialog text, action label, Cancel default and inline messages. Focused suite `19 passed in 19.40s`; Ruff clean. Viewed classic 100%/150% app captures and four dialog captures; real desktop not re-run; no gate called or moved.

## 2026-12-24 — PR #153 merged to pilot/integration

- PR #153 merged as `943812a` after CI run `51631498811` (11m56s), SonarCloud and pr-guards passed. `docs/gaps-and-risks.md` now names `943812a` and keeps the note that only startup-failure `QMessageBox.critical` in `app.py` remains.
- Tests only plus viewed captures; real desktop not re-run; no gate called or moved; freeze remains `421070b`.

## 2026-12-25 — G2 head question: two plans named a superseded head (TASK-039)

- **User 2 asked which revision to use for G2.** The freeze, the G2 sheet and TASK-025 named `421070b`; `NEXT_WINDOW_PLAN.md` rule 2 and its D1 row, and `ACCELERATION_PLAN_2026-12-21.md` lanes A/B/E and one checkpoint, still told a runner to check out the superseded `6585635`. User 2 had a prepared worktree there. The question was right and the plans were wrong.
- **Answer: `421070b`.** The `6585635` worktree is discarded and a run there is void; that head predates PR #139 and PR #140, and `app.py`, `ui/shell.py` and `ui/main_window.py` are identical between the heads, so issue #143 is not a reason to use the older one.
- **Docs corrected:** both plans now instruct `421070b` and keep `6585635` only as superseded history; `docs_recovery/GATE_FREEZE.md` records the answer, the reason and the code that landed after the freeze (`86c5399`, `ce86190`, `dc29469`); `docs/RUN_SHEET_G2.md` states the answer and drops the false "every commit after `421070b` is docs-only" claim.
- **Guard extended:** `tests/test_gate_freeze_docs.py` now fails if a plan tells a runner to check out another head, and if the post-freeze code commits are missing from the G2 sheet. Negative check: the rule reports `6585635` on the `51a0371` text and nothing on the corrected text.
- No product code changed; no gate called or moved; freeze remains `421070b`; PR #112 not touched.

## 2026-12-26 — G2 re-frozen at `ad54891`; status enums; scan triage; decisions written (TASK-040)

- **Decisions (owner asked for the calls to be made on reasoning):** (1) re-freeze G2 at `ad54891` (`ad548918de213dd283a82813158cd58f937bcb20`, last code commit `c87bdf4`) because `421070b` cannot finish the G2 sheet: `CLOSE_APPLICATION` is always refused there (no per-run confirmation before `ce86190`), a second recording is refused until restart (`e85e5da`), and the launched-window wait/typing merge (`86c5399`) and noise filter (`dc29469`) are missing; `6585635` and `421070b` worktrees are void. G3 stays **Passed 2026-12-22** on `421070b` only; a release with newer code needs an owner decision on a G3 re-run. (2) Fix the 7 `status-string-compare` scan hits by reading `WorkflowStatus`/`StepStatus` values in `ui/pages/activity.py`, `home.py`, `my_automations.py` and `ui/shell.py`; accept the 2 `bare-except-pass` hits with reasons (display-only title fallback; intentional value-pattern fallback to keyboard typing). (3) Defer mypy and mutmut: no gate blocked, a type-check baseline is a separate task, `mutmut` needs `fork()` (CI only), a new dependency needs owner review. (4) PR #112 stays open and DEFER: no G2 record, 0 G5 participants, release conditions unmet.
- **Docs:** `GATE_FREEZE.md` re-freeze section; G2/G3/G4 sheets, TASK-025/026, both plans, USER2/USER3 tasks, HANDOFF, RESUME, EVIDENCE, D4 decision, `docs/defect-analysis.md` (case, triage, tool decisions), `docs/STATE.md`, `docs/PLAN.md`, `tasks/TASK-040.md`; `tests/test_gate_freeze_docs.py` accepts an explicit "None" code-after-freeze paragraph.
- **Checks on `ad54891`:** full suite `1686 passed, 6 skipped in 358.69s` (exit 0); four `accept_*.py --fake` `PASS` `acceptance_claim: false`; `probe_policy_bypass.py` `REFUSED`; `probe_consent.py` `0 network calls / 1 network call`; `g1_review.py` exit 0; targeted UI/docs tests `108 passed` then docs set `73 passed`; `ruff check .` clean; `ruff format --check .` 459 files; scan `hits: 2` (accepted); `docs/STATE.md` 80 lines, `docs/PLAN.md` 118. No real-desktop run; no gate row moved; freeze announcement posted on PR #112.

## 2026-12-26 — Balanced remaining lanes; G3 re-run on `ad54891` required before release (TASK-041)

- **Issue:** the remaining plan was even in count (one lane and two G5 sessions each) but not in difficulty: User 2 had the only open gate (G2) and the only open blocker (#143 on User 2's PC), while G3 was passed on `421070b` and User 3's lane had PR #154 and an undecided G3 re-run. A count-only split put the critical path on one person.
- **Decision and plan (`docs_recovery/BALANCE_PLAN_2026-12-26.md`, `tasks/TASK-041.md`):** (1) G3 re-run on `ad54891` is required before a release from this head and belongs to User 3; the repair approval path changed after the 2026-12-22 pass (`ce86190`/`61ad55f`, `9c62d49`, `c87bdf4`), all owner-authored, so the 2026-12-22 independence basis holds; G3 stays Passed 2026-12-22 on `421070b` only until the owner reads the new record. (2) User 3 does the #143 start-path check on a clean Windows PC from `ad54891` (`--smoke-test` + `app.py`, exit code and log tail; not gate evidence). (3) Peer reviews both ways: User 2 reviews PR #154 (history grouping; `tasks/TASK-039.md` collision), User 3 reviews `c87bdf4` (status enums in the UI). (4) G2 stays with User 2 (only eligible runner); G4 stays withdrawn; G5 stays two participants each, sessions after the G2 record is read; PR #112 stays open (release DEFER).
- **Lanes:** User 2 = G2 on `ad54891`, #143 data from own PC, peer review of PR #154, G5 P1–P2. User 3 = G3 re-run on `ad54891`, #143 clean-PC check, PR #154 rebase, peer review of `c87bdf4`, G5 P3–P4. Each lane has one real-desktop gate run, one #143 item, one peer review and two G5 rows.
- **Docs:** new `docs_recovery/BALANCE_PLAN_2026-12-26.md` and `tasks/TASK-041.md`; updated `USER2_TASKS.md`, `USER3_TASKS.md`, `NEXT_WINDOW_PLAN.md`, `ACCELERATION_PLAN_2026-12-21.md`, `GATE_FREEZE.md`, `RUN_SHEET_G3.md`, `TASK-025.md`, `TASK-026.md`, `HANDOFF.md`, `RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`, `docs/defect-analysis.md`; announced on PR #112.
- **Checks:** `pytest tests/test_gate_freeze_docs.py tests/test_docs_index.py tests/test_team_plan_docs.py -q` -> `26 passed in 0.12s`; `ruff check .` -> `All checks passed!`; `ruff format --check .` -> `461 files already formatted`; `wc -l docs/STATE.md docs/PLAN.md` -> 80 and 118; both append-only checks PASS. No product code changed; no gate row moved; no freeze moved; no real-desktop run.

## 2026-12-26 — Human review of the owner's recent work assigned to User 2 and User 3 (TASK-042)

- **Gap:** the owner wrote every change from 2026-12-18 to 2026-12-26 (TASK-030 to TASK-041) and every `- Human review:` line in `docs/ai_engineering_log.md` since 2026-12-17 was blank. No page named who should review that work. The log is append-only (prefix mode), so the blank lines cannot be filled later.
- **Assignment (`docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `tasks/TASK-042.md`):** User 2 (`@AzerNaouai`) = 8 items: R1 TASK-030 editor safety class (`e6879b3`), R2 TASK-034 controller smart-replay wait (`86c5399`), R3 **safety** TASK-035 approval gate and pacing (`ce86190`/`61ad55f`), R4 TASK-036 CI log base (`e82d986`), R5 TASK-038 defect scan (`51a0371`), R6 TASK-039 G2 head docs (`d54c2f7`), R7 TASK-040 re-freeze and triage (`273bc16`), R8 QA-stack owner fixes (`c8678fc`/`2ba6108`). User 3 (`@Hedi-Choukeni`) = 7 items: R1 TASK-032 noise filter (`dc29469`), R2 TASK-033 recording service and launcher (`e85e5da`), R3 TASK-034 typing-chunk merge (`86c5399`), R4 **safety** TASK-035 UI confirmation checkboxes (`ce86190`), R5 TASK-037 modal cleanup (`9c62d49`), R6 TASK-040 status enums (`c87bdf4`, same as the TASK-041 peer review), R7 TASK-041 balance-plan docs (`afce981`).
- **Record:** each item takes one verdict comment on PR #112 (APPROVE / REQUEST CHANGES / ESCALATE) per `docs/REVIEW_PROMPT.md`; the owner fills the record table in the queue. A verdict is not a gate record and moves no gate row.
- **GitHub:** review requested from User 2 on PR #154 and PR #112; queue posted on PR #112. No product code changed; no freeze moved; no real-desktop run.

## 2026-12-28 — Standing cross-review and increased daily load for User 2 and User 3 (TASK-043)

- **Owner decision (2026-12-28):** the peer-review rule from 2026-12-26 covered only two named items (User 2 -> PR #154, User 3 -> `c87bdf4`). The owner made cross-review a standing policy for **everything** User 2 (`@AzerNaouai`) and User 3 (`@Hedi-Choukeni`) do, until the owner says stop. Every PR, commit, brief, doc change, gate record and verdict by one user gets one verdict from the other (`docs/REVIEW_PROMPT.md`: APPROVE / REQUEST CHANGES / ESCALATE), posted within one working day on the PR or on PR #112. The author never reviews their own work. A cross-review verdict is not a gate record.
- **Increased daily load:** until the owner says otherwise, each collaborator's daily minimum is: two owner-queue verdicts per working day (safety item first) until the queue is done; one cross-review verdict on the other user's new work; one step on the lane gate/blocker (User 2: G2 and #143 own PC; User 3: G3 re-run and #143 clean PC); and the daily line on PR #112 by 18:00. A missed daily minimum is a blocker.
- **Coding agents:** read-first notice added at the top of `docs_recovery/USER2_TASKS.md`, `USER3_TASKS.md` and `RESUME.md`; both users tagged in the notice comment on PR #112.
- **Docs:** new `tasks/TASK-043.md`; `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (standing policy, current cross-review items, daily load table, coding-agent notice, two standing rows in the record table); `docs_recovery/BALANCE_PLAN_2026-12-26.md` (decision 9, lane-table rows); `docs_recovery/HANDOFF.md`, `RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`.
- **Checks:** `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest tests/test_docs_index.py tests/test_governance_docs.py tests/test_team_plan_docs.py tests/test_gate_freeze_docs.py -q` -> `30 passed in 0.24s`; `wc -l docs/STATE.md docs/PLAN.md` -> 80 and 118; `.venv/Scripts/ruff.exe check .` -> `All checks passed!`; `.venv/Scripts/ruff.exe format --check .` -> `464 files already formatted`; both append-only checks run after this append (results in the final report). No product code changed; no gate row moved; no freeze moved; no real-desktop run.

## 2026-12-28 — Delegation and fixed owner window (TASK-044)

- **Owner decision (2026-12-28):** the owner wrote more than 92% of the project so far and participation is graded. The owner stops writing product code and normal docs and keeps the gate role. User 2 (`@AzerNaouai`) and User 3 (`@Hedi-Choukeni`) get more freedom: they decide alone the order of their lane work, branches, their own task briefs, gate runs (G2 for User 2, G3 re-run for User 3) and gate records, cross-review and owner-queue verdicts, one fix round if the fix is in their lane, and docs in their own lane.
- **Stays with the owner:** gate rows; `docs/STATE.md`, `docs_recovery/EVIDENCE.md`, `docs_recovery/GATE_FREEZE.md`, the gate table in `HANDOFF.md`; merging into `pilot/integration` (CODEOWNERS) and `main`; the release decision; the frozen head and `AGENTS.md`; the deadline, this policy and the daily minimum. These wait for one fixed 60-minute owner window each working day at 17:00 (same clock as the 18:00 daily line).
- **Guardrails:** gates first (no new code push to `pilot/integration` while a gate run is in flight; finish the G2 and G3 re-run records on `ad54891` first); the fix author never runs or reviews that gate; a fix in the other lane goes to the other user, else it waits for the owner window; one fix round per gate, a second failure waits for the owner window; cross-review does not give write access to owner-only paths (`pr-guards` still blocks them until the owner approves at the window).
- **Docs:** new `tasks/TASK-044.md`; `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (delegation section, owner-only list, fixed window, guardrails, coding-agent notice); `docs_recovery/USER2_TASKS.md` and `USER3_TASKS.md` (top notice, item 8); `docs_recovery/BALANCE_PLAN_2026-12-26.md` (decision 10, failure paths, doable note); `docs_recovery/HANDOFF.md`, `RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`.
- **Checks:** guard tests, both append-only checks, Ruff check/format and `wc -l` run after this append (results in the final report). No product code changed; no gate row moved; no freeze moved.

## 2026-12-29 — Major vs routine: only major items come to the owner (TASK-045)

- **Owner decision (2026-12-29):** "I'm not giving my ownership, but unless it's pretty major I don't want to bother with it." Ownership is unchanged: `.github/CODEOWNERS`, the `main` protection (code-owner review and the `CI` check), the gate rows, the release decision and the rules in `AGENTS.md` stay with the owner.
- **Major (waits for the owner window at 17:00):** any PR with base `main`; product code (`engine/`, `integrations/`, `recorder/`, `storage/`, `controller/`, `ui/`, `ai/`, `app.py`); guards, CI and dependencies (`.github/`, `scripts/verify.ps1`, `scripts/check_pr_guards.py`, `scripts/check_log_append_only.py`, dependency files); rules and gate state (`AGENTS.md`, run sheets, `EVIDENCE.md`, `GATE_FREEZE.md`, the gate table, gate rows); the deadline, daily minimum, owner window and this rule. The other user posts the cross-review verdict first; the owner reads only the major files.
- **Routine (no owner step):** new task briefs under `tasks/`; `qa/` and `tests/`; routine docs in `docs_recovery/`; sync lines in `docs/STATE.md` and `docs/PLAN.md`; an append to `docs/ai_engineering_log.md`; `.gitignore`. Closed by one cross-review `APPROVE` verdict plus green `CI` and `pr-guards`, merged into `pilot/integration` by the author or the reviewer with a normal merge (never `main`); the merge hash goes in the daily line.
- **Guard change:** `scripts/check_pr_guards.py` no longer lists `docs/ai_engineering_log.md` as owner-only, with two new tests; the append-only check in `scripts/verify.ps1` still refuses any edit to an old entry. `.github/CODEOWNERS` is unchanged.
- **PR #156 ruling:** `feat(qa): publish evidence-based QA framework to main` is major as it stands (base `main`, `.github/workflows/tests.yml`). Move the routine part (`qa/`, `tests/`, `docs_recovery/`, `docs/STATE.md`, `docs/PLAN.md`, `.gitignore`, `tasks/TASK-028.md`, the log append) to a PR against `pilot/integration` from a branch based on `pilot/integration`; User 3 cross-reviews; closed under the routine rule. The 22-line CI change stays a small major PR for the owner window. The release to `main` stays with the owner and comes from `pilot/integration`.
- **Docs:** new `tasks/TASK-045.md`; `docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `USER2_TASKS.md`, `USER3_TASKS.md`, `HANDOFF.md`, `RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`, `docs/COLLABORATOR.md`, `docs/WORKING_AGREEMENT.md`.
- **Checks:** guard tests, both append-only checks, Ruff check/format and `wc -l` run after this append (results in the final report). No product code changed; no gate row moved; no freeze moved; no real-desktop run.

## 2026-12-29 — PR #156 resolved: closed without a merge (TASK-045 follow-up)

- **What happened:** User 2 asked the owner to review and authorize PR #156 (`feat(qa): publish evidence-based QA framework to main`, 28 files, 7,550 additions). After the major vs routine rule (`4d0b754`), the PR was compared file by file with `pilot/integration` (`4d0b754`) instead of read line by line.
- **Finding:** 19 of the 21 QA and test files on the PR head `a03373e` are byte-identical to `pilot/integration`; `qa/evidence.py` already has the credential redaction from `ac872a1`; `qa/profiles.py` differs only by the pilot-only `tests/test_repair.py`; `qa/quality_gates.py` differs only by the floors lowered to `main`'s baseline; `.github/workflows/tests.yml` on `pilot/integration` already runs the QA profiles and uploads the evidence. The branch re-adds the QA framework that PR #139 merged into `pilot/integration`, plus two `main`-only adjustments.
- **Action:** posted the comparison and closed PR #156 without a merge (`gh pr close 156`, state CLOSED). No split is needed; no file is lost. The release to `main` comes from `pilot/integration` and stays with the owner. User 2 was told to say which file if a fix is missing from `pilot/integration`, and to put the next step on G2 or issue #143.
- **Docs:** outcome added to `docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `docs_recovery/HANDOFF.md`, `tasks/TASK-045.md`, `docs/STATE.md`, `docs/PLAN.md`.
- **Checks:** `gh pr comment 156` -> https://github.com/medamineessid/once/pull/156#issuecomment-8193895894; `gh pr view 156` -> `state=CLOSED`; guard tests, both append-only checks, Ruff and `wc -l` rerun after this append (results in the final report). No product code changed; no gate row moved; no freeze moved.

## 2026-12-29 — Owner check: PR #154 review posted; G3 record read; PR #112 conflict found (TASK-045 follow-up)

- **PR #154 (`ui/`, head `18a50ee`, base `5fd0dbe`):** owner code-owner review posted, `APPROVE`, https://github.com/medamineessid/once/pull/154#pullrequestreview-6548951189. Read per `docs/REVIEW_PROMPT.md`: scope OK (`ui/pages/activity.py`, `ui/components/formatting.py`, `tests/test_activity_page.py`, `tasks/TASK-046.md`, six captures under `shots/u3-history/`); seven tests added, none deleted, skipped or weakened; six captures viewed (960/1600, 100%/150%, story and expanded Details); focused test on a tree with the three PR files: `17 passed in 8.16s`; Ruff clean; checks on the exact head: `CI` pass, `pr-guards` pass, SonarCloud pass. Not merged: User 2's peer review is missing (0 peer reviews) and the gates-first rule holds new code merges until the G2 record on `ad54891` exists.
- **G3 re-run record on `ad54891`** (User 3, 2026-12-26, https://github.com/medamineessid/once/pull/112#issuecomment-8094645958): read against `docs/RUN_SHEET_G3.md`. Head `ad54891`, all template fields filled (baseline, failed run and message, picked target line, own-window and password refusals, retry `SUCCEEDED`, step 1 `SKIPPED` with the not-repeated message, `override_applied`, history line, restart persistence, stale target refusal). User 3 did not author the repair panel or the retry backend. Ready for the owner gate decision; no gate row moved here.
- **PR #112 (`pilot/integration -> main`):** `DIRTY`. `git merge-tree` shows conflicts in `README.md`, `docs/README.md`, `docs/ai_engineering_log.md` against `main` `b1bc1a0` (README refresh). Release stays `DEFER`.
- **G5 observer question** (User 3, 2026-12-25, `8068234493`): still open; needs the owner answer (another eligible observer, or a flow outside User 3's authorship).
- **Review-queue record table** filled in `docs_recovery/REVIEW_QUEUE_2026-12-26.md`: User 3 R1–R7 recorded (7 `APPROVE` comments, 2026-12-26), User 3 R6 is also the `c87bdf4` peer review, User 3 cross-reviewed PR #156 on 2026-12-29 (`8193993316`); User 2 R1–R8, PR #154 peer review and PR #155 cross-review are still not posted.
- **Docs:** `docs/STATE.md`, `docs/PLAN.md`, `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, `docs_recovery/REVIEW_QUEUE_2026-12-26.md`. No product code changed; no gate row moved; no merge.
- **Checks:** guard tests, both append-only checks, Ruff and `wc -l` rerun after this append (results in the final report).

## 2026-12-29 — Owner call: G3 Passed on `ad54891`; G5 observer answer

- **G3:** owner read User 3's re-run record on frozen `ad54891` (posted 2026-12-26, comment `8094645958`) against `docs/RUN_SHEET_G3.md`. All template fields complete: baseline `1da59fec` SUCCEEDED; renamed-target run `544289b1` FAILED with the exact "control not found" message; retry `94387490` SUCCEEDED; step 1 `SKIPPED` / `Not repeated: completed in an earlier run.`; `override_applied=step-2`; own-window and password refusals quoted; restart restore and stale-target refusal verified. User 3 did not author the repair panel or retry backend. **Owner decision: G3 Passed 2026-12-29 on `ad54891`.** Row moved in `docs_recovery/HANDOFF.md`, `EVIDENCE.md`, `GATE_FREEZE.md`, `docs/RUN_SHEET_G3.md`, `D4_RELEASE_DECISION.md`; the 2026-12-22 pass on `421070b` stays history; no other gate row moved.
- **G5:** owner answer to User 3's 2026-12-25 question (`8068234493`): User 3 authored the recorder/recording flow a session uses, the owner authored review/approval/run, User 2 authored engine/approval files; no team member is an eligible independent observer and the owner cannot self-clear. **User 3 cannot observe P3–P4 sessions; G5 stays Not called — DEFER (0 participants); no sessions scheduled.** Recorded in `G5_DECISION_PACK.md`; posted on PR #112 (https://github.com/medamineessid/once/pull/112#issuecomment-8194756342) and issue #41 (https://github.com/medamineessid/once/issues/41#issuecomment-8194756928).
- **Still open:** G2 not called (no record; issue #143 open); PR #154 approved by the owner but not merged (User 2 peer review missing; gates-first rule); PR #112 open and DIRTY (conflicts with `main` `b1bc1a0` in `README.md`, `docs/README.md`, `docs/ai_engineering_log.md`); release DEFER.
- **Checks:** guard and doc tests, both append-only checks, Ruff and `wc -l` rerun after this append (results in the final report).

## 2026-12-29 — Document-every-step rule; PR #112 conflicts resolved (TASK-047)

- **Owner rule:** "make it a rule for everyone every single step should be well documented even the issues". Every step by the owner, User 2, User 3 and every coding agent is written down in the same session: what was done, why, the exact command or action, the real result and the next step. GitHub issues count: every issue opened, commented on, labeled or closed states the reason, the evidence and the next step in the issue and in the repo record. An undocumented step is not finished. Written in `AGENTS.md`, `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (rule section and coding-agent notice), `docs_recovery/USER2_TASKS.md`, `USER3_TASKS.md`, `RESUME.md` and `docs/WORKING_AGREEMENT.md`; brief `tasks/TASK-047.md`.
- **PR #112 cause:** the release PR was `DIRTY` because `main` `b1bc1a0` (PR #151 README refresh) changed `README.md`, `docs/README.md` and `docs/ai_engineering_log.md` after the branch point. Three conflicts.
- **Fix (`0b4fc57`):** merged `origin/main` into `pilot/integration`. Kept `main`'s refreshed `README.md`; kept the pilot `docs/README.md` line and added `CONTRIBUTING.md`; put `main`'s 2026-12-23 log entry first and appended the pilot entries after it. Docs only; no product code; frozen code head stays `ad54891`.
- **Release:** stays **DEFER** (G2 has no record; no owner approval review on #112). The owner said he bypasses peer review for #112; recorded on the PR comment. No merge to `main`.
- **Checks:** doc and guard tests `49 passed in 0.47s`; `docs/STATE.md` 80 lines; `docs/PLAN.md` 118 lines; Ruff check clean; Ruff format check `467 files already formatted`; append-only checks and PR state verified after the push (results in the final report).

## 2026-12-29 — PR #156 state correction (User 2 message)

- **What happened:** User 2 reported that PR #156 is still open and that the QA framework is not on `main`.
- **Checked:** `gh pr view 156` -> `state=CLOSED`, `closedAt=2026-12-29T17:25:57Z`, head `a03373e`; GitHub contents API for `qa/` on `main` -> 404; `tests/` on `main` has no `test_qa_*.py` files; `pilot/integration` has 10 `qa/` files, 11 `tests/test_qa_*.py` files and `tests/qa_helpers.py`; PR #112 is `MERGEABLE`, `mergeStateStatus=BLOCKED` (review required), `CI` in progress.
- **Action:** posted a state check on PR #156 (https://github.com/medamineessid/once/pull/156#issuecomment-8195820290): the PR is closed, not open; reopening it is not the release path; the QA framework reaches `main` only through release PR #112. No owner approval review posted; no merge to `main`; release stays **DEFER** (G2 has no record).
- **Docs:** bullet in `docs_recovery/HANDOFF.md`; this entry and the log entry. No product code changed; no gate row moved; frozen code head stays `ad54891`.

## 2026-12-29 — Release decision on PR #112 after owner delegation

- **Instruction:** the owner said "do what u see" after the question whether to post the owner approval on PR #112 and merge it.
- **Decision:** do **not** merge PR #112 to `main`. Release stays **DEFER** per `docs_recovery/D4_RELEASE_DECISION.md`: condition 2 is open because G2 has no record on `ad54891`; no gate is skipped. The owner bypass of peer review for #112 does not clear condition 2. No owner approval review was posted; no gate row moved; frozen code head stays `ad54891`.
- **Checked:** PR #112 `MERGEABLE`, `mergeStateStatus=BLOCKED`, `reviewDecision=REVIEW_REQUIRED`, head `810ba73`; `pr-guards` pass/skip; SonarCloud pass; CI running. PR #156 `CLOSED`. Issue #143 `OPEN`. PR #154 waits on User 2 peer review; PR #155 waits on User 2 cross-review.
- **Action:** posted a status comment on PR #112 (https://github.com/medamineessid/once/pull/112#issuecomment-8195930678) and a reminder on issue #143 (https://github.com/medamineessid/once/issues/143#issuecomment-8195931250): User 2 posts the G2 record on `ad54891`, the #143 launch data, and the PR #154 peer review; User 3 waits on User 2's PR #155 cross-review.
- **Docs:** bullet in `docs_recovery/HANDOFF.md`; this entry and the log entry. No product code changed.

## 2027-01-01 — Owner agent: sync and record the 2026-12-30 owner steps

- **What happened:** the owner said "do what u can and document every step" on 2027-01-01.
- **Sync:** `git pull --ff-only` moved `pilot/integration` from `9db2ccd` to `bbec926` (14 commits behind; PR #154 `9aec6d7` and PR #155 `bbec926` merged by User 2 on 2026-12-30, plus the PR #157 branch commits).
- **Missing record:** the 2026-12-30 owner steps were on GitHub but not in the repo docs: temporary merge rights on `main` (PR #112 comment `8236374581`, 22:17Z; `required_approving_review_count: 0`, `require_code_owner_reviews: false`, end 2027-01-03), owner code-owner review `REQUEST CHANGES` on PR #157 (review `6567066524`, 22:09Z; process only), and the PR #112 status decision. `docs/STATE.md`, `docs/PLAN.md` and `docs_recovery/RESUME.md` still said PR #154/#155 waited for review.
- **Action:** recorded the 2026-12-30 steps and the 2027-01-01 state check in `docs/STATE.md`, `docs/PLAN.md`, `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, this log and `docs/ai_engineering_log.md`. Added the 2027-01-03 restore reminder for `main` protection (`tmp/restore-main-review.sh`).
- **State check (2027-01-01):** PR #112 `OPEN`, `MERGEABLE`, `mergeStateStatus=CLEAN`, no reviews, release DEFER (G2 no record on `ad54891`); PR #157 `OPEN`, `CHANGES_REQUESTED`, `MERGEABLE`; issue #143 `OPEN`; no new comments since 2026-12-30T22:17Z; `main` protection still at the temporary values (restore due 2027-01-03). No product code changed; no gate row moved; no merge; no new GitHub comment.
- **Checks:** doc tests `49 passed in 0.37s` after fixing one failure (`docs/STATE.md` was 81 lines, limit 80; joined two header continuation lines, now 80 lines); `check_log_append_only.py origin/main docs/ai_engineering_log.md --mode prefix` PASS; `ruff check .` `All checks passed!`; `ruff format --check .` `468 files already formatted`; `wc -l` `docs/STATE.md` 80, `docs/PLAN.md` 118. Push to `pilot/integration` (docs only) after this record.

## 2027-01-01 — User 3: PR #157 cross-review and daily line (TASK-043 / TASK-047)

- **What / Why:** standing cross-review (TASK-043) owed by User 3 on PR #157 (`feat(browser): add Chrome tab-aware smart replay`, User 2, head `12dd136`); owner's 2026-12-30 review (`6567066524`) named the missing User 3 verdict as a process blocker. Document-every-step rule (TASK-047): record exact actions and results.
- **Action (GitHub):** posted the six-section verdict per `docs/REVIEW_PROMPT.md` on PR #157 (`8283075601`, https://github.com/medamineessid/once/pull/157#issuecomment-8283075601) — **REQUEST CHANGES** for process/scope only, matching the owner: no A5 brief or `Task:` line, 4 owner-only paths, `pr-guards` 5 failures. Posted the User 3 daily line on PR #112 (`8283087843`, https://github.com/medamineessid/once/pull/112#issuecomment-8283087843).
- **Checks (real output this session, detached worktrees of `12dd136` and base `9db2ccd`):** `python3 -m pytest -q tests/test_a5_chrome_tabs.py` -> `19 passed in 0.91s`; `ruff check .` -> `All checks passed!`; `ruff format --check .` -> `469 files already formatted`; docs-contract set (`test_governance_docs.py`, `test_docs_index.py`, `test_team_plan_docs.py`, `test_gate_freeze_docs.py`) -> `30 passed in 0.16s`; `python3 scripts/check_pr_guards.py --base 9db2ccd --body-file /dev/null --labels lane/tests --author AzerNaouai` -> `pr-guards: 11 changed file(s), 5 failure(s)`; 6-file browser/smart-replay regression -> `20 failed, 92 passed` on both PR head and base `9db2ccd` (Linux environment missing `pynput`/pywinauto, so no PR regression). `gh.exe auth status` -> logged in as `Hedi-Choukeni` (keyring); `gh.exe pr view 157` -> `OPEN`, `CHANGES_REQUESTED`, head `12dd136`.
- **Record correction:** User 3's issue #143 clean-PC start-path cross-check on `ad54891` was already posted 2026-12-26 (`8094064776`: `--smoke-test` exit 0, interactive window opened, `once.log` tail). #143 remains `OPEN` for User 2's half; User 3's G3 re-run, R1–R7 verdicts, PR #154 and PR #155 are complete.
- **State:** no product code, gate row or `docs/STATE.md` changed; no merge to `main`. Recorded as routine PR #158 (`66545c5`, `https://github.com/medamineessid/once/pull/158`, checks `8283156877`: doc/guard tests `49 passed`, all three append-only checks PASS, Ruff clean, `468 files already formatted`, local `pr-guards` 0 failures under `Task: tasks/TASK-043.md`); waits on User 2 cross-review `APPROVE`, `CI` and `pr-guards`. Release PR #112 stays DEFER (no G2 record on `ad54891`); G5 stays DEFER; PR #157 waits on User 2's brief/process fixes and owner landing decision.

## 2027-01-01 (later) — User 3: nudges to User 2 and U3-11 session pack prepared (TASK-047)

- **What / Why:** after the live state check showed no new User 2 work, the user approved preparing the two offered follow-ups: a short nudge to `@AzerNaouai` on PR #157/#158, and a local U3-11 live-session checklist/evidence template for User 3 + User 1. TASK-047 requires recording every step, command, result and next step in the same session.
- **Live check before nudging:** `gh.exe pr checks 158` -> `CI pass 11m52s`, `pr-guards pass 4s`, `SonarCloud Code Analysis pass 38s`; `gh.exe run view 53152800076` -> `status=completed`, `conclusion=success`, jobs `pr-guards`/`CI` `success`; `gh.exe pr view 158` -> `OPEN`, `mergeStateStatus=CLEAN`, `reviewDecision=""`; `gh.exe pr view 157` -> `OPEN`, `CHANGES_REQUESTED` (unchanged since `8283075601`).
- **Action (GitHub nudges, not new verdicts or gate records):** PR #157 comment `8284124820` (https://github.com/medamineessid/once/pull/157#issuecomment-8284124820) — asks User 2 for the A5 brief + `Task:` line and owner coordination on the 4 owner-only paths; PR #158 comment `8284125763` (https://github.com/medamineessid/once/pull/158#issuecomment-8284125763) — reports green CI/pr-guards/SonarCloud and asks for the standing cross-review `APPROVE` to close the routine item under TASK-045.
- **Action (local, outside the repo):** prepared `/tmp/opencode/u3-11-live-session-checklist.md` and `/tmp/opencode/u3-11-evidence-template.md` from `docs_recovery/USER3_TASKS.md` (D9 U3-11), `docs/REAL_DESKTOP_CHECKLIST.md`, `docs/evidence/TEMPLATE.md`, `docs/evidence/PRIVACY_CHECKLIST.md`, `docs/RUN_SHEET_G3.md`, `docs_recovery/evidence/u3-summary.md` and `ui/strings.py`. Covers the 8-step GUI flow (record → review → approve → replay → break → repair → retry → history), `shots/scenarios/u3-11/NN-step.png` captures, 960/1600 widths, 150% scaling, top-three usability disposition, privacy/redaction and the 7-section `real desktop` attestation. All boxes unticked, all cells placeholder, no evidence level claimed; U3-11 stays `not verified`.
- **Checks:** docs/guard tests `49 passed`, `check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md` PASS, `check_pr_guards.py --base origin/pilot/integration --body-file <PR body> --labels lane/docs --author Hedi-Choukeni` `0 failure(s)`; Ruff clean.
- **Failed attempt and fix (TASK-047):** first `git push` used an over-escaped `credential.helper` value -> `"/mnt/c/Program: not found` and `fatal: could not read Username for 'https://github.com'`; retried with `git -c credential.helper='!"/mnt/c/Program Files/GitHub CLI/gh.exe" auth git-credential' push origin pilot/u3-pr157-review-log` -> `e62629c..5a404c2` pushed. Evidence comment on PR #158: `8284165275` (https://github.com/medamineessid/once/pull/158#issuecomment-8284165275).
- **Next step:** User 2 posts the PR #158 cross-review `APPROVE` (then routine merge into `pilot/integration`, never `main`) and fixes PR #157's process blockers; User 3 + User 1 run the U3-11 live Windows session when both are available, fill the evidence copy and link it from `docs_recovery/EVIDENCE.md`; owner alone moves any gate row or evidence level.

## 2027-01-01 (15:22 UTC) — User 3: U3-11 pack audit and daily line update (TASK-043 / TASK-047)

- **Live check:** `gh.exe pr list` -> PR #158 `OPEN`, `UNSTABLE` (CI rerunning on `86c4fe6`, run `53157766822`; `pr-guards` pass, SonarCloud pass), PR #157 `OPEN`, `CHANGES_REQUESTED` on `12dd136`, PR #112 `OPEN`, `BLOCKED`; `gh.exe api repos/medamineessid/once/events?per_page=20` -> newest non-bot activity is User 3's own comments at 15:16–15:18Z; last User 2 activity `2026-12-30T20:59:35Z` (PushEvent), last owner activity `2026-12-30T22:17:23Z` (issue comment `8236374581`). No new work to cross-review.
- **Audit of the local U3-11 pack:** read `scripts/show_run_evidence.py` (CLI takes `--data-dir` and `--runs`, prints JSON; **no** positional run id) and `ui/shell.py` (`ShellPages` lists 9 pages: home, my automations, activity, settings, review, create, editor, repair, run report). Corrected both `/tmp/opencode/u3-11-live-session-checklist.md` and `/tmp/opencode/u3-11-evidence-template.md`: replaced `scripts/show_run_evidence.py <run id>` with `.venv\Scripts\python.exe scripts\show_run_evidence.py --runs 10` (optional `--data-dir`), expanded the width-check list to all 9 shell pages and added the `<300 KB`, app-window-only capture limit from `docs_recovery/evidence/u3-summary.md`. Still unticked and unrun; U3-11 stays `not verified`.
- **Action (GitHub):** posted the later daily line (done / next / blocker) on PR #112 (`8284253844`, https://github.com/medamineessid/once/pull/112#issuecomment-8284253844), superseding `8283087843` from earlier today.
- **Checks:** doc/guard tests `49 passed`, `check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md` PASS, `check_pr_guards.py --base origin/pilot/integration --body-file <PR body> --labels lane/docs --author Hedi-Choukeni` `0 failure(s)`; Ruff clean.
- **Next step:** wait for User 2's PR #158 `APPROVE` and PR #157 process fixes; run the U3-11 live session with User 1 when both are available. No gate row, `docs/STATE.md` or product code changed.

## 2027-01-01 (later) — User 3: routine sync-line corrections in current-state docs (TASK-043 / TASK-045 / TASK-047)

- **What / Why:** the current-state sync lines in `docs/STATE.md` ("Next steps" item 1), `docs_recovery/RESUME.md` (2027-01-01 owner-state bullet) and `docs_recovery/HANDOFF.md` (owner-window list) still implied the PR #157 cross-review was pending, and did not record the 2027-01-01 User 3 steps. Routine sync lines recording changes already decided are allowed under TASK-045 and TASK-043's "Files allowed"; no gate row, freeze, `docs/STATE.md` capability claim or product code changed.
- **Action:** updated `docs/STATE.md:69` to state User 3's PR #157 `REQUEST CHANGES` (`8283075601`) and the remaining User 2/owner blockers plus routine PR #158; added a `## 2027-01-01 (User 3)` section at the top of `docs_recovery/HANDOFF.md` (before the dated history, gate table untouched); appended the 2027-01-01 User 3 record to `docs_recovery/RESUME.md:63`. This entry is the step record per TASK-047.
- **Checks:** `python3 -m pytest tests/test_docs_index.py tests/test_governance_docs.py tests/test_team_plan_docs.py tests/test_gate_freeze_docs.py tests/test_check_pr_guards.py -q` -> `49 passed`; `check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md` PASS; `check_pr_guards.py --base origin/pilot/integration --body-file <PR body> --labels lane/docs --author Hedi-Choukeni` -> `4 changed file(s), 0 failure(s)`; `ruff check .` `All checks passed!`; `ruff format --check .` `468 files already formatted`; `wc -l docs/STATE.md docs/PLAN.md` -> `80`, `118` (limits 80 / 120).
- **Next step:** User 2's PR #158 cross-review `APPROVE` and PR #157 process fixes; U3-11 live session with User 1 remains unrun. Owner alone moves any gate row or evidence level.

### Correction to the entry above (same session, TASK-047 — failed attempt and fix)

- After commit `bf8a91d` was pushed to PR #158, `python3 scripts/check_pr_guards.py --base origin/pilot/integration --body-file /tmp/opencode/u3-pr-body.md --labels lane/docs --author Hedi-Choukeni` -> `pr-guards: 5 changed file(s), 2 failure(s)`: `FAIL: file outside the task brief: docs/STATE.md` and `FAIL: file outside the task brief: docs_recovery/RESUME.md`. Cause: `allowed_patterns()` in `scripts/check_pr_guards.py` takes only the first backticked path per line under "Files allowed", so `TASK-043.md` yields only `('docs_recovery/REVIEW_QUEUE_2026-12-26.md', 'docs_recovery/USER3_TASKS.md', 'docs_recovery/HANDOFF.md', 'docs_recovery/DAILY_LOG.md')`; the earlier pre-commit guard run reported `2 changed file(s), 0 failure(s)` because it did not count uncommitted edits. No guard file was changed (owner-only).
- **Fix:** `git checkout origin/pilot/integration -- docs/STATE.md docs_recovery/RESUME.md` — both files restored to base on `pilot/u3-pr157-review-log`; the accurate 2027-01-01 User 3 handoff section stays in `docs_recovery/HANDOFF.md` (allowed by `TASK-043.md`), along with this log and the `USER3_TASKS.md` addendum. Re-run `check_pr_guards.py` -> `3 changed file(s), 0 failure(s)`. A follow-up commit fixes GitHub `pr-guards` on the pushed head; no force-push, no merge to `main`.

## 2027-01-01 (later) — User 3: U3-11 pre-session mechanical probe (TASK-047)

- **What / Why:** to make the U3-11 live-session pack actionable, probed the focused UI test set that covers its GUI flow on the local Linux Python 3.14.4 / PySide6 6.12.0 environment (`QT_QPA_PLATFORM=offscreen`), on branch head `1ded95e`.
- **Exact command and result:** `QT_QPA_PLATFORM=offscreen python3 -m pytest -q tests/test_review_ui.py tests/test_review_page.py tests/test_repair_panel.py tests/test_activity_page.py tests/test_consent_ui.py tests/test_editor_layout.py tests/test_shell.py` -> `23 failed, 89 passed, 1 error in 45.54s`.
- **Root cause (inspected, environment-only, not product defects):** `tests/test_repair_panel.py::test_the_panel_shows_the_failed_step_and_the_reason` -> `ModuleNotFoundError: No module named 'pynput'` (`integrations/kill_switch.py:76`); `tests/test_shell.py::test_recording_review_approval_opens_editable_draft` -> `engine.errors.WorkflowValidationError: Step observation-1 executable must be an absolute path.` (`engine/workflow.py:740`, Windows absolute-path validation on POSIX `tmp_path`). Same Linux/Windows boundary already noted in `docs_recovery/evidence/u3-summary.md` and in the PR #157 cross-review (`8283075601`).
- **Action:** added a "Pre-session mechanical check (Windows, `tests only`)" section to `/tmp/opencode/u3-11-live-session-checklist.md` with the native PowerShell command to run before the live session, plus the Linux probe output and its environment-only causes; added the same command to section 4 of `/tmp/opencode/u3-11-evidence-template.md`. Evidence level of the probe: **tests only** (Linux); no U3-11 run, no gate call, no evidence-level change.
- **Checks:** doc/guard tests `49 passed`, `check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md` PASS, `check_pr_guards.py --base origin/pilot/integration --body-file <PR body> --labels lane/docs --author Hedi-Choukeni` `3 changed file(s), 0 failure(s)`; Ruff clean.
- **Next step:** run the PowerShell pre-session check on Windows during the U3-11 live session with User 1 and paste its real output into section 4 of the evidence copy; no other lane work actionable until User 2 or the owner moves.

## 2027-01-01 (15:58 UTC) — User 3: PR #158 green checks and PR #157 guard probe (TASK-043 / TASK-047)

- **Live check:** `gh.exe pr checks 158` -> `CI pass 11m52s`, `SonarCloud Code Analysis pass 40s`, `pr-guards pass 5s` (run `53159518433`); `gh.exe pr view 158` -> `OPEN`, `mergeStateStatus=CLEAN`, `reviewDecision=""`, head `14acaa3`. `gh.exe api repos/medamineessid/once/events?per_page=10` -> no new User 2 or owner activity (last non-bot activity is User 3's own comments and SonarCloud at 15:34–15:35Z).
- **PR #157 local guard probe (scratch files under `/tmp/opencode/`, no repo files changed):** wrote `/tmp/opencode/tasks/TASK-0A5.md` with `## Files allowed` listing all 11 PR #157 files (one backticked path per line) and `/tmp/opencode/pr157-body-with-task.md` with `Task: tasks/TASK-0A5.md`; ran `python3 scripts/check_pr_guards.py --base 9db2ccd --head 12dd136 --brief-dir /tmp/opencode --body-file <probe body> --labels lane/tests --author AzerNaouai` -> `pr-guards: 11 changed file(s), 4 failure(s)`, all `FAIL: owner-only path changed` for `controller/service.py`, `engine/workflow.py`, `integrations/chrome_devtools.py`, `integrations/chrome_web_adapter.py`. Conclusion: the `Task:` line + A5 brief clears rule 4 (5 → 4 failures), but no brief can clear the 4 `OWNER_ONLY` TASK-045 major paths; only the owner's landing decision can.
- **Actions (GitHub comments, no new verdict or gate record):** PR #158 `8284969266` (green checks on final head `14acaa3`; only User 2's cross-review `APPROVE` remains under TASK-045); PR #157 `8284970018` (exact guard probe command and residual 4 owner-only failures).
- **Checks:** doc/guard tests `49 passed`, `check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md` PASS, `check_pr_guards.py --base origin/pilot/integration --body-file <PR body> --labels lane/docs --author Hedi-Choukeni` `3 changed file(s), 0 failure(s)`; Ruff clean.
- **Next step:** User 2's cross-review `APPROVE` closes routine PR #158 into `pilot/integration` (never `main`); PR #157 still needs the A5 brief + `Task:` line and owner landing decision; U3-11 remains `not verified` pending the live Windows session with User 1.
