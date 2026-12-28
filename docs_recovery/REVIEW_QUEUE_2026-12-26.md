# Human review queue — 2026-12-26

Status: current · Last verified: 2026-12-28 (standing cross-review policy and increased daily load added) · Owner: User 1 (`@medamineessid`)

This page assigns the human review of the owner's work since the last review cycle
(`docs/REVIEW_PR111.md`, 2026-12-17, base `fed15d9`) to the two collaborators.

- **User 2 = `@AzerNaouai`** — engine, safety boundary, approval gate, controller, QA/CI, gate docs.
- **User 3 = `@Hedi-Choukeni`** — UI, recorder, drafts, launcher, plan docs.
- **Owner = `@medamineessid`** — wrote every change below (AI-assisted). The owner cannot review it.

## Rules for this review round

1. **Why the log lines stay blank.** `docs/ai_engineering_log.md` is append-only (prefix mode), so
   the `- Human review:` line of an already-committed entry cannot be filled later. The review
   result is recorded here and in your verdict comment, not by editing the log.
2. **One verdict per item.** Read the commit and its tests on `pilot/integration`, then post one
   comment on PR #112 with: item id, verdict (`APPROVE`, `REQUEST CHANGES`, or `ESCALATE`), what
   you checked, and what you could not check. Use `docs/REVIEW_PROMPT.md` for the short form.
3. **What counts as a finding.** A defect, a safety problem, a claim the code or tests do not
   support, or a missing check. Style comments are not blocking.
4. **You are the independent reviewer.** You did not author these changes, so you may review
   them. Review the owner's change, not your own earlier stack.
5. **A verdict is not a gate record.** No gate row moves and no evidence level changes from this
   review. Do not edit `docs/STATE.md`, `docs_recovery/EVIDENCE.md`, `HANDOFF.md` or the log.
6. **Timebox.** Each item is about 15–20 minutes. Read the diff, run the named tests only.
7. **Blocking safety item first.** Items tagged **safety** (R3 for User 2, R4 for User 3) come
   before the rest.

## User 2 (`@AzerNaouai`) — 8 items

| Id | Work (brief, commit) | What to check | Commands |
| --- | --- | --- | --- |
| R1 | TASK-030, `e6879b3` | `controller/editor.py`: a kind change re-derives `safety` with `classify_safety`; a target-only edit keeps the stored class. No second classifier. | `pytest -q tests/test_controller_editor.py tests/test_editor_inspector.py` |
| R2 | TASK-034 (controller part), `86c5399` | `controller/service.py::desktop_smart_replay_step`: the 5 s `ELEMENT_PRESENT` wait is bounded, applies only to a descriptor step with no wait budget, and does not hide a failure. | `pytest -q tests/test_desktop_controller.py` |
| R3 | **safety** — TASK-035 (engine part), `ce86190` / `61ad55f` | `engine/desktop.py`, `engine/workflow.py`, `engine/replay.py`, `controller/service.py`: confirmation is stored on `DesktopApproval` only and only for named `DESTRUCTIVE` ids; an unconfirmed destructive step still refuses; pacing applies only in `run_desktop_approved`, defaults to `0.0` in the engine, and never after cancel or the last step. | `pytest -q tests/test_workflow.py tests/test_desktop_controller.py tests/test_recording_flow.py` |
| R4 | TASK-036, `e82d986` | `scripts/verify.ps1` + `tests/test_ci.py`: the append-only check stays in strict `prefix` mode; the base is the PR merge base, the prior push head, or the newest local merge base. No exception mode returns. | `pytest -q tests/test_ci.py` |
| R5 | TASK-038, `51a0371` | `scripts/scan_defect_patterns.py`, `docs/defect-analysis.md`, `tests/test_defect_scan.py`: read-only, stdlib only, no network, rules match the documented causes, false hits from its own test file are excluded. | `pytest -q tests/test_defect_scan.py` |
| R6 | TASK-039, `d54c2f7` | `docs_recovery/GATE_FREEZE.md`, both plans, `docs/RUN_SHEET_G2.md`, `tests/test_gate_freeze_docs.py`: every active page names one head; a plan that names another head fails the suite; the superseded text is marked as history. | `pytest -q tests/test_gate_freeze_docs.py` |
| R7 | TASK-040 (docs part), `273bc16` | Re-freeze at `ad54891` and triage decisions in `GATE_FREEZE.md`, `docs/defect-analysis.md`, `EVIDENCE.md`, `D4_RELEASE_DECISION.md`: each stated reason matches a real commit; no gate row moved; mypy/mutmut stay deferred with a reason. | read the diff; `pytest -q tests/test_gate_freeze_docs.py` |
| R8 | QA stack owner fixes, `c8678fc` / `2ba6108` | `tests/qa_helpers.py` and the #136 test change: the S5863 bug and the duplicated fixture are closed without weakening any test. You review the owner's fix to your stack, not your own work. | `pytest -q tests/qa_helpers.py tests/test_*qa*.py` (or the QA profile in `qa/`) |

