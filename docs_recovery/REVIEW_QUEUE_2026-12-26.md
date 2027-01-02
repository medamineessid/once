# Human review queue — 2026-12-26

Status: current · Last verified: 2026-12-29 (major vs routine owner attention rule added) · Owner: User 1 (`@medamineessid`)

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

## Delegation and fixed owner window — from 2026-12-28, until the owner says stop

The owner wrote more than 92% of the project so far and participation is graded. From
2026-12-28 the owner stops writing product code and normal docs, and keeps the gate role:
reading records, moving gate rows, approving merges into `pilot/integration`, deciding the
release. Brief: `tasks/TASK-044.md`. This policy runs until the owner says stop in writing in
this file or in `docs_recovery/HANDOFF.md`.

**The two users decide alone (no owner answer needed):**

- The order of their own lane work; branches (`pilot/u2-*`, `pilot/u3-*`) and PRs.
- Their own task briefs under `tasks/` with a new TASK id.
- The gate runs (G2 for User 2, G3 re-run for User 3) and the gate records.
- Cross-review verdicts and owner-queue verdicts (standing rule above).
- One fix round when a gate fails, if the fix is in their own lane.
- Docs in their own lane: task briefs, daily lines, verdict comments, gate records.

**Stays with the owner (waits for the window):**

- Moving a gate row or calling a gate Passed or Failed.
- Editing `docs/STATE.md`, `docs_recovery/EVIDENCE.md`, `docs_recovery/GATE_FREEZE.md`, or the
  gate table in `docs_recovery/HANDOFF.md`.
- Approving and merging into `pilot/integration` (CODEOWNERS) and merging to `main`; deciding
  the release.
- Changing the frozen code head or the rules in `AGENTS.md`.
- Naming a new deadline, ending this policy, or changing the daily minimum.

**Fixed owner window:** one 60-minute window each working day at 17:00, on the same clock as
the 18:00 daily line. In the window the owner reads PR #112 and the open PRs, reads new gate
records, answers ESCALATE verdicts and blockers, moves gate rows from read records, and merges
or asks for changes. Outside the window the owner is not expected to answer; work does not wait
for the owner unless it is on the owner-only list. An ESCALATE verdict or a blocker that needs
the owner waits at most until the next window: post it on PR #112 before the window and state
it in the daily line. The owner may answer outside the window when present, but no work depends
on that.

**Guardrails:**

- **Gates first.** Do not push new code to `pilot/integration` while a gate run is in flight.
  A moved head voids the run. Finish the G2 and G3 re-run records on `ad54891` before any new
  code merge.
- **Independence.** The author of a fix never runs or reviews the gate that tests it. User 2
  runs G2; User 3 runs the G3 re-run. If one user fixes a failed gate, the other user runs
  that gate. A fix in the other lane goes to the other user; if neither can do it, it waits
  for the owner window.
- **One fix round per gate.** A second failure stops the gate and waits for the owner window.
- Small PRs on topic branches; cross-review verdict first, then the owner code-owner review at
  the window. No admin merge, no force-push, no `--fake` gate evidence, no gate row written by
  a runner or reviewer.
- **Cross-review does not give write access to owner-only paths.** `pr-guards` still blocks a
  PR that edits `engine/`, `integrations/`, `recorder/`, `storage/`, `controller/`, `.github/`,
  `tasks/`, `tests/`, `ui/`, `docs/ai_engineering_log.md`, `docs/STATE.md`, `docs/PLAN.md`,
  `AGENTS.md` or `scripts/verify.ps1` until the owner reviews and approves it at the window
  (`.github/CODEOWNERS`). A PR to `main` is a release: the owner decides it. The other user's
  cross-review verdict does not replace the owner approval or the gate.

## Major vs routine — owner attention rule (owner decision 2026-12-29)

