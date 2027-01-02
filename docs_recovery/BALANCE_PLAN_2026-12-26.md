# Balanced remaining lanes — 2026-12-26

Status: current plan · Last verified: 2026-12-28 (standing cross-review and higher daily load; delegation and fixed owner window added) · Owner: User 1 (`@medamineessid`)

Frozen code head: `ad54891` (`docs_recovery/GATE_FREEZE.md`). No gate row moves without a
read record from an independent runner. No `--fake` output is evidence. The task brief is
`tasks/TASK-041.md`.

## Why the split changed

Before this plan the remaining work was equal in count but not in difficulty:

- User 2 had the only open gate (G2) and the only open blocker (issue #143, on User 2's PC).
- User 3 had G3 passed on `421070b`, PR #154 open, and an undecided G3 re-run. If the re-run
  was not required, User 3's lane had no open gate work while User 2 carried G2 alone.

## Decisions

1. **A G3 re-run on `ad54891` is required before a release from this head, and it belongs to
   User 3.** Reason: after the 2026-12-22 G3 pass on `421070b`, the frozen head changed the
   repair approval path (`ce86190`/`61ad55f`: destructive-step confirmation in
   `ui/pages/repair.py`, `ui/components/approval_panel.py`, `ui/pages/editor.py`, step pacing
   and the failed-step name), the modal dialogs (`9c62d49`) and the UI status comparisons
   (`c87bdf4`). G3's central step is "save, approve, retry" through the repair panel, so the
   `421070b` record does not cover the changed panel and approval flow. All of those changes
   are owner-authored, and User 3 did not author the repair panel or the retry backend, so the
   independence basis of the 2026-12-22 record still holds. G3 stays **Passed 2026-12-22 on
   `421070b` only**; the owner reads the re-run record and records it in `EVIDENCE.md` like any
   other record, and only then moves the row.
2. **User 3 does the issue #143 start-path cross-check on a clean Windows PC.** Reason: only
   User 2 can post the exit code and `once.log` tail from User 2's PC. A start check on a second
   clean PC from `ad54891` tells "User 2's machine" from "the head". It is not gate evidence and
   does not call G2.
3. **Peer reviews go both ways.**
   - User 2 reviews PR #154 (User 3's history grouping: `ui/pages/activity.py`,
     `ui/components/formatting.py`, `tests/test_activity_page.py`, the six captures under
     `shots/u3-history/`, and the `tasks/TASK-039.md` path collision). User 2 owns the history
     data shapes and storage.
   - User 3 reviews `c87bdf4` (owner's 4-file status-enum fix in the UI). User 3 owns the UI.
   - Each posts one verdict per `docs/REVIEW_PROMPT.md`: APPROVE, REQUEST CHANGES, or ESCALATE.
     A peer review is not a gate record.
4. **G2 stays with User 2.** User 2 is the only eligible runner for G2 (User 3 authored recorder
   and draft code in the recorded path), so G2 is not moved.
5. **G5 sessions stay two participants each, after the owner reads a G2 record.** User 2
   recruits P1–P2; User 3 recruits P3–P4. Existing rule: run 35-minute sessions on a flow the
   observer did not write (if the flow includes your code, the other collaborator observes). The
   pack `docs_recovery/G5_DECISION_PACK.md` is unchanged.
6. **PR #154 stays open until User 2's peer review and the owner code-owner review.** The owner
   merges.
7. **Human review of the owner's work since 2026-12-17 is assigned in
   `docs_recovery/REVIEW_QUEUE_2026-12-26.md`.** User 2 takes 8 items (engine, safety/approval
   gate, controller, QA/CI, defect scan, gate-head docs, QA-stack owner fixes); User 3 takes 7
   items (recorder/drafts, recording service and launcher, UI confirmation checkboxes, modal
   cleanup, status enums, balance-plan docs). One verdict comment per item on PR #112; a
   verdict is not a gate record. The log's `Human review:` lines stay blank because the log is
   append-only.
8. **Unchanged:** frozen head `ad54891`; no gate row moves; PR #112 stays open (release DEFER);
   G4 stays withdrawn; no admin merge; no `--fake` evidence; G3's 2026-12-22 pass stays on
   `421070b` only.
9. **Standing cross-review and increased daily load (owner decision 2026-12-28; brief
   `tasks/TASK-043.md`).** The peer-review rule is not one round. Until the owner says stop,
   User 2 and User 3 review each other's work for **everything** they do: every PR, commit,
   brief, doc change, gate record and review verdict. One verdict per item per
   `docs/REVIEW_PROMPT.md` (APPROVE / REQUEST CHANGES / ESCALATE), posted within one working
   day on the PR or on PR #112. The author never reviews their own work. To meet the release
   deadline, both raise their daily target: two owner-queue verdicts per working day (safety
   item first) until the queue is done, one cross-review verdict on the other user's new work,
   one step on the lane gate/blocker, and the daily line on PR #112 by 18:00. A missed daily
   minimum is a blocker. Details and the coding-agent notice are in
   `docs_recovery/REVIEW_QUEUE_2026-12-26.md`. A cross-review verdict is not a gate record.
10. **Delegation and fixed owner window (owner decision 2026-12-28; brief `tasks/TASK-044.md`).**
    The owner wrote more than 92% of the project so far and participation is graded. The owner
    stops writing product code and normal docs and keeps the gate role (reads records, moves
    gate rows, approves merges into `pilot/integration`, decides the release). User 2 and User 3
    decide alone: order of work, branches, their own task briefs, gate runs and verdicts, one
    fix round if the fix is in their lane. Owner-only and the one 60-minute owner window each
    working day at 17:00 (same clock as the 18:00 daily line): `REVIEW_QUEUE_2026-12-26.md`.
    Guardrails: gates first (no new code push to `pilot/integration` while a gate run is in
    flight); the fix author never runs or reviews that gate; one fix round per gate; a second
    failure waits for the owner window.

## The two lanes (roughly equal weight)

| Work | User 2 (`@AzerNaouai`) | User 3 (`@Hedi-Choukeni`) |
| --- | --- | --- |
| Real-desktop gate | G2 on `ad54891` (`docs/RUN_SHEET_G2.md`, `tasks/TASK-025.md`) — critical path | G3 **re-run** on `ad54891` (`docs/RUN_SHEET_G3.md`, `tasks/TASK-026.md`) — required before release |
| Start blocker (#143) | Own PC: post exit code + `once.log` tail; use the G2 sheet start check | Clean-PC start check from `ad54891`; post exit code + log tail |
| Code work | Peer review of PR #154 | Rebase PR #154, remove the `tasks/TASK-039.md` collision, answer the review |
| Peer review | PR #154 | `c87bdf4` (status enums in the UI) |
| Human review of owner work | 8 items (`REVIEW_QUEUE_2026-12-26.md`) | 7 items (R6 is the `c87bdf4` review) |
| Standing cross-review (2026-12-28) | every new item User 3 produces | every new item User 2 produces |
| Daily minimum (2026-12-28) | 2 queue verdicts + 1 cross-review verdict + 1 G2/#143 step + daily line on PR #112 by 18:00 | 2 queue verdicts + 1 cross-review verdict + 1 G3/#143 step + daily line on PR #112 by 18:00 |
| G5 | Recruit P1–P2; sessions after the G2 record is read | Recruit P3–P4; sessions after the G2 record is read |

Each lane has one real-desktop gate run, one #143 item, one review of the other's work, the
human review of the owner's recent work (8 items for User 2, 7 for User 3, one of them shared:
`c87bdf4`), and two G5 participant rows. User 2 has the critical path; User 3 has one completed
gate on the older head and the 1,100-line PR #154. Neither lane is given a gate run its runner
is not eligible for.

## Order of work

1. **Now:** User 2 starts G2 on `ad54891` and posts the #143 exit code + log tail if the start
   check fails; User 3 does the #143 clean-PC start check, rebases PR #154 and removes the
   `TASK-039.md` collision.
2. **Next:** User 3 posts the G3 re-run record on PR #112; User 3 posts the `c87bdf4` review
   verdict; User 2 posts the PR #154 review verdict.
3. **After the G2 record is read:** G5 sessions start; the owner reads the G3 re-run record and
   records it.
4. **Then:** the owner decides PR #112 and G5 from the read records.

## Failure paths

- **G2 fails:** User 2 records the exact message and stops. The one fix round goes to User 3
  when the fix is in User 3's lane; otherwise it waits for the owner window. The fix author
  does not run the gate; User 3 is not eligible for G2, so User 2 re-runs the fix. A second
  failure stops G2 and waits for the owner window.
- **G3 re-run fails:** User 3 records the exact message and stops. The one fix round goes to
  User 2 when the fix is in User 2's lane; otherwise it waits for the owner window. User 3
  re-runs. A second failure stops the re-run; G3 stays Passed on `421070b` only and the gap is
  written in the release decision.
- **#143 check fails on the clean PC too:** the start path is a head defect, not User 2's PC.
  The other user takes the fix if it is in their lane; otherwise it waits for the owner window.
  The freeze does not move until the fix is on it and announced.
- **#143 check passes on the clean PC:** the problem is User 2's environment; User 2 uses the
  G2 sheet start check (clear `QT_QPA_PLATFORM`, interactive session, fresh `.venv-g2`).

## What makes it doable

- No new product code is needed for the plan itself.
- The gate sheets already exist and name `ad54891`; the reviewer posts the sheet template
  verbatim on PR #112.
- The reviews use `docs/REVIEW_PROMPT.md` and existing tests; they are short.
- The G5 pack is fixed and unchanged. The only G5 change is the order: sessions start after the
  owner reads a G2 record.
- The standing cross-review and the daily minimum target (decision 9) are documented in the
  queue, both task files, the handoff, the resume file and this plan; both coding agents have a
  read-first notice in their task file and `RESUME.md`, and both users were tagged on PR #112.
- The delegation and fixed owner window (decision 10) give the two users the same freedom
  without an owner answer: they start their lane work themselves and wait for the owner only
  for the owner-only list, at the 17:00 window each working day.