## User 3 (`@Hedi-Choukeni`) — 7 items

| Id | Work (brief, commit) | What to check | Commands |
| --- | --- | --- | --- |
| R1 | TASK-032, `dc29469` | `ai/provider.py`, `ai/analyze_recording.py`, `integrations/uia_targeting.py`: the noise filter applies to local and cloud drafts; the `local_replayable > cloud_replayable` override is gone; the en-dash title split does not weaken matching. | `pytest -q tests/test_recording_provider.py tests/test_analyze_recording.py tests/test_windows_desktop.py` |
| R2 | TASK-033, `e85e5da` | `controller/recording.py` clears `_stopping` in `finally`; `Once.cmd` starts `pythonw.exe app.py` and prints a clear message when `.venv` is missing; `run-shell.bat` only delegates. | `pytest -q tests/test_recording_service.py tests/test_shell.py tests/test_launcher.py` |
| R3 | TASK-034 (provider part), `86c5399` | `ai/provider.py`: adjacent `TEXT_INPUT` chunks merge only on the same control and application, keep the first title and the joined text; non-adjacent chunks do not merge. | `pytest -q tests/test_recording_provider.py` |
| R4 | **safety** — TASK-035 (UI part), `ce86190` | `ui/components/approval_panel.py`, `ui/pages/editor.py`, `ui/pages/repair.py`, `ui/pages/my_automations.py`, `ui/shell.py`, `ui/strings.py`: the destructive checkbox is unchecked by default and blocks Approve/Retry until ticked; approval details use plain words, not kind names; the failed banner names the step; the editor fits at 960×600 with no horizontal scroll. | `pytest -q tests/test_b2_approval_panel.py tests/test_editor_page.py tests/test_editor_page.py tests/test_shell.py tests/test_my_automations_page.py` |
| R5 | TASK-037, `9c62d49` | `ui/main_window.py`, `ui/review_view.py`, `ui/verifier_dialog.py`: no non-startup `QMessageBox` remains; confirmations use the tokenised `ConfirmDialog` with Cancel as the default; errors show inline text; startup handling in `app.py` is unchanged. | `pytest -q tests/test_legacy_delete.py tests/test_review_ui.py tests/test_confirm_dialog.py` |
| R6 | TASK-040 (UI part), `c87bdf4` | `ui/pages/activity.py`, `ui/pages/home.py`, `ui/pages/my_automations.py`, `ui/shell.py`: the 7 comparisons read `WorkflowStatus`/`StepStatus` values; visible text did not change. | `pytest -q tests/test_activity_page.py tests/test_b4_status_labels.py tests/test_editor_page.py tests/test_shell.py tests/test_my_automations_page.py tests/test_defect_scan.py` |
| R7 | TASK-041, `afce981` | `docs_recovery/BALANCE_PLAN_2026-12-26.md`, `USER2_TASKS.md`, `USER3_TASKS.md`, `GATE_FREEZE.md`: the lane tables match the task files; the G3 re-run decision matches the changed repair path; no gate row moved; the freeze stays `ad54891`. | read the diff; `pytest -q tests/test_gate_freeze_docs.py tests/test_team_plan_docs.py` |

## Standing cross-review policy — from 2026-12-28, until the owner says stop

The owner set this standing rule on 2026-12-28 (brief `tasks/TASK-043.md`). It builds on the
2026-12-26 peer review and applies to all later work.

- **Both users review each other's work for everything they do, not only the items in this
  queue.** Every PR, commit, branch, task brief, doc change, gate record and review verdict
  that User 2 (`@AzerNaouai`) produces gets a verdict from User 3 (`@Hedi-Choukeni`). Every
  such item that User 3 produces gets a verdict from User 2. The author never reviews their own
  work.