The owner said on 2026-12-29: "I'm not giving my ownership, but unless it's pretty major I
don't want to bother with it." Ownership is unchanged: `.github/CODEOWNERS`, the `main`
protection (code-owner review and the `CI` check), the gate rows, the release decision and
the rules in `AGENTS.md` stay with the owner. Only a **major** item comes to the owner
window. The two users close **routine** work without the owner. Brief: `tasks/TASK-045.md`.
This rule runs until the owner says stop in writing in this file or in
`docs_recovery/HANDOFF.md`.

**Major — waits for the owner window (17:00):**

- Any PR with base `main`: the release. Only the owner merges to `main`, and only from
  `pilot/integration`. Another branch is not a release path.
- Product code: `engine/`, `integrations/`, `recorder/`, `storage/`, `controller/`, `ui/`,
  `ai/`, `app.py`. The approval gate, safety classes, step kinds and the one execution path
  are never routine.
- Guards, CI and dependencies: `.github/` (workflows, `CODEOWNERS`, template),
  `scripts/verify.ps1`, `scripts/check_pr_guards.py`, `scripts/check_log_append_only.py`,
  `requirements*.txt`, `pyproject.toml`, `setup.cfg`.
- Rules and gate state: `AGENTS.md`, `docs/RUN_SHEET_G2.md`, `docs/RUN_SHEET_G3.md`,
  `docs/RUN_SHEET_G4.md`, `docs_recovery/EVIDENCE.md`, `docs_recovery/GATE_FREEZE.md`, the
  gate table in `docs_recovery/HANDOFF.md`, a gate row, a gate call.
- The deadline, the daily minimum, the owner window, this rule, or ending the policy.

A PR that touches one major path is major as a whole. The other user still posts the
cross-review verdict first, covering the whole diff; the owner reads only the major files.

**Routine — no owner step, closed by the two users:**

- A new task brief under `tasks/` with a new TASK id (the brief lists `tasks/TASK-0NN.md`
  itself under "Files allowed").
- `qa/` and `tests/` (tests, helpers, the QA framework), test fixtures, and app-window
  captures under `shots/` (each under 300 KB).
- Routine docs: `docs_recovery/HANDOFF.md` (not the gate table), `RESUME.md`,
  `DAILY_LOG.md`, `USER2_TASKS.md`, `USER3_TASKS.md`, `BALANCE_PLAN_2026-12-26.md`,
  gate-record text and `docs/evidence/` added with a gate record, and sync lines in
  `docs/STATE.md` and `docs/PLAN.md` that record a change already decided (no new
  capability claim, no gate row move, limits unchanged).
- An append to `docs/ai_engineering_log.md` (append only; never edit an old line; the
  append-only check in `verify.ps1` still runs on every PR) and `.gitignore` entries for
  build output.

**How a routine item is closed:** the other user posts one cross-review `APPROVE` verdict
per `docs/REVIEW_PROMPT.md`; `CI` and `pr-guards` pass; the PR touches no major path; then
the author or the reviewer merges it into `pilot/integration` with a normal merge (no admin
override, no force-push, never `main`) and writes the merge hash in the daily line on PR
#112. If an item is hard to classify, treat it as major and post it for the window.

**Guard change:** `scripts/check_pr_guards.py` no longer lists `docs/ai_engineering_log.md`
as owner-only, so a routine log append can pass inside a brief. `.github/CODEOWNERS` is
unchanged.

**PR #156 ruling (2026-12-29):** `feat(qa): publish evidence-based QA framework to main`
is major as it stands: its base is `main` (a release decision) and it changes
`.github/workflows/tests.yml`. Its routine part (`qa/`, `tests/`, `docs_recovery/`,
`docs/STATE.md`, `docs/PLAN.md`, `.gitignore`, `tasks/TASK-028.md`, the log append) can go
to `pilot/integration` from a branch based on `pilot/integration` and be closed under this
rule after User 3's cross-review. The 22-line CI change stays a small major PR for the
owner window, after the QA files are on `pilot/integration`. The release to `main` stays
with the owner and comes from `pilot/integration`.

