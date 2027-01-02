# Evidence index — pilot

A P0 is complete only when the named test passes **and** a proof artefact is linked here at the
stated level (L0 unit, L1 persistence, L2 controlled/scripted run, L3 real desktop). A green test
written by the implementer is not a substitute for User 1's independent check.

P0-09 has both levels linked. P0-03 has the L2 probe, the named tests, and an independent PASS from
User 2 on 2026-12-06, so it is Passed. P0-05 has its two contracted L0 tests and
a scripted L2 Calculator run, but both are owner-authored, so it is Partial until User 2 or the
human owner independently reruns them. P0-08 has its four contracted tests and User 2's completed
implementation (PR #91, integrated as #93 `46366b2`); the owner independently verified it at L0 on
2026-12-07, so it is Passed. P0-13 has the packaged smoke
test, isolated-data test, and viewed 100%/150% captures linked below. "Not started" means no proof
artefact has been linked.

| ID | Level | Status | Proof artefact | Verified by | Notes |
| --- | --- | --- | --- | --- | --- |
| P0-01 | L0 + L3 | Not started |  |  | Arbitrary action order recorded and replayed |
| P0-02 | L0 + L3 | Not started |  |  | Plain-language review; observation-only marker |
| P0-03 | L0 + L2 | Passed | `evidence/g1-policy-probe.log` (L2 probe green); `evidence/integration-88b0ea2.log` (post-merge rerun); post-merge #79 section below; #50 review 2026-12-06 | User 2 independent review PASS on 2026-12-06; User 1 reviewed the #74 fix before integration | No mutation through the fallback path; #74 fix at `2411c32`; harness exit 0 on `4d7dcec`; G1 Passed |
| P0-04 | L0 + L2/L3 | Not started |  |  | F1 action vocabulary, each with a real result |
| P0-05 | L0 + L2 | Partial | `tests/test_uia_adapter.py::test_a_moved_control_is_found_by_identity`; `::test_a_renamed_control_stops_instead_of_guessing`; `evidence/p0-05-calculator-l2.log` (L2 Calculator Standard → Scientific) | User 1 wrote the tests and ran the L2; reran the harness on 2026-12-07 (`a239865`: L0 `2 passed`, L2 `1 passed`); still owner-run, independent review pending | Moved control found by identity or stops; one click in Calculator is not the G2 tour |
| P0-06 | L0 + L3 | Passed | `tests/test_pick_mode.py::test_pick_returns_a_descriptor_without_clicking`, plus the eight refusal, rearm and no-pick-after-stop tests in the same file; G3 record on PR #112 (2026-12-22) | Owner ran the file on 2026-12-09: `9 passed`; User 3 picked a real File Explorer row with `Ctrl+Alt+P` on 2026-12-22 (own-window and password refusals quoted); owner read and called G3 PASS | Pick mode is implemented and tested; the `Ctrl+Alt+P` path ran on a real desktop in the G3 record |
| P0-07 | L0 + L3 | Passed | `tests/test_repair.py::test_history_links_failed_repair_and_retry`; `::test_retry_requires_a_fresh_approval`; `::test_retry_refuses_a_stale_override`, `::test_retry_refuses_an_override_for_a_different_workflow`; G3 record on PR #112 (2026-12-22) | Owner ran the tests on 2026-12-09 (green); User 3 ran the repair loop on a real desktop and posted the record on 2026-12-22; owner read and called G3 PASS | Real-desktop repair: failed run, pick, fresh approval, retry `96536fbd` SUCCEEDED with prior step `SKIPPED` and `override_applied=step-2`, linked history, restart restore, stale-target refusal |
| P0-08 | L0 | Passed | `tests/test_safety_class.py` (the four contracted names); `tests/test_recording_provider.py`; `docs_recovery/HANDOFF.md` P0-08 section | User 2 implemented (PR #91, commits `210ba14`/`a9c5ace`); User 1 independently ran and verified on the merged head `46366b2`, 2026-12-07 | Safety classes, including destructive refusal; owner-verified L0, G1 not called, no real-desktop run |
| P0-09 | L0 + L2 | Passed | `evidence/consent-probe-u3.log` (L2) and the three contracted tests in `tests/test_consent.py` (L0) | User 1 ran the probe and the three tests | No cloud call without per-use consent |
| P0-10 | L0 + L1 | Partial (owner-run) | `tests/test_repair.py::test_a_saved_target_is_found_after_a_restart`, `::test_retry_survives_a_restart`; `tests/test_overrides.py::test_override_round_trips_across_a_restart` | Owner ran all three on 2026-12-09 (green) | L1 only, owner-run; no independent check |
| P0-11 | L0 | Partial (owner-run) | `tests/test_workflow.py::test_workflow_runner_cancels_before_remaining_steps`; `tests/test_kill_switch_run.py::test_cancel_during_a_wait_returns_cancelled_not_failed` | Owner ran both on 2026-12-09 (green) | A cancelled run is reported CANCELLED, not FAILED; no independent check |
| P0-12 | L0 + L3 | Not started |  |  | Plain failure text; no internal IDs in the UI |
| P0-13 | L1 + L2 | Passed | `evidence/p0-13-build.log`; `evidence/p0-13-home-100.png`; `evidence/p0-13-home-150.png`; `tests/test_app_entry.py::test_data_dir_flag_isolates_the_database` | User 1 ran the build, smoke test, named test, and viewed both captures | First build shipped no fonts and rendered boxes; `once.spec` now collects `assets/fonts` |

## Gate results

| Gate | Called | Result | Evidence |
| --- | --- | --- | --- |
| G0 | Not called | Prepared; collaborator confirmation pending | `DAILY_LOG.md` 2026-11-30 |
| G1 | Called 2026-12-06 | **PASS** | #50 review by `@AzerNaouai`; `scripts/g1_review.py` on `4d7dcec`; PR #79, #81, #82; G1 section below | User 2 independent review of the User 1 policy code; User 1 independent review of the User 2 #74 fix | P0-03 moves to Passed; first `pilot/integration` -> `main` release is allowed |
| G2 | Not called | Blocked attempt 2026-12-07, no result | G2 attempt section below | The desktop had no `Untitled - Notepad` window; focus failed and every later step was SKIPPED. Nothing was driven, so no gate result exists |
| G3 | Called 2026-12-22; re-run called 2026-12-29 | **PASS** on `421070b` (2026-12-22) and **PASS** on `ad54891` (2026-12-29) | PR #112 comment by User 3, 2026-12-22 12:45 UTC (correction 13:31 UTC); PR #112 comment by User 3, 2026-12-26 (`8094645958`) on `ad54891`; owner read and decision 2026-12-22 and 2026-12-29; section at the end | Record on frozen `421070b`: retry `96536fbd` SUCCEEDED, prior step `SKIPPED` / `Not repeated: completed in an earlier run.`, `override_applied=step-2`, restart and stale-target refusal verified. Re-run on frozen `ad54891`: baseline `1da59fec` SUCCEEDED; failed run `544289b1` FAILED (`Could not find the 'once-g3-target' listitem in g3-ad54891-run. after 1 attempt(s).`); retry `94387490` SUCCEEDED; step 1 `SKIPPED` with the not-repeated message; `override_applied=step-2`; restart and stale-target refusal verified |
| G4 | Not called — withdrawn | — | Owner decision on PR #112, 2026-12-21 13:43 UTC | No eligible independent runner (all three authored files on the tested path); Calculator harness Windows 10 `CalculatorResults` mismatch recorded as harness defect |
| G5 | Not called | DEFER: 0 participants observed |  | "G2 record read" precondition also unmet (no G2 record). Owner answer 2026-12-29: User 3 cannot observe P3–P4 (authored the recorder/recording flow); no eligible team observer; a session needs an observer who wrote no code in this repository |

D4 decision (2026-12-17): G5 is **DEFER** (fewer than three participants observed) and the
release to `main` is **DEFER** (PR #112 unmerged). G2, G3 and G4 were not called because no
independent runner posted a record. Full record: `docs_recovery/D4_RELEASE_DECISION.md`.

Owner pass 2026-12-17 (later, not a gate): PR #111 merged after User 3's APPROVE of the UI half
(the audit half was not reviewed); #125 and #126 docs PRs merged; code head `fed15d9`. Because no
gate run had been made on `1ef35e1`, the gate sheets and TASK-025/026 were re-frozen at `fed15d9`.
Owner checks on `fed15d9`: full suite `1409 passed, 6 skipped`; Ruff clean; UI audit offscreen 100%
`findings: 0`; `g1_review.py` exit 0; four fake harnesses `PASS` with `acceptance_claim: false`;
the `Calculator` grep finds no product-code hits. No gate was called, G2–G5 stay **not called**,
and no evidence level moves.

UI polish pass 2026-12-17 (not a gate): PR #129 merged with code commit `e3e6c70`. Four visible
defects found in the 100%/150% screenshot recheck were fixed: the invisible checkbox indicator,
high-DPI icon DPR clipping (the Build arrow at 150%), the full-width EmptyState action, and the
blank Details canvas. Checks on `e3e6c70`: full suite `1412 passed, 6 skipped in 196.91s`; Ruff
format/check clean; real-Windows UI audit (3 scales × 3 sizes) `total: 0`; 12 app-window captures at
100% and 150% plus the checked delete-dialog capture viewed; `g1_review.py` exit 0;
`probe_policy_bypass.py` refused the mutating workflow and ran the read-only report;
`probe_consent.py` `0 network calls / 1 network call`; all four `accept_*.py --fake` `PASS` with
`acceptance_claim: false`. Gate sheets and TASK-025/026 re-frozen at `e3e6c70` (superseded
`fed15d9`, which superseded `1ef35e1`; no gate run had used either earlier hash). No gate was
called, G2–G5 stay **not called**, and no evidence level moves.

G2 freeze clarification 2026-12-21 (docs only, not a gate): issue #132 reported conflicting
frozen-head text inside the `e3e6c70` checkout. `e3e6c70` (`e3e6c70bccd34f72c0322d690fbaa8317dcaecb9`) is the authoritative code head; active run sheets and task briefs are read from the docs head on `origin/pilot/integration`, not from the frozen checkout (`docs_recovery/GATE_FREEZE.md`, guard `tests/test_gate_freeze_docs.py`). G2 baseline on `e3e6c70`: `1412 passed, 6 skipped`; the three G2 fake harnesses `PASS` with `acceptance_claim: false`. Code unchanged; G2–G5 stay **not called** and no evidence level moves.

G3 dry-run blocker fix and re-freeze 2026-12-21 (not a gate): owner-authored PR #134 (`6585635`,
merged as `414415c`; `tasks/TASK-029.md`) fixed the blockers found in User 3's 2026-12-20 dry-run:
editor kind selector and `FOCUS_WINDOW`, authorized-folder forwarding/persistence, repair retry
with smart replay off, real process clue (`explorer.exe`), refusal of unnamed password fields via
UIA property `30019`, honest failed-retry label, inspector styling/no horizontal scroll, and
read-only `scripts/show_run_evidence.py` for run ids/`override_applied`. Owner checks on
`6585635`: full suite `1436 passed, 6 skipped`; Ruff clean; four `accept_*.py --fake` `PASS` with
`acceptance_claim: false` (repair block `first_run_status: FAILED`, `prior_step_status: SKIPPED`,
`repairs_recorded: 1`, `real_pick: false`, `real_click: false`); policy probe `REFUSED`; consent
probe `0 network calls / 1 network call`; `g1_review.py` exit 0; `app.py --diagnose` exit 0;
100% app captures of editor inspector and repair failed-retry history viewed under
`shots/tmp/g3-fixes/` (ignored; offscreen 960/1600 and 150% captures were layout-only because
bundled fonts are unavailable offscreen). No real-desktop run was performed. Freeze moved to
`6585635` with `GATE_FREEZE.md`, G2/G3/G4 sheets and TASK-025/026 updated together;
`docs_recovery/ACCELERATION_PLAN_2026-12-21.md` issued. **No gate was called; G2–G5 stay not
called and no evidence level moves.** PR #134 remains owner-authored; independent review and
non-author gate runs are owed.

### G1 authorship note (2026-12-01)

User 2 had no branch, PR, or comment on the pilot when this was written. To unblock G1, User 1
added the fallback refusal in `controller/service.py` (application service, not engine, recorder,
or UI) and the two contracted tests. Both probes now pass. Because the fix was not written by
User 2, G1 stays **not called**: User 2 or the human owner must read the diff and independently
run the probes before acceptance. The tests are not a substitute for that review.

### G1 independent review 2026-12-04 — REQUEST CHANGES

User 2 reviewed `684b9c0` at `5eb816a` and confirmed the policy placement: `run_workflow` refuses
before the runner for every kind in `MUTATING_DESKTOP_KINDS`, read-only workflows still run, and the
approved route remains separate. Evidence: both probes pass,
`test_run_workflow_refuses_click_ui_element`, `test_run_workflow_refuses_before_any_earlier_step_runs`,
`tests/test_run_path_policy.py` (4 passed), and
`test_worker_refuses_mutating_workflow_without_approval`.

The review is **REQUEST CHANGES**, not acceptance:

- **HIGH (#74):** `DesktopApproval` is a public frozen dataclass and `run_desktop_approved` checks
  only `isinstance`. A caller can construct an approval for a valid workflow without
  `approve_desktop_workflow`. Reproduced on `3fdf534`: a hand-made approval for a valid `TYPE_TEXT`
  workflow ran `SUCCEEDED`. The allowlist still applied, but factory provenance was bypassed.
- **LOW:** the mixed-workflow test asserted no desktop-provider calls but did not observe whether
  `REPORT` ran before the refusal. The patched test must assert the progress callback never fired.

G1 stays **not called**. User 2's local patch is not part of `684b9c0`; it must be pushed as a PR,
reviewed, and the four review steps re-run on the patched revision.

### G1 independent review 2026-12-06 — PASS

User 2 (`@AzerNaouai`) re-ran the review on a clean `4d7dcec` tree, comparing `684b9c0..2411c32`.
Their #50 comment reports:

- mechanical harness exit 0; policy bypass probe refused the mutating `TYPE_TEXT` before execution
  and the read-only `REPORT` ran; consent probe `0 network calls / 1 network call`; six named G1
  tests passed (one warning); 56 additional targeted tests passed in 3.01 s;
- fallback policy PASS: `REPORT` + `TYPE_TEXT` refused before `WorkflowRunner`, no earlier step ran,
  `REPORT`-only remained available, and all 13 mutating kinds were refused;
- forged approval PASS: manually constructed and forged approvals rejected; a legitimate
  gate-issued approval succeeded using the validated workflow snapshot;
- limitations stated by the reviewer: no full suite and no real-desktop automation; the harness was
  absent at `2411c32`, so it ran on `4d7dcec`; the relevant probes/tests were byte-identical.

**Owner decision: G1 PASS.** Authorship provenance, so no author self-reviewed their own change:

- The policy refusal `684b9c0` was written by User 1 and independently reviewed by User 2.
- The #74 fix `20c1921` was written by User 2 and independently reviewed and verified by User 1
  before integration (PR #79), including the full suite and both probes. User 2's re-run corroborates
  it but is not the independent review of their own fix.

P0-03 moves to **Passed**. The first `pilot/integration` -> `main` release is allowed; the release
PR still needs a collaborator author because the owner is the only code owner and cannot self-approve.

### P0-08 classifier note (2026-12-02)

User 2's branch added `engine/safety.py::classify_safety`, but it classified every click as
`REVERSIBLE`, so a click on **Delete** would have run after workflow approval. The four test names
contracted in `PILOT_REQUIREMENTS.md` did not exist either. User 1 replaced the decision table with
the one in `PILOT_PLAN.md` §5.5, added `tests/test_safety_class.py` with the four contracted names
plus localized labels, unsaved closes and delete keystrokes, and left the class on the approved
step. P0-08 stays **Partial** until User 2 reads the diff and confirms the table is what the
recorder should produce.

Two further classifier gaps were found on 2026-12-02/03 and belong to the same review: #57
(`RawDraftAction.source_event` is ignored) and #60 (every `PRESS_KEYS` combination is
`DESTRUCTIVE`, including `ctrl+c`). Both have reproductions and are assigned to User 2.

### P0-08 completion and L0 verification (2026-12-07)

User 2's implementation (PR #91, commits `210ba14` and merge head `a9c5ace`) completed the safety
gate: deterministic desktop/browser paths stop before a provider call on `DESTRUCTIVE`, unknown or
missing class, and `READ_ONLY` on a state-changing kind; smart replay keeps its resolver
confirmation policy. The classifier now reads `RawDraftAction.source_event`, unions target,
descriptor and element identity (destructive evidence wins), is key-aware for `PRESS_KEYS`, and
fails closed on malformed target JSON. Save-before-close requires recorded evidence and matching
executable/process identity.

Because `engine/` and the append-only log are owner-only for collaborators, the tree landed through
the owner review branch as PR #93 (`46366b2`); the only merge resolution was appending User 2's
log entries. User 1 independently verified on the merged head:

- the four contracted tests -> `4 passed`;
- targeted safety/workflow/provider suites -> `187 passed, 1 skipped` (symlink skip);
- `scripts/g1_review.py` -> exit 0 (`probe_policy_bypass` REFUSED, consent `0 / 1`, 6 named tests);
- local full suite -> `1311 passed, 6 skipped in 163.06s`, exit 0;
- CI and SonarCloud on PR #93 -> pass.

P0-08 moves to **Passed** at L0. G1 is **not called** for this revision, and no real-desktop run is
claimed. A review follow-up is recorded in the handoff: the `READ_ONLY` inconsistency check covers
deterministic paths; smart replay relies on the resolver policy for the same steps.

### P0-09 test-name alignment (2026-12-01)

User 3's behaviour and tests were correct, but the three names contracted in `PILOT_REQUIREMENTS.md`
did not exist on his branch. To close the contract without changing the requirement, User 1 renamed
two of his tests and added the missing no-key case in `tests/test_consent.py`. Behaviour did not
change; the three contracted commands now pass. User 3 may rename them back only together with a
contract change agreed by both owners.

## Harness readiness (not gate evidence)

`scripts/accept_*.py` were run only with `--fake` on 2026-11-30. Those reports carry
`acceptance_claim: false` and prove the harness wiring, not any product feature. No P0 row above
is ticked from a fake run. See `DAILY_LOG.md` 2026-11-30 (U1-4) for the exact verdicts.

`scripts/accept_f1.py` still reports `NOT_READY`, now for a narrower and accurate reason: the five
step kinds validate, but the desktop provider has no `focus_window`, `double_click_element`,
`right_click_element`, `scroll_element`, or `press_keys` method yet. A step kind existing is not the
same as a capability that can run.

### Integration verification 2026-12-03 (`0c6f3f3`, not gate evidence)

- Full suite: `1179 passed, 5 skipped in 710.31s`, exit 0. Skips: two real-desktop, two symlink,
  and the opt-in smart-replay test (`ONCE_REAL_DESKTOP` unset).
- `probe_policy_bypass.py` -> `REFUSED`, exit 0.
- `probe_consent.py` -> `0 network calls / 1 network call`, exit 0.
- Fake harnesses: `accept_notepad` PASS, `accept_second_app` PASS, `accept_f1` NOT_READY,
  `accept_repair` NOT_READY; all carried `acceptance_claim: false`.
- PR #62 integrated User 2's UIA window-target fix and opt-in smart-replay test. PR #63 integrated
  User 3's app-wide visible-text token check. No real desktop was run and no gate was called.
- Output: `evidence/integration-0c6f3f3.log`.

### A3 real-desktop evidence 2026-12-04 (controlled window, not a gate)

- Command: `set ONCE_REAL_DESKTOP=1&& .venv\Scripts\python.exe -m pytest -q
  tests\test_smart_replay_real_desktop.py` -> `1 passed in 11.71s` on Windows 11 build
  10.0.26300.10075; re-ran at the final commit -> `1 passed in 14.85s`.
- The opt-in test creates a controlled local Qt window, saves a descriptor-bearing workflow,
  approves it, reloads it, reorders the target control so its position changes, re-resolves it by
  identity, clicks it through UI Automation, reruns, and checks the persisted history.
- Test-harness fixes only (`be9b6dd`): target the window by its stable `class_name` instead of the
  venv launcher PID, update the accessible name with the title so the postcondition is observable,
  and compare the serialized resolution decision by value.
- This is A3 evidence for the approval → rerun loop and the desktop adapter against a controlled
  window. It is **not** G2, F1 or gate evidence: no external application was driven, and the five
  F1 provider methods are still missing. No gate is called.
- Branch verification (`be9b6dd`): full suite `1179 passed, 5 skipped in 793.73s`, exit 0; both
  probes green. Output: `evidence/integration-be9b6dd.log`.
- PR #66 merged as `abcde87` after CI, SonarCloud and pr-guards passed. Re-ran the opt-in test on
  the merged branch -> `1 passed in 16.22s`.

### P0-05 identity evidence 2026-12-04 (Calculator, L0 + scripted L2, not a gate)

- Commands and output are in `evidence/p0-05-calculator-l2.log` (branch
  `pilot/u1-p005-calculator`, test commit `3bb8d3d`):
  - L0: `2 passed in 0.09s` for the two contracted names.
  - L2: `set ONCE_REAL_DESKTOP=1&& ... pytest tests\test_uia_adapter.py::test_a_real_calculator_control_is_found_after_the_layout_changes -q`
    -> `1 passed in 3.48s` on Windows 11 build `10.0.26300.10075`.
- The L0 moved case records `num7Button` at the old point, puts a different button there, and puts
  the real button at a new point. Replay resolves the moved button by automation id, name and role,
  clicks only it, and reports no `POSITION` evidence.
- The L0 renamed case removes the recorded id and name and puts a different button exactly on the
  recorded point. The run stops with `STOP`, performs no click, and says nothing was clicked.
- The L2 test records `num7Button` in Calculator Standard, switches to Scientific, confirms the
  button moved, and replays the recorded click through `SmartReplay`/`UiaTargetAdapter`. The
  resolution is `RESOLVED` with `AUTOMATION_ID` and no `POSITION`, and Calculator's display changes
  from 0 to 7. The test launches and closes only its own Calculator window and restores the mode.
- Branch verification (`3bb8d3d` code; docs in PR #69): full suite `1181 passed, 6 skipped in
  164.85s`, exit 0; `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0. Outputs: `evidence/full-suite-3bb8d3d.log`,
  `evidence/p0-05-branch-probes.log`.
- This is **not** G2, F1, L3 or gate evidence. It is one click in one external application, not the
  full external-application tour, and the person-owned `REAL_DESKTOP_CHECKLIST.md` was not run.
- The two tests and the L2 run are owner-authored. P0-05 stays **Partial** until User 2 or the human
  owner independently reruns them; PR #69 was merged as `6c3cda2` after CI, SonarCloud and pr-guards
  passed.

### Post-merge verification 2026-12-04 (`6c3cda2`, `5df5127`, not gate evidence)

- PR #69 merged into `pilot/integration` as `6c3cda2`; CI, SonarCloud and pr-guards passed.
- Full suite on the merged head in a clean worktree: `1181 passed, 6 skipped in 231.15s`, exit 0.
  Skips: three real-desktop, two symlink, and the opt-in Calculator test (`ONCE_REAL_DESKTOP`
  unset). Output: `evidence/full-suite-6c3cda2.log`.
- `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` -> `0 network calls / 1
  network call`, exit 0. Output: `evidence/post-merge-6c3cda2-probes.log`.
- PR #72 (test-only fix for the #71 Windows timeout flake) merged as `5df5127`. Full suite on that
  head: `1181 passed, 6 skipped in 327.15s`, exit 0; both probes green. Outputs:
  `evidence/full-suite-5df5127.log`, `evidence/post-merge-5df5127-probes.log`.
- No gate was called. P0-05 remains **Partial** until its owner-authored tests and L2 run are
  independently rerun.

### P0-13 one-folder packaging 2026-12-04 (L1 + L2, passed)

- Build: `python -m PyInstaller once.spec --noconfirm --clean` -> exit 0, ending
  `Building COLLECT COLLECT-00.toc completed successfully` / `Build complete!`. Output:
  `evidence/p0-13-build.log` (local username redacted as `<user>`).
- Smoke test: `dist\Once\Once.exe --smoke-test --data-dir <temp>\once-p013-data`
  -> `EXIT=0`, and the data folder contained `logs`, `once.db`, `recordings`, `workflows`. No
  user-profile data directory was touched.
- L1 test: `tests/test_app_entry.py::test_data_dir_flag_isolates_the_database` plus
  `tests/test_font_family.py` -> `2 passed in 2.06s`.
- Defect found and fixed: the first packaged screenshot (`shots/tmp/p013-home.png`, not committed)
  rendered every glyph as an empty box because `once.spec` shipped `datas=[]`. The bundle now
  collects `assets/fonts`, and the rebuilt package renders the real Anton/Inter faces.
- Visual check: viewed `evidence/p0-13-home-100.png` (100%) and `evidence/p0-13-home-150.png`
  (`QT_SCALE_FACTOR=1.5`), both app-window captures. Text renders correctly (`ONCE`,
  `AUTOMATE ANYTHING.`, navigation, cards); no boxes, no clipped or overlapping text, no leaked
  internal ids. File sizes 56 KB and 93 KB, under the 300 KB limit.
- Full suite: `1181 passed, 6 skipped in 184.39s`, exit 0. Ruff: `All checks passed!`;
  `361 files already formatted`.
- This is packaging evidence only. It does not call any gate and does not change P0-03/G1.

### Post-merge #79 — #74 approval provenance fix 2026-12-06 (`2411c32`)

- PR #79 integrated User 2's commit `20c1921` onto `3cf2e26` through an owner review branch. The
  commit author is preserved as `@AzerNaouai`; the owner wrote no engine/controller code and only
  resolved the append-only engineering-log conflict. Collaborator PR #77 was closed as superseded.
- Verification on the merged head `2411c32`:
  - `pytest tests/test_desktop_controller.py tests/test_run_path_policy.py -q` -> `29 passed in 3.74s`.
  - `pytest -q` -> `1186 passed, 6 skipped in 247.36s`, exit 0 (three real-desktop, two symlink,
    one opt-in Calculator skip).
  - `probe_policy_bypass.py` -> `REFUSED`, exit 0; `probe_consent.py` -> `0 network calls / 1
    network call`, exit 0.
  - Direct `DesktopApproval(...)` -> `TypeError`; forged `object.__new__` approval -> refused by
    `run_desktop_approved`.
- **Mechanical help, not acceptance:** `scripts/g1_review.py` prints HEAD, runs both probes and the
  six named policy/approval tests, and exits 0 only when they pass. It cannot call G1; the reviewer
  must still read the diff and record the written confirmation on #50.
- **G1 remains not called at the time of this section.** It was called later: see the
  **G1 independent review 2026-12-06 — PASS** section above. This section is post-merge verification,
  not gate acceptance.

### P0-05 rerun and G2 blocked attempt 2026-12-07 (`a239865`)

Both commands ran from PowerShell on the real Windows desktop. `a239865` was
the branch head then; it is content-equivalent to the integration merge
`a404ebe` for these files (docs only in between).

**P0-05 rerun (mechanical, not a gate):**

```text
$ $env:ONCE_REAL_DESKTOP='1'; ./.venv/Scripts/python.exe scripts/p0_05_review.py
HEAD: a239865 docs(pilot): mark the F1 methods executable and the real G2 tour next
2 passed in 0.33s          # L0 identity tests
1 passed in 5.60s          # L2 Calculator Standard -> Scientific
p005_exit=0
```

This is the same owner-authored test pair and Calculator probe, rerun by the
owner through the review harness. It is **not** an independent rerun. P0-05
stays **Partial** until User 2 or the human owner runs the harness and says so
on the tracking issue. It is not G2 evidence.

**G2 attempt (blocked, no result):**

- The desktop already had a modified Notepad document open. The harness expects
  a window titled `Untitled - Notepad`; that window did not exist.
- The first step failed with
  `The identified window was not found within 5 seconds, so focus was not changed. after 1 attempt(s).`
  Every later step was `SKIPPED` and the harness exited 1. No click, keystroke,
  or close reached any application. G2 remains **not called**.
- The run was stopped at that point. It did not close or save the person's
  document.

**Two defects the blocked run exposed (code inspection, not executed):**

1. `scripts/accept_f1.py` has no `LAUNCH_APPLICATION` step, but
   `close_application` refuses an app the run did not launch
   (`registered=false`). The harness therefore cannot pass its own close step
   even with a clean window. Scoped in `tasks/TASK-024.md`, together with the
   unique-window/own-PID requirement.
2. `click_element` refuses `invoke` on control types outside its clickable
   allowlist, and Notepad's editor is `Edit`/`Document`, so the click step
   would fail after the focus step was fixed. The existing
   `_click_element_center_fallback` is unreachable for those types because the
   guard raises first. Filed for User 2 as #96; the harness task does not hide it.

No real-desktop evidence is claimed from this attempt. The earlier P0-05
Calculator replay remains the only real-desktop run recorded for this date.

### F1 real tour on Character Map (2026-12-07, harness rework)

The F1 harness was reworked to launch its own scratch application and drive it
(`tasks/TASK-024.md`): the launch hook starts the app, waits for the visible
window, builds the workflow from the discovered title, and the harness cleanup
stops only the started process.

Real run on 2026-12-07:

```text
$env:ONCE_REAL_DESKTOP='1'
<once-repo>\.venv\Scripts\python.exe scripts\accept_f1.py
```

- Report: `mode: real`, `gate: G2`, `acceptance_claim: false`, `status: PASS`,
  `run.status: SUCCEEDED`; every step (`focus`, `click`, `double`, `right`,
  `scroll`, `keys`, `type`, `save`) `SUCCEEDED`; exit 0.
- Cleanup: the started process was stopped afterwards (0 leftover processes).
- The tour clicked the invokable button only (`automation_id=103`). It did not
  click an editor control, so the provider `Edit` refusal (#96) was not exercised.

This is a real external-application F1 run but not G2 gate acceptance, and the
provider click gap remains open (issue #96). The tour must not be read as proof
that clicking any control works.

## QA Framework merge and G3 editor safety re-freeze (2026-12-22; not a gate)

Owner checks only; no gate was called and no evidence level moves.

- PR #139 (merged as `6fa983a`) integrated User 2's QA Framework stack #136/#137/#138 with
  owner SonarCloud fixes `c8678fc`: the S5863 reliability bug fixed and the duplicated schema-2
  fixture moved to `tests/qa_helpers.py`. CI, `pr-guards` and SonarCloud passed (quality gate
  OK: reliability A, 0.6% new-code duplication). Test tooling only; no app behaviour change.
- PR #140 (head `421070b`, code commit `e6879b3`, brief `tasks/TASK-030.md`, merged as
  `1cce42f`) fixed the remaining G3 blocker from User 3's 2026-12-21 attempt on `6585635`: an
  editor-built `CLICK_UI_ELEMENT` step kept `READ_ONLY`. `WorkflowEditorSession.update_step` now
  re-derives `safety` with `classify_safety` when the kind changes. Owner-authored
  (AI-assisted), not gate evidence.
- Owner checks on `421070b`: full suite `1655 passed, 6 skipped in 169.75s`; Ruff format/check
  clean; four `accept_*.py --fake` `PASS` with `acceptance_claim: false`; `probe_policy_bypass.py`
  `REFUSED`;   `probe_consent.py` `0 network calls / 1 network call`; `g1_review.py` exit 0. No
  real-desktop run. Freeze moved to `421070b`; G2–G5 remain **not called** and PR #112 stays
  unmerged.

## G3 PASS and G4 withdrawn (2026-12-22 afternoon)

Owner read and decision on 2026-12-22; the G3 row moved to **Passed** and no other gate row moved.

- **G3 record:** User 3 (`@Hedi-Choukeni`) posted the `docs/RUN_SHEET_G3.md` template verbatim on
  PR #112 at 12:45 UTC on frozen head `421070b` (`git log -1 --oneline` matches), with a 13:31 UTC
  correction to the local-suite line: `1655 passed, 6 skipped`, matching the owner baseline (the
  earlier `5 failed, 1650 passed` was Chrome unavailable plus `git_sha UNKNOWN` in a WSL-created
  worktree). Record values: baseline `ba73c888` SUCCEEDED; renamed-target run `0003305e` FAILED
  (`Could not find the 'once-g3-target' listitem in g3-run-final. after 1 attempt(s).`); retry
  `96536fbd` SUCCEEDED with step 1 `SKIPPED` / `Not repeated: completed in an earlier run.` and
  `override_applied=step-2`; own-window and password refusals quoted; restart restore and
  stale-target refusal verified; `accept_repair.py --fake` PASS with `acceptance_claim: false`.
  Head check: `git diff --name-only 421070b..origin/pilot/integration` lists only docs/tasks files.
  Independence: the repair files (`d753fbb`, `08fc3d7`, `7d46884`, `57bf7cf`, `6585635`) are
  owner-authored; User 3 authored `d9699ca` (`_validate_approved_overrides` in
  `controller/service.py`), an approved-override safety guard in the shared approval gate, not
  the repair behaviour under test. **Owner decision 2026-12-22: G3 PASS.**
- **G4 withdrawn:** owner decision on PR #112 (2026-12-21 13:43 UTC): no eligible independent
  runner (all three team members authored files on the tested launch/click/inspect/close path; the
  owner cannot self-clear), and the Calculator harness has a Windows 10 `CalculatorResults`
  mismatch recorded as a harness defect. G4 stays **not called**.
- **G2 / G5:** no G2 record was posted as of 13:48 UTC; G5 has 0 participants and its "G2 record
  read" precondition is unmet. Both stay **not called**.
- **PR #112:** head `1efa211`, `CI` and `pr-guards` pass, SonarCloud quality gate passed (12:24
  UTC). Release stays **DEFER** (conditions 2, 4, 5 open).

## G2 re-freeze at `ad54891` (2026-12-26; not a gate)

Owner checks only; no gate row moved, no evidence level moved, no real-desktop run was made.

- **Why:** the 2026-12-25 answer kept G2 on `421070b`, but that head cannot finish
  `docs/RUN_SHEET_G2.md`: `CLOSE_APPLICATION` is always refused there (no per-run confirmation
  before `ce86190`), a second recording does not start without a restart (`e85e5da`), and the
  launched-window wait/typing merge (`86c5399`) and noise filter (`dc29469`) are missing.
- **New frozen head:** `ad54891` (`ad548918de213dd283a82813158cd58f937bcb20`, last code commit
  `c87bdf4`, after PR #152 merge `2978378` and PR #153 merge `943812a`). `6585635` and `421070b`
  worktrees are void. G3 stays **Passed 2026-12-22** on `421070b` only; the repair panel changed
  after it, so a release decision may require a G3 re-run on this head.
- **Owner checks on `ad54891`:** full suite `1686 passed, 6 skipped`; Ruff format/check clean;
  four `accept_*.py --fake` `PASS` with `acceptance_claim: false`; `probe_policy_bypass.py`
  `REFUSED`; `probe_consent.py` `0 network calls / 1 network call`; `g1_review.py` exit 0. No
  real-desktop run; G2–G5 states unchanged (G2 not called, G3 Passed on `421070b`, G4
  withdrawn, G5 DEFER); PR #112 open and DEFER.

## G3 re-run PASS on `ad54891` (2026-12-29; owner read and call)

- **Record:** PR #112 comment by User 3 (`@Hedi-Choukeni`), 2026-12-26, posted verbatim from `origin/pilot/integration` (`5fd0dbe`), comment `8094645958`.
- **Head:** `ad54891 test(docs): accept an explicit no-code-after-freeze statement` (matches the frozen head).
- **Machine:** Windows 10 Pro 10.0.19045, 64-bit, English UI (en-US; system locale en-GB), 125% scaling.
- **`accept_repair.py --fake`:** PASS, `acceptance_claim: false`, first run FAILED, prior step SKIPPED, one repair recorded, no real pick or click.
- **Baseline run `1da59fec-1f79-496b-b08e-e1f700203261`:** SUCCEEDED (the click opened `once-g3-target.txt`; the verify step checked `once-g3-verify.txt`).
- **Failed run `544289b1-5cc6-4e27-8df7-16464358cd39`:** FAILED — `Could not find the 'once-g3-target' listitem in g3-ad54891-run. after 1 attempt(s).`
- **Repair:** old target shown: no (first repair; the panel said "This step has no saved control to replace."); picked line `Automation id: 0 · Role: ListItem · Name: once-g3-target-renamed · Program: explorer.exe`; own-window refusal `That is Once's own window. Point at the application you are automating.`; password refusal `This is a password field. Once will not record it.`
- **Retry run `94387490-387e-4aad-b0b1-4b353acd8b4a`:** SUCCEEDED; step 1 `SKIPPED` — `Not repeated: completed in an earlier run.`; `override_applied=step-2`; history line `Step "Open target file" retry today at 14:45: Succeeded.`
- **Restart:** repair state and authorized folder survived; the stale target after editing the automation was refused with `The saved target is out of date` and the retry stayed disabled.
- **What the record could not check:** G3 itself (not self-called); one control type only; no G2 tour; smart replay stayed off; full suite on `ad54891` `1686 passed, 6 skipped`; `--fake` is backend proof only.
- **Owner call 2026-12-29:** all template fields are complete; independence basis: User 3 did not author the repair panel, retry backend or pick mode. **G3 Passed 2026-12-29 on `ad54891`.** The 2026-12-22 pass on `421070b` stays history. No other gate row moved; frozen code head unchanged. Announcement: https://github.com/medamineessid/once/pull/112#issuecomment-8194756342