- **One verdict per item.** Post one comment on the PR (or on PR #112 when the item is a commit
  or a record) using `docs/REVIEW_PROMPT.md`: item or commit, verdict (`APPROVE`,
  `REQUEST CHANGES`, or `ESCALATE`), what you checked, and what you could not check.
- **Within one working day.** Post the verdict no later than the next working day after the
  item is pushed or posted. A review with no verdict blocks the merge.
- **The owner's queue items keep the split below** (User 2: 8 items; User 3: 7 items).
  Owner-authored work still needs one named reviewer per item.
- **This is not a gate record.** A cross-review verdict moves no gate row and changes no
  evidence level. G2 stays with User 2 and the G3 re-run stays with User 3.
- **End condition.** The policy continues until the owner says stop in writing in this file or
  `docs_recovery/HANDOFF.md`.

### Current cross-review items (2026-12-26, still open)

- **User 2 (`@AzerNaouai`) reviews PR #154** (User 3's history grouping: `ui/pages/activity.py`,
  `ui/components/formatting.py`, `tests/test_activity_page.py`, the six captures under
  `shots/u3-history/`, and the `tasks/TASK-039.md` path collision). User 2 owns the history data
  shapes and storage. Post one verdict comment on PR #154 per `docs/REVIEW_PROMPT.md`.
- **User 3 (`@Hedi-Choukeni`) reviews `c87bdf4`** (owner's 4-file status-enum fix in
  `ui/pages/activity.py`, `home.py`, `my_automations.py`, `ui/shell.py`). User 3 owns the UI.
  Post one verdict comment on PR #112 per `docs/REVIEW_PROMPT.md`. This is also queue item R6
  for User 3; count it once.

## Increased daily load (owner decision 2026-12-28)

The release deadline is near. Each collaborator raises their daily target until the owner says
otherwise. The target is a minimum, not a cap.

| Person | Daily minimum |
| --- | --- |
| User 2 (`@AzerNaouai`) | (1) Two verdict comments on the owner's queue items (safety item first) until the 8 items are done. (2) One cross-review verdict on any new User 3 work pushed that day. (3) Advance the G2 run and the issue #143 data from your PC. (4) Daily line (done / next / blocker) on PR #112 by 18:00. |
| User 3 (`@Hedi-Choukeni`) | (1) Two verdict comments on the owner's queue items (safety item first) until the 7 items are done. (2) One cross-review verdict on any new User 2 work pushed that day. (3) Advance the G3 re-run and the issue #143 clean-PC check. (4) Daily line (done / next / blocker) on PR #112 by 18:00. |

A missed daily minimum is a blocker: say so in the daily line. The higher load does not change
the safety rules, the gate rules or the freeze (`ad54891`).

## Coding agent notice (2026-12-28)

Coding agents that work for User 2 or User 3 must read this file before they start a session.
The load is higher than before because the release deadline is near.

- Before work: check which owner-queue items for your user have no verdict yet, and which work
the other user pushed since the last verdict.
- A session is not done until it has: paid steps toward the owner's queue for your user; drafted
  the cross-review verdict due to the other user; and posted the daily line on PR #112.
- Never write a review verdict for your own user's work. Only draft the review of the other
  user's work.
- The daily line is due by 18:00 on PR #112; a missed daily minimum is a blocker.

## What is not in this round

- Collaborator PRs #145, #146 and #154 already have their own review path (owner code-owner
  review; PR #154 also gets User 2's peer review).
- Pure status and log entries (handover plan 2026-12-18, README refresh, issue closures) have no
  separate review item; they are covered by the gate-head and plan items above.
- Earlier entries in `docs/ai_engineering_log.md` keep their blank `- Human review:` line by the
  append-only rule.

## Record (owner fills from the verdict comments)

| Item | Reviewer | Verdict comment | Recorded |
| --- | --- | --- | --- |
| User 2 R1–R8 | `@AzerNaouai` | not posted | no |
| User 3 R1–R7 | `@Hedi-Choukeni` | not posted | no |
| Peer review PR #154 (User 3's PR) | `@AzerNaouai` | not posted | no |
| Peer review `c87bdf4` (User 3 R6) | `@Hedi-Choukeni` | not posted | no |
| Standing cross-review: every new User 3 item | `@AzerNaouai` | ongoing — none posted yet | no |
| Standing cross-review: every new User 2 item | `@Hedi-Choukeni` | ongoing — none posted yet | no |

Status: no review verdict posted yet. This file is updated only by the owner after a reviewer
posts a verdict.