**Outcome (2026-12-29):** PR #156 is **closed without a merge**. A file comparison with
`pilot/integration` showed 19 of the 21 QA and test files are byte-identical,
`qa/evidence.py` already has the credential redaction, `qa/profiles.py` differs only by
`tests/test_repair.py` (pilot-only), and `qa/quality_gates.py` differs only by the floors
lowered to `main`'s baseline; `.github/workflows/tests.yml` on `pilot/integration` already
runs the QA profiles. No split is needed. The release to `main` comes from
`pilot/integration` and stays with the owner. Comment:
https://github.com/medamineessid/once/pull/156#issuecomment-8193895894

## Document-every-step rule (owner decision 2026-12-29, TASK-047)

The owner said on 2026-12-29: "make it a rule for everyone every single step
should be well documented even the issues". This applies to the owner, User 2,
User 3 and every coding agent. Brief: `tasks/TASK-047.md`.

- **Every step is written down in the same session:** what was done, why, the
  exact command or action, the real result, and the next step.
- **What counts as a step:** planning, edits, test runs, failed attempts,
  decisions, reviews, gate runs, PRs and merges.
- **Issues count:** every GitHub issue opened, commented on, labeled or closed
  states the reason, the evidence (output, commit hash, link) and the next step
  in the issue itself and in the repo record (`DAILY_LOG.md` or `HANDOFF.md`).
- **An undocumented step is not finished.** Report a blocker and the question
  in writing; do not leave silent work. Append-only files keep their old lines.
- **Incomplete work:** a PR, brief or verdict without this record is not
  complete; the reviewer asks for the missing record before the verdict.

## Coding agent notice (2026-12-28)

Coding agents that work for User 2 or User 3 must read this file before they start a session.
The load is higher than before because the release deadline is near.

- Before work: check which owner-queue items for your user have no verdict yet, and which work
  the other user pushed since the last verdict.
- A session is not done until it has: paid steps toward the owner's queue for your user; drafted
  the cross-review verdict due to the other user; and posted the daily line on PR #112.
- Never write a review verdict for your own user's work. Only draft the review of the other
  user's work.
- You do not need the owner to start: briefs, branches, PRs, gate runs and verdicts in your
  lane are yours to decide (TASK-044). The owner-only list and the 17:00 owner window are in
  the "Delegation and fixed owner window" section above. Do not wait for the owner unless your
  item is on the owner-only list.
- The daily line is due by 18:00 on PR #112; a missed daily minimum is a blocker.
- Routine work needs no owner step: one cross-review `APPROVE` from the other user plus
green `CI` and `pr-guards` is enough to merge into `pilot/integration` (never `main`).
Major items wait for the owner window. The major list is in the "Major vs routine" section
above.
- **Document every step, including issues (2026-12-29, TASK-047):** every action,
  command, result, failed attempt, decision, review, gate run, PR and merge goes
  into the repo record in the same session. Every GitHub issue you open, comment
  on or close carries the reason, the evidence and the next step. An
  undocumented step is not finished.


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
| User 3 R1–R7 | `@Hedi-Choukeni` | 7 verdict comments, all `APPROVE`, 2026-12-26: R4 `8094223148`, R1 `8094224127`, R2 `8094225320`, R3 `8094226348`, R5 `8094227419`, R6 `8094228329`, R7 `8094229425` | yes |
| Peer review PR #154 (User 3's PR) | `@AzerNaouai` | not posted (owner code-owner review `APPROVE` posted 2026-12-29 on `18a50ee`; merge still waits for this peer review) | no |
| Peer review `c87bdf4` (User 3 R6) | `@Hedi-Choukeni` | posted — User 3 R6 verdict `8094228329` | yes |
| Standing cross-review: every new User 3 item | `@AzerNaouai` | PR #154 peer review not posted; PR #155 awaits review | no |
| Standing cross-review: every new User 2 item | `@Hedi-Choukeni` | PR #156 cross-review `APPROVE` with the condition that PR #156 must not merge to `main`, 2026-12-29 `8193993316` (PR later closed as redundant) | yes |

Status: the owner filled this table on 2026-12-29 from the posted comments. User 3 R1–R7 are
recorded; User 2 R1–R8 are still not posted. This file is updated only by the owner after a
reviewer posts a verdict.
