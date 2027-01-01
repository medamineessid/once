# Pilot handoff — state and next actions

Status: current, 2027-01-01
Last verified: 2027-01-01 (2026-12-30 owner steps recorded: temporary merge rights on `main` to 2027-01-03, owner review of PR #157 `REQUEST CHANGES`, PR #154/#155 merged by User 2; G3 **Passed 2026-12-29** on `ad54891` from the 2026-12-26 re-run record; G5 observer answer 2026-12-29; major vs routine owner attention rule; standing cross-review policy and increased daily load; delegation and fixed owner window; balanced lanes) on `pilot/integration` (docs head `bbec926`; code head `ad54891`, last code commit `c87bdf4`; frozen code head `ad54891`; G4 withdrawn; G2 not called; G5 DEFER; release DEFER); run `git log -1 --oneline` for the head
Owner: User 1 (`@medamineessid`)
Use this file when picking the pilot up cold, or when another agent takes over. This is the live
handoff; update it in every meaningful PR/session (see "Update protocol").

## 2027-01-01 (User 3) — PR #157 cross-review, daily lines, routine PR #158, U3-11 session pack

- **PR #157 cross-review posted** (`8283075601`, https://github.com/medamineessid/once/pull/157#issuecomment-8283075601): `REQUEST CHANGES` for process/scope only on head `12dd136`, matching owner review `6567066524` — no A5 brief or `Task:` line, 4 owner-only paths, local `pr-guards` 5 failures; no product-code defect found (`19 passed` A5 tests, `30 passed` docs contracts, Ruff clean, 6-file regression identical on PR head and base `9db2ccd`). Short process nudge to `@AzerNaouai` on PR #157 (`8284124820`).
- **Daily lines on PR #112:** `8283087843` (14:22 UTC, done / next / blocker) and later update `8284253844` (15:22 UTC), per TASK-043 / TASK-047.
- **Routine PR #158** (`pilot/u3-pr157-review-log` → `pilot/integration`, head `5a3f9af`): appends to `docs_recovery/DAILY_LOG.md` and adds a 2027-01-01 status addendum to `docs_recovery/USER3_TASKS.md`; local `pr-guards` 0 failures under `Task: tasks/TASK-043.md`, doc/guard tests `49 passed`, append-only PASS, Ruff clean. On `e62629c` all checks were green (run `53152800076`); waits on User 2's cross-review `APPROVE` and CI on the latest docs head. Nudge `8284125763`; step evidence `8283156877`, `8283338785`, `8284165275`, `8284271390`.
- **U3-11 live-session pack prepared locally (outside the repo):** `/tmp/opencode/u3-11-live-session-checklist.md` and `/tmp/opencode/u3-11-evidence-template.md`, audited against `scripts/show_run_evidence.py` (`--runs`/`--data-dir`, no positional run id) and `ui/shell.py` (9 `ShellPages`). Unticked and unrun; **U3-11 remains `not verified`**; no gate row or evidence level moved.
- **Current blockers:** no new User 2 or owner activity since 2026-12-30T20:59Z / 22:17Z respectively. PR #112 release DEFER (no G2 record on `ad54891`); issue #143 open for User 2's half; G5 P3–P4 DEFER (owner ruling `8194756928`); `main` protection restore due 2027-01-03 (owner). No product code or gate row changed.


## 2026-12-30 — Temporary merge rights on `main`; owner review of PR #157; PR #154 and #155 merged

- **Temporary merge rights (owner decision, posted on PR #112, 2026-12-30 22:17Z, https://github.com/medamineessid/once/pull/112#issuecomment-8236374581):** `main` branch protection now has `required_approving_review_count: 0` and `require_code_owner_reviews: false` for 4 days, end **2027-01-03**. The required `CI` check and required conversation resolution still apply. `bypass_pull_request_allowances` returned HTTP 500 on this user-owned repo, so the review requirement was turned off instead. Restore on 2027-01-03 with `tmp/restore-main-review.sh` (original: `dismiss_stale_reviews: true`, `require_code_owner_reviews: true`, `require_last_push_approval: false`, `required_approving_review_count: 1`). Gate rows, `EVIDENCE.md`, `GATE_FREEZE.md`, the release decision, the cross-review rule and `pr-guards` are not changed.
- **PR #157 (`feat(browser): add Chrome tab-aware smart replay`, User 2, head `12dd136`):** owner code-owner review `REQUEST CHANGES` (2026-12-30 22:09Z, https://github.com/medamineessid/once/pull/157#pullrequestreview-6567066524), process only: missing `Task: tasks/TASK-0NN.md` line and brief, PR touches owner-only paths (`controller/service.py`, `engine/workflow.py`, `integrations/chrome_devtools.py`, `integrations/chrome_web_adapter.py`), User 3 cross-review still missing. Focused checks on the head: `pytest tests/test_a5_chrome_tabs.py tests/test_chrome_devtools.py -q` -> `42 passed in 3.48s`; Ruff check and format clean. Product code read passed (owner review body). Waits on User 2.
- **PR #154 and PR #155 merged by User 2 on 2026-12-30** (PR #154 `9aec6d7` at 20:59Z, PR #155 `bbec926` at 21:06Z) into `pilot/integration`.
- **Not changed:** frozen code head `ad54891`; G2 not called; G3 Passed 2026-12-29 on `ad54891`; G4 withdrawn; G5 DEFER; PR #112 open, release DEFER.

## 2027-01-01 — Owner agent: sync and record the 2026-12-30 steps

- **Instruction:** the owner said "do what u can and document every step" on 2027-01-01.
- **Sync:** `git pull --ff-only` moved `pilot/integration` from `9db2ccd` to `bbec926` (14 commits; PR #154 and PR #155 merges plus the PR #157 branch commits).
- **Missing record found:** the 2026-12-30 owner steps (merge-rights change, PR #157 review, PR #112 comment) were on GitHub but not in the repo docs, against the document-every-step rule. `docs/STATE.md`, `docs/PLAN.md` and `docs_recovery/RESUME.md` still said PR #154/#155 waited for review.
- **Action:** recorded the 2026-12-30 steps in `docs/STATE.md`, `docs/PLAN.md`, `docs_recovery/RESUME.md`, this file, `docs_recovery/DAILY_LOG.md` and `docs/ai_engineering_log.md`; added the 2027-01-03 restore reminder for `main` protection.
- **State check (2027-01-01):** PR #112 `OPEN`, `MERGEABLE`, `mergeStateStatus=CLEAN`, no reviews, release DEFER (G2 no record on `ad54891`); PR #157 `OPEN`, `CHANGES_REQUESTED`, `MERGEABLE`; issue #143 `OPEN`; no new comments since 2026-12-30T22:17Z; `main` protection still at the temporary values (restore due 2027-01-03). No product code changed; no gate row moved; no freeze moved; no merge; no new GitHub comment.

## 2026-12-29 — Document-every-step rule (TASK-047); PR #112 conflicts resolved

- **Document-every-step rule (owner decision 2026-12-29):** the owner said "make it a rule
  for everyone every single step should be well documented even the issues". The rule applies
  to the owner, User 2, User 3 and every coding agent: every step (planning, edit, test run,
  failed attempt, decision, review, gate run, PR, merge) is written down in the same session
  with what was done, why, the exact command or action, the real result and the next step;
  every GitHub issue opened, commented on, labeled or closed states the reason, the evidence
  and the next step in the issue and in the repo record. An undocumented step is not finished.
  Written in `AGENTS.md` (standing rule + working protocol step 5),
  `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (rule section + coding-agent notice),
  `docs_recovery/USER2_TASKS.md`, `USER3_TASKS.md`, `RESUME.md` and
  `docs/WORKING_AGREEMENT.md`. Brief: `tasks/TASK-047.md`.
- **PR #112 conflicts resolved (`0b4fc57`):** the release PR was `DIRTY` because `main`
  `b1bc1a0` (PR #151 README refresh) changed `README.md`, `docs/README.md` and
  `docs/ai_engineering_log.md` after the branch point. Merged `origin/main` into
  `pilot/integration`: kept `main`'s refreshed `README.md`; kept the pilot `docs/README.md`
  line and added `CONTRIBUTING.md` to the conventional root files; put `main`'s 2026-12-23
  log entry first and appended the pilot entries after it (prefix mode PASS against
  `origin/main`). Docs only; no product code; frozen code head stays `ad54891`. Release stays
  **DEFER**: G2 has no record and the owner approval on #112 is not posted. Owner said he
  bypasses peer review for #112; that is recorded on the PR comment.
- **Not changed:** G3 row (Passed 2026-12-29 on `ad54891`), G5 DEFER, G4 withdrawn, G2 not
  called.

- **PR #156 state correction (2026-12-29):** User 2 reported that PR #156 is "still open".
  Checked `gh pr view 156`: `state=CLOSED` since 17:25:57Z. `qa/` is not on `main` (GitHub
  contents API 404) but is on `pilot/integration` (10 `qa/` files, 11 `tests/test_qa_*.py`,
  `tests/qa_helpers.py`). Posted a state check on PR #156 (`8195820290`): reopening #156 is
  not the path; the QA framework reaches `main` only through release PR #112, which is
  `MERGEABLE` and still `DEFER` (G2 has no record; no owner approval review posted).

- **Owner delegation (2026-12-29):** the owner said "do what u see" after the release question. Decision: do not merge PR #112 to `main`. Release stays **DEFER** under `docs_recovery/D4_RELEASE_DECISION.md` because G2 has no record on `ad54891`; the owner bypass of peer review for #112 does not change the gate condition. Posted a status comment on PR #112 (`8195930678`) and a reminder on issue #143 (`8195931250`). No gate row moved; frozen code head stays `ad54891`.

## 2026-12-29 — G3 Passed on `ad54891`; G5 observer answer (owner call)

- **G3 re-run record read (owner call 2026-12-29):** User 3 posted the `docs/RUN_SHEET_G3.md`
  record on PR #112 on 2026-12-26 (comment `8094645958`) on frozen head `ad54891`. Record:
  baseline run `1da59fec` SUCCEEDED; renamed-target run `544289b1` FAILED (`Could not find the
  'once-g3-target' listitem in g3-ad54891-run. after 1 attempt(s).`); retry `94387490` SUCCEEDED
  with step 1 `SKIPPED` / `Not repeated: completed in an earlier run.` and
  `override_applied=step-2`; own-window and password refusals quoted; restart restore and
  stale-target refusal verified; `accept_repair.py --fake` PASS with `acceptance_claim: false`.
  All template fields complete; User 3 did not author the repair panel or the retry backend.
  **Owner decision: G3 Passed 2026-12-29 on `ad54891`.** The 2026-12-22 pass on `421070b`
  stays history. No other gate row moved.
- **G5 observer answer (owner):** User 3 asked on 2026-12-25 (`8068234493`) whether another
  eligible observer runs the P3–P4 sessions or which flow outside User 3's authorship User 3
  may observe. User 3 authored the recorder and recording flow a session uses, the owner
  authored the review/approval/run part, and User 2 authored engine/approval files; no team
  member is an eligible independent observer and the owner cannot self-clear. **Owner answer:
  User 3 cannot observe P3–P4 sessions; no sessions are scheduled; G5 stays Not called — DEFER
  (0 participants).** A session may run only under an observer who wrote no code in this
  repository, after the owner reads the record; pack `docs_recovery/G5_DECISION_PACK.md`.
- **Not changed:** frozen code head `ad54891`; G2 not called (no record; issue #143 open); G4
  withdrawn; PR #112 open and `DIRTY`; release DEFER.

## 2026-12-29 — Major vs routine: owner attention rule (TASK-045)

- **Owner decision (2026-12-29):** "I'm not giving my ownership, but unless it's pretty
  major I don't want to bother with it." Ownership is unchanged: `.github/CODEOWNERS`, the
  `main` protection (code-owner review and the `CI` check), the gate rows, the release
  decision and `AGENTS.md` stay with the owner.
- **Major (owner window at 17:00):** any PR with base `main`; product code (`engine/`,
  `integrations/`, `recorder/`, `storage/`, `controller/`, `ui/`, `ai/`, `app.py`); guards,
  CI and dependencies (`.github/`, `scripts/verify.ps1`, `scripts/check_pr_guards.py`,
  `scripts/check_log_append_only.py`, dependency files); rules and gate state (`AGENTS.md`,
  run sheets, `EVIDENCE.md`, `GATE_FREEZE.md`, the gate table, gate rows); the deadline,
  daily minimum, owner window and this rule. The cross-review verdict comes first; the
  owner reads only the major files.
- **Routine (no owner step):** new task briefs under `tasks/`; `qa/` and `tests/`; routine
  docs in `docs_recovery/`; sync lines in `docs/STATE.md` and `docs/PLAN.md`; an append to
  `docs/ai_engineering_log.md`; `.gitignore`. Closed by one cross-review `APPROVE` plus
  green `CI` and `pr-guards`, merged into `pilot/integration` by the author or the reviewer
  (normal merge, never `main`); the merge hash goes in the daily line.
- **Guard change:** `scripts/check_pr_guards.py` no longer lists `docs/ai_engineering_log.md`
  as owner-only; the append-only check in `scripts/verify.ps1` still refuses any edit to an
  old entry. `.github/CODEOWNERS` is unchanged. The frozen code head stays `ad54891`;
  `docs_recovery/GATE_FREEZE.md` records that the guard script and its test changed (no
  product code).
- **PR #156 ruling:** major as it stands (base `main`, `.github/workflows/tests.yml`). Ask
  User 2 to move the routine part to a PR against `pilot/integration` (User 3
  cross-reviews; closed under the routine rule) and keep the 22-line CI change as a small
  major PR for the owner window; the release to `main` stays with the owner and comes from
  `pilot/integration`.
- **PR #156 outcome (2026-12-29):** **closed without a merge**. A tree comparison with
  `pilot/integration` found 19 of the 21 QA and test files byte-identical;
  `qa/evidence.py` already has the credential redaction from `ac872a1`; `qa/profiles.py`
  differs only by `tests/test_repair.py` (pilot-only); `qa/quality_gates.py` differs only
  by the floors lowered to `main`'s baseline; `.github/workflows/tests.yml` on
  `pilot/integration` already runs the QA profiles. No split is needed; the release to
  `main` comes from `pilot/integration` and stays with the owner. Comment:
  https://github.com/medamineessid/once/pull/156#issuecomment-8193895894
- **Docs:** new `tasks/TASK-045.md`; `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (major vs
  routine section, PR #156 ruling, coding-agent notice), `USER2_TASKS.md`,
  `USER3_TASKS.md`, `RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`, `docs/COLLABORATOR.md`, `docs/WORKING_AGREEMENT.md`. No product code changed; no gate row moved.
- **Owner check (2026-12-29, TASK-045 follow-up):**
  - **PR #154 (`ui/`, head `18a50ee`)** — owner code-owner review **APPROVE** (review
    https://github.com/medamineessid/once/pull/154#pullrequestreview-6548951189): scope OK
    (three code/test files, `tasks/TASK-046.md`, six captures), no test deleted or weakened,
    `tests/test_activity_page.py` 17 passed, Ruff clean, `CI` pass, `pr-guards` pass, Sonar
    pass, six captures viewed. Not merged: User 2's peer review is still missing (0 peer
    reviews) and the gates-first rule holds new code merges until the G2 record on `ad54891`
    exists.
  - **G3 re-run record on `ad54891`** (User 3, 2026-12-26, comment `8094645958`) — read
    against `docs/RUN_SHEET_G3.md`: all template fields present, reviewer did not author the
    repair panel or the retry backend. Ready for the owner gate decision; no row moved.
  - **PR #112** release is `DIRTY`: conflicts in `README.md`, `docs/README.md` and
    `docs/ai_engineering_log.md` against `main` `b1bc1a0` (README refresh). Release stays
    **DEFER**.
  - **G5 observer question** (User 3, 2026-12-25, comment `8068234493`) — still open:
    whether another eligible observer runs the P3–P4 sessions, or which flow outside User 3's
    authorship User 3 may observe.
  - **Review-queue record table** filled from the posted comments: User 3 R1–R7 recorded (all
    `APPROVE`, 2026-12-26); User 2 R1–R8 still not posted; PR #156 cross-review by User 3
    posted (`8193993316`); PR #154 peer review and PR #155 cross-review still open with User 2.

## 2026-12-28 — Delegation and fixed owner window (TASK-044)

- **Owner decision (2026-12-28):** the owner wrote more than 92% of the project so far and
  participation is graded. The owner **stops writing product code and normal docs** and keeps the
  gate role. User 2 (`@AzerNaouai`) and User 3 (`@Hedi-Choukeni`) get more freedom, and the key
  rules stay the same.
- **The two users decide alone:** order of their own lane work; branches (`pilot/u2-*`,
  `pilot/u3-*`) and PRs; their own task briefs under `tasks/` with a new TASK id; gate runs (G2
  for User 2, G3 re-run for User 3) and gate records; cross-review and owner-queue verdicts; one
  fix round when a gate fails if the fix is in their lane; docs in their own lane.
- **Stays with the owner:** moving a gate row or calling a gate Passed or Failed; editing
  `docs/STATE.md`, `docs_recovery/EVIDENCE.md`, `docs_recovery/GATE_FREEZE.md` or the gate table
  in this file; approving and merging into `pilot/integration` (CODEOWNERS) and merging to
  `main`; deciding the release; changing the frozen head or `AGENTS.md`; naming a deadline,
  ending this policy or changing the daily minimum.
- **Fixed owner window:** one 60-minute window each working day at **17:00** (same clock as the
  18:00 daily line). In the window the owner reads PR #112 and the open PRs, reads new gate
  records, answers ESCALATE verdicts and blockers, moves gate rows from read records, and
  merges or asks for changes. Outside the window the owner is not expected to answer; work does
  not wait for the owner unless it is on the owner-only list. An ESCALATE verdict or a blocker
  waits at most until the next window: post it on PR #112 before the window and state it in the
  daily line.
- **Guardrails:** **gates first** (do not push new code to `pilot/integration` while a gate run
  is in flight; a moved head voids the run; finish the G2 and G3 re-run records on `ad54891`
  before any new code merge); **independence** (the author of a fix never runs or reviews that
  gate; if one user fixes a failed gate, the other user runs it; a fix in the other lane goes to
  the other user, else it waits for the owner window); **one fix round per gate**, a second
  failure waits for the owner window; small PRs with a cross-review verdict first, then the
  owner code-owner review at the window; no admin merge, no force-push, no `--fake` evidence.
  Cross-review does not give write access to owner-only paths: `pr-guards` still blocks those
  PRs (`.github/CODEOWNERS`) until the owner approves at the window; a PR to `main` is a
  release the owner decides. The policy runs until the owner says stop in writing in
  `docs_recovery/REVIEW_QUEUE_2026-12-26.md` or this file.
- **Docs:** `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (delegation section, coding-agent
  notice), `USER2_TASKS.md` and `USER3_TASKS.md` (top notice and item 8),
  `BALANCE_PLAN_2026-12-26.md` (decision 10, failure paths), `RESUME.md`, `docs/STATE.md`,
  `docs/PLAN.md`, `tasks/TASK-044.md`. A notice comment on PR #112 tags both users.
- **Unchanged:** frozen head `ad54891`; no gate row moved; G3 Passed 2026-12-22 on `421070b`
  only; G2 not called; G4 withdrawn; G5 DEFER; release DEFER; PR #112 open. No product code
  changed.

## 2026-12-28 — Standing cross-review and increased daily load (TASK-043)

- **Owner policy (2026-12-28):** User 2 (`@AzerNaouai`) and User 3 (`@Hedi-Choukeni`) review
  each other's work for **everything** they do, not only the 15 owner-queue items and the two
  initial peer reviews. Every PR, commit, brief, doc change, gate record and verdict by one
  user gets one verdict from the other (`docs/REVIEW_PROMPT.md`: APPROVE / REQUEST CHANGES /
  ESCALATE), posted within one working day on the PR or on PR #112. The author never reviews
  their own work. The policy runs until the owner says stop in writing in
  `docs_recovery/REVIEW_QUEUE_2026-12-26.md` or this file.
- **Increased daily load:** until the owner says otherwise, each collaborator's daily minimum
  is: two owner-queue verdicts per working day (safety item first) until the queue is done;
  one cross-review verdict on the other user's new work; one step on the lane gate or blocker
  (User 2: G2 and #143 own PC; User 3: G3 re-run and #143 clean PC); and the daily line on
  PR #112 by 18:00. A missed daily minimum is a blocker. A cross-review verdict is not a gate
  record.
- **Coding agents:** a read-first notice is at the top of `USER2_TASKS.md`, `USER3_TASKS.md`
  and `RESUME.md`; the same notice is posted on PR #112 and tags both users.
- **Docs:** `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (standing policy, daily load table,
  coding-agent notice, two standing rows in the record table), both task files (notice and item
  7), `BALANCE_PLAN_2026-12-26.md` (decision 9), `RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`,
  `tasks/TASK-043.md`.
- **Unchanged:** frozen head `ad54891`; no gate row moved; G3 Passed 2026-12-22 on `421070b`
  only; G2 not called; G4 withdrawn; G5 DEFER; release DEFER; PR #112 open. No product code
  changed.

## 2026-12-26 — Human review of the owner's recent work assigned to User 2 and User 3 (TASK-042)

- **Assignment:** every owner-authored change since the last review cycle (`docs/REVIEW_PR111.md`,
  2026-12-17) is listed with a named reviewer in `docs_recovery/REVIEW_QUEUE_2026-12-26.md`
  (brief `tasks/TASK-042.md`). User 2 (`@AzerNaouai`) takes 8 items (R1 TASK-030 editor safety
  class, R2 TASK-034 controller wait, R3 **safety** TASK-035 approval gate and pacing, R4
  TASK-036 CI log base, R5 TASK-038 defect scan, R6 TASK-039 G2 head docs, R7 TASK-040 re-freeze
  and triage, R8 QA-stack owner fixes). User 3 (`@Hedi-Choukeni`) takes 7 items (R1 TASK-032
  noise filter, R2 TASK-033 recording service and launcher, R3 TASK-034 typing-chunk merge, R4
  **safety** TASK-035 UI destructive checkboxes, R5 TASK-037 modal cleanup, R6 TASK-040 status
  enums, R7 TASK-041 balance-plan docs). R6 for User 3 is the same review as the `c87bdf4` peer
  review from TASK-041.
- **Why the blank log lines stay blank:** `docs/ai_engineering_log.md` is append-only (prefix
  mode), so a later edit of `- Human review:` fails the gate. The verdict comment on PR #112 is
  the record, and the owner fills the record table in the queue.
- **Independence:** the owner wrote all of these changes (AI-assisted); neither collaborator
  authored them, so both may review them. A verdict is not a gate record; no gate row moves.
- **GitHub:** review requested from User 2 on PR #154 and PR #112; queue posted on PR #112.

## 2026-12-26 — Balanced remaining lanes; G3 re-run on `ad54891` required before release (TASK-041)

- **Balance plan:** the remaining work was equal in count but uneven in difficulty — User 2 held the only open gate (G2) and the only open blocker (#143 on User 2's PC), while G3 was already passed. The new plan is `docs_recovery/BALANCE_PLAN_2026-12-26.md` (brief `tasks/TASK-041.md`); `USER2_TASKS.md` and `USER3_TASKS.md` carry the same lanes.
- **Decisions:** (1) a G3 re-run on `ad54891` is required before a release from this head and belongs to User 3, because the repair approval path changed after the 2026-12-22 pass on `421070b` (`ce86190`/`61ad55f` destructive-step confirmation in the repair/approval/editor panels, pacing, failed-step name; `9c62d49`; `c87bdf4`). G3 stays **Passed 2026-12-22** on `421070b` only; the owner reads the new record before any row moves. (2) User 3 does the #143 start-path check on a clean Windows PC from `ad54891` (not gate evidence) to separate User 2's machine from the head. (3) Peer reviews both ways: User 2 reviews PR #154 (history grouping), User 3 reviews `c87bdf4` (status enums in the UI). (4) G2 stays with User 2 (only eligible runner); G4 stays withdrawn; PR #112 stays open (release DEFER).
- **Lanes:** User 2 = G2 on `ad54891`, #143 start data from own PC, peer review of PR #154, G5 P1–P2. User 3 = G3 re-run on `ad54891`, #143 clean-PC start check, PR #154 rebase (remove the `tasks/TASK-039.md` collision), peer review of `c87bdf4`, G5 P3–P4. Each lane has one real-desktop gate run, one #143 item, one peer review and two G5 rows.
- **Checks:** guard tests, append-only checks and Ruff clean; no product code changed; no gate row moved; no freeze moved. Announced on PR #112.

## 2026-12-26 — G2 re-frozen at `ad54891`; statuses read the enums; scan triaged

- **Re-freeze (TASK-040):** the 2026-12-25 answer kept G2 on `421070b`, but that head cannot finish `docs/RUN_SHEET_G2.md`: `CLOSE_APPLICATION` is always refused there (no per-run confirmation before `ce86190`), a second recording does not start without a restart (`e85e5da`), and the launched-window wait/typing merge (`86c5399`) and noise filter (`dc29469`) are missing. Frozen head is now **`ad54891`** (`ad548918de213dd283a82813158cd58f937bcb20`, last code commit `c87bdf4`, after PR #152 `2978378` and PR #153 `943812a`). `6585635` and `421070b` worktrees are void. G3 stays **Passed 2026-12-22** on `421070b`; the repair panel changed after it, so a G3 re-run on `ad54891` is an owner release decision. No code follows the frozen head. Announced on PR #112.
- **Scan triage:** 7 `status-string-compare` hits fixed in `c87bdf4` (`ui/pages/activity.py`, `home.py`, `my_automations.py`, `ui/shell.py` now read `WorkflowStatus`/`StepStatus` values); 2 `bare-except-pass` hits accepted with reasons in `docs/defect-analysis.md` (display-only title fallback; intentional value-pattern fallback to keyboard typing). Scan now reports 2 accepted hits.
- **Decisions:** mypy/mutmut deferred (no gate blocked; baseline triage is separate; mutmut needs Linux; new dependency needs owner review); PR #112 stays open/DIRTY and release stays DEFER (no gate evidence yet).
- **Checks on `ad54891`:** full suite `1686 passed, 6 skipped`; four `accept_*.py --fake` `PASS` `acceptance_claim: false`; Ruff clean; policy probe `REFUSED`; consent probe `0 network calls / 1 network call`; `g1_review.py` exit 0; docs guard tests pass. No real desktop on this head; no gate called or moved.

## 2026-12-24 — Replay fix prepared for PR; stale docs fixed; 12 task issues closed

- Merged `origin/pilot/integration` `6ba87f4` into the fix branch (`5859e5c`); only `docs/ai_engineering_log.md` conflicted, resolved by keeping the incoming README entry first and appending the fix entries unchanged.
- Updated stale claims in `docs/gaps-and-risks.md` and `docs/known_limits.md`; closed issues #15–#19 and #20–#26 with evidence comments; left #33, #34, #41, #96 and #143 open.
- PR #152 merged to `pilot/integration` as `2978378` on 2026-12-24 (CI run `51566957515` 13m9s, SonarCloud and pr-guards passed; PR #152 URL /pull/152). First CI run `51564409503` failed only on the engineering-log gate (`origin/main` stopped being a prefix after the main-only README entry, PR #151); fixed `scripts/verify.ps1` to use the PR base / push previous head / local newest merge base (`TASK-036`/`e82d986`). Local targeted TASK-035 suite `284 passed, 1 skipped`; local full suite `1674 passed, 6 skipped`; full local verify after the gate fix `1675 passed, 6 skipped`, all required checks PASS; Ruff clean; docs tests `63 passed`; both append-only checks PASS. Real desktop not re-run; no gate moved; PR #112 stays open and DIRTY (release DEFER).

## 2026-12-23 (later 3) — Close Notepad failed after typing; destructive-step confirmation and pacing

- **Owner run (real desktop, not gate evidence):** workflow `recording-recording-1798027338651260100.json` (Open Notepad, Type `hello`, Press CTRL+N, Close Notepad). Runs `ec5b328b-4cfb-4965-9ae4-ac32a12c6cbb` and `af8a2a2c-7e5d-4b25-a751-752311f69cbf`: steps 0–2 SUCCEEDED; step 3 `observation-20` (`Close Notepad`, `CLOSE_APPLICATION`, `descriptor: null`) FAILED with the destructive refusal (`This step can delete or change data, so Once stopped before performing it. Nothing was changed. Confirm the step separately or remove it, then run the workflow again. after 1 attempt(s).`). `CLOSE_APPLICATION` is classified `DESTRUCTIVE`; the runner always refused it and "Confirm the step separately" had no path. The editor banner only said `Automation could not finish.`
- **Fix (branch `fix/confirm-destructive-step-2026-12-23`, commits `ce86190`/`61ad55f`, merged with `pilot/integration` `6ba87f4`; PR to `pilot/integration` pending; brief `tasks/TASK-035.md`):** `engine/desktop.py` `approve_desktop_workflow(..., confirmed_destructive_steps=())` validates ids and stores confirmation only on the `DesktopApproval`; `engine/workflow.py`/`engine/replay.py` accept the confirmed ids and pace successful visible mutating desktop/browser steps (`step_pacing_seconds`, default 0); `controller/service.py` passes confirmation and `DESKTOP_STEP_PACING_SECONDS = 0.6`; checkboxes in `ui/components/approval_panel.py`, `ui/pages/editor.py` and `ui/pages/repair.py` gate approval/retry until ticked; editor approval details use plain words instead of kind names; `ui/shell.py` names the failed step and cleaned reason and `ui/pages/my_automations.py` includes the failure reason. Unconfirmed destructive steps still refuse; smart replay destructive handling is unchanged; old workflows are not rewritten.
- **Verification (local):** final full suite `1674 passed, 6 skipped in 195.89s`; earlier full suite `1674 passed, 6 skipped in 202.16s` before the plain-word line change; targeted `49 passed in 6.46s`; `ruff format --check .` `449 files already formatted`; `ruff check .` `All checks passed!`; docs tests `63 passed`; both append-only logs PASS; `docs/STATE.md` 78 lines. Captures from the real window path at 960×600, 1280×800, 1600×1000 and 150% viewed for editor approval, editor failure banner, My automations approval and repair. The 960×600 capture caught the editor overlapping/clipping; the editor page is now wrapped in `ScrollPage` and its actions use two rows, and the recapture fits with no overlap or horizontal clipping. Checkboxes and disabled Approve render, no enum names. Tests only plus own screen captures; the real Notepad re-run is the owner's next check and is not verified yet: close the old Once process, start Once again (`Once.cmd` or the Desktop shortcut), open the saved automation, press **Run**, tick `I confirm: step "Close Notepad" may delete or change data.`, then press **Approve and run**. No gate called or moved; freeze remains `421070b`.


## 2026-12-23 (later 2) — Notepad opened but typing failed; smart-replay wait + typing-chunk merge

- **Owner run (real desktop, not gate evidence):** recorded Notepad task; saved recording `recording-1798025025157686500`, workflow `recording-recording-1798025025157686500.json`. Runs `8b770aae-cd34-44f1-85bb-e2735fb0528d` and `35414570-6b62-4865-8d99-5c2d4037fc37` FAILED after `Open Notepad` launched the app: `Nothing was clicked: "Type in Éditeur de texte" could not be found in the current view. Nothing was clicked. after 1 attempt(s).` Notepad stayed open. Read-only inspection: `%LOCALAPPDATA%/Once/smart-replay.json` has `{"enabled": true}`; `launch_application` returns right after `Popen`; smart replay looked for the Notepad window immediately and found none (later, with Notepad open, the same step resolved `RESOLVED`, score 60). The recording also split `hello im alive` into four `TEXT_INPUT` chunks (`he`, `llo`, ` `, `im alive`) because the recorder flushes text after 0.7 s idle; titles changed `Sans titre – Bloc-notes` → `*he – Bloc-notes` → `*hello – Bloc-notes`. Each `TYPE_TEXT` replay clears the field, so later chunks and titles would fail too.
- **Fix (branch `fix/notepad-typing-2026-12-23`, brief `tasks/TASK-034.md`):** `controller/service.py` adds `desktop_smart_replay_step`: a desktop smart-replay descriptor step with no wait budget gets a bounded `ELEMENT_PRESENT` wait (5 s, poll 0.2 s) so the launched window can appear; `ai/provider.py` merges adjacent `TEXT_INPUT` chunks on the same control and application into one typing action with the first chunk's window title and the joined text. Tests: `tests/test_desktop_controller.py::test_desktop_smart_replay_step_waits_for_launched_window_when_no_wait_set`; `tests/test_recording_provider.py::test_slow_typing_chunks_merge_into_one_type_step_with_first_title`.
- **Verification (local):** targeted tests `49 passed in 3.88s`; docs tests pending in the PR; `ruff format --check .` `447 files already formatted`; `ruff check .` `All checks passed!`; the real saved recording now maps to 3 steps (`Open Notepad`, one `Type in Éditeur de texte` with text `hello im alive` and window `Sans titre – Bloc-notes`, `Close Notepad`); read-only resolver on the open blank Notepad window `RESOLVED`. The leftover blank Notepad from the failed run was closed. No real-desktop run; no gate called or moved; freeze remains `421070b`. Old saved `Recorded task draft` still has four split type steps: delete and re-record.

## 2026-12-23 (later) — Second recording works without restart; easy launcher

- **Owner reports:** (1) after one recording, **Start recording** only animates and does nothing until Once is closed and reopened; (2) wants an easier way to launch Once.
- **Root cause (code inspection):** `RecordingService.stop()` set `_stopping = True` and cleared it only when stopping failed (`if not completed`). After a normal stop the flag stayed set, so the next `start()` raised `RuntimeError("A recording is already active.")`; `MainWindow._start_recording` caught it and only showed a banner. Fix: clear `_stopping` in `finally` (`controller/recording.py`). Regression tests: `tests/test_recording_service.py::test_recording_service_starts_a_second_session_after_stopping` and `tests/test_shell.py::test_record_button_starts_a_second_recording_without_restart`.
- **Launcher:** new `Once.cmd` (double-click; starts `app.py` with `.venv\Scripts\pythonw.exe`, no terminal stays open; message and pause when `.venv` is missing); `run-shell.bat` delegates to it; `.gitattributes` adds `*.cmd text eol=crlf`. Desktop shortcut `Once.lnk` created on the owner PC, pointing to the repo `.venv\Scripts\pythonw.exe` with argument `app.py`. Docs: `README.md`, `docs/first_run.md`, `docs/recording-walkthrough.md`. Test: `tests/test_launcher.py`.
- **Verification (local):** targeted tests `42 passed in 30.03s`; docs tests `63 passed in 4.29s`; `ruff format --check .` `447 files already formatted`; `ruff check .` `All checks passed!`; `pythonw app.py --smoke-test` exit 0; `cmd /c Once.cmd --smoke-test --data-dir ...` logged `Once started (smoke_test=True, shell=False)`; a copy without `.venv` printed the missing-environment message and exited 1. No real-desktop run; no gate called or moved; freeze remains `421070b`. Branch `fix/recording-restart-launcher-2026-12-23`; brief `tasks/TASK-033.md`.

## 2026-12-23 — Owner recording practice failed; shell-noise fix; PR #145 reopened and reviewed

- **Owner practice (not gate evidence):** on French Windows 11 the owner tested the streamed
  flow (checks 1–2 passed: Home, sidebar, Record/Build, no overlap; cloud consent dialog shows
  Keep it local / Send choice). Recording failed in both local and cloud choices. Read-only
  inspection of `%LOCALAPPDATA%/Once`: both saved drafts started with `FOCUS_WINDOW`
  **Rechercher** (`SearchHost.exe`, from the unrecorded Windows key); runs
  `892713e0-284e-4700-a548-5b2c1af2e4e6` and `8881bc2c-ff6d-4ff9-9102-ca2d340622ac` FAILED at
  `observation-1` with "The identified window was not found within 5 seconds, so focus was not
  changed." and skipped the rest. An earlier attempt
  (`recording-1797979992928957600`) saved only two `WindowsTerminal` title events; cause not
  reproduced. Notepad closed without a save prompt and left a post-close **Fermer** click.
- **Fix (`dc29469` on `fix/recording-noise-2026-12-23`, owner-authored AI-assisted, cherry-pick
  of `520b87d`, brief `tasks/TASK-032.md`):** `ai/provider.py` drops transient shell
  (`SearchHost`/`TextInputHost`/`ShellExperienceHost`), redundant focus on the launched app,
  shell title/flapping noise and post-close clicks, and applies the filter to the local draft;
  `ai/analyze_recording.py` filters the cloud prompt and removes the
  `local_replayable > cloud_replayable` override; `integrations/uia_targeting.py` splits en/em
  dash and minus sign title suffixes. Old saved workflows are not rewritten; delete and
  re-record. Tests only; no real-desktop replay yet. No gate called or moved.
- **PR #145 (User 2):** closed and reopened to trigger a fresh `pull_request` run after the
  description update; `pr-guards` and SonarCloud pass, CI pending. Reviewer approved as code
  owner (AI-assisted review on the owner account): the selector change from
  `class_name: "ReplaySurface"` to `title: TITLE` matches `window_matches()` and the helper's
  accessible name; opt-in real-desktop run still pending. CI (`12m2s`), `pr-guards` and
  SonarCloud all pass; merged as `9c1e730` (2026-12-23T09:36:17Z).
- **PR #146 merged:** CI (`12m5s`), `pr-guards` and SonarCloud all pass on head `6cb4e09`;
  merged as `538f211` (2026-12-23T09:36:25Z). Local `pilot/integration` pulled to `538f211`;
  isolated-data smoke `app.py --smoke-test --data-dir tmp/smoke_merge` -> exit 0; targeted tests
  `108 passed in 0.70s`; docs tests `63 passed in 2.74s`. No gate called or moved; G2 still needs
  a new owner freeze before any run on this head.
- **Docs:** new `docs/recording-walkthrough.md` (click-only test, 13 checks with owner answers,
  snags); `docs/first_run.md` snags section; `docs/REAL_DESKTOP_CHECKLIST.md` Notepad hint;
  `docs/STATE.md`, `docs_recovery/RESUME.md`, logs updated. The gate freeze stays `421070b`; a
  future G2 run needs the owner to re-freeze a head that includes the fix.

## 2026-12-22 (afternoon) — G3 PASS; G4 withdrawn; G2 not called; G5 DEFER; release DEFER

- **G3 record:** User 3 (`@Hedi-Choukeni`) posted the `docs/RUN_SHEET_G3.md` record template
  verbatim on PR #112 at 12:45 UTC on frozen head `421070b` (`git log -1 --oneline` matches), and
  corrected the local-suite line at 13:31 UTC (`1655 passed, 6 skipped`, matching the owner
  baseline; the earlier four Chrome and one `git_sha` failures were environment-only). Record:
  baseline `ba73c888` SUCCEEDED; renamed-target run `0003305e` FAILED with the exact
  control-not-found message; repair retry `96536fbd` SUCCEEDED with step 1 `SKIPPED` /
  `Not repeated: completed in an earlier run.` and `override_applied=step-2`; own-window and
  password refusals quoted; restart restore and stale-target refusal verified; `accept_repair.py
  --fake` PASS with `acceptance_claim: false`.
- **Owner read and decision (2026-12-22):** `git diff --name-only
  421070b..origin/pilot/integration` lists only docs/tasks files, so `421070b` is still the code
  head. Independence basis stated by the owner: User 3 did not author the repair panel, repair
  backend, pick mode, override storage or history UI (owner-authored `d753fbb`, `08fc3d7`,
  `7d46884`, `57bf7cf`, `6585635`); User 3 authored one commit on the path, `d9699ca`
  (`_validate_approved_overrides` in `controller/service.py`), an approved-override safety guard
  in the shared approval gate, not the repair behaviour under test. **Owner decision: G3
  PASSED 2026-12-22.** Gate row, `EVIDENCE.md`, `STATE.md`, `RESUME.md`, `PLAN.md` and
  `AGENTS.md` updated.
- **G4 withdrawn:** owner decision posted on PR #112 at 2026-12-21 13:43 UTC: no eligible
  independent runner (all three team members authored files on the tested
  launch/click/inspect/close path; the owner cannot self-clear), and the Calculator harness has a
  Windows 10 `CalculatorResults` mismatch recorded as a harness defect. G4 stays **not called**;
  do not run `docs/RUN_SHEET_G4.md` in this window.
- **G2:** no record posted by User 2 as of 2026-12-22 13:48 UTC; stays **not called**.
- **G5:** 0 participants; the pack precondition "G2 record read" is also unmet, so sessions are
  blocked. Stays **not called / DEFER**.
- **Release decision 2026-12-22:** stays **DEFER** (`docs_recovery/D4_RELEASE_DECISION.md`):
  condition 2 is partly met (G3 read and passed; G2 has no record; G4 is deferred in writing),
  condition 3 holds (PR #112 head `1efa211`: `CI` pass, `pr-guards` pass, SonarCloud quality gate
  passed), condition 4 (owner approval) is not given, condition 5 is written. PR #112 stays
  unmerged.

## 2026-12-22 — G3 editor safety blocker fixed (PR #140); freeze moved to `421070b`

- **PR #140 (`421070b`, code commit `e6879b3`, merged as `1cce42f`, brief `tasks/TASK-030.md`)** is
  owner-authored (AI-assisted; disclosed, not independent gate evidence). It fixes User 3's
  remaining 2026-12-21 G3 blocker on `6585635`: a visual-editor kind change kept the old kind's
  `READ_ONLY` safety class and the runner refused the click before the provider ran.
  `WorkflowEditorSession.update_step` now re-derives `safety` with `engine.safety.classify_safety`
  when the kind changes and no explicit class was given; target-only edits keep the stored class.
  Tests: `tests/test_controller_editor.py` (kind-change classes; an editor-built click step runs
  through `WorkflowRunner` with a fake provider) and `tests/test_editor_inspector.py`.
- **Checks on `421070b`** (owner checks only): full suite `1655 passed, 6 skipped in 169.75s`;
  Ruff format/check clean; four `accept_*.py --fake` `PASS` with `acceptance_claim: false` (repair
  block `first_run_status: FAILED`, `prior_step_status: SKIPPED`, `repairs_recorded: 1`,
  `real_pick: false`, `real_click: false`); `probe_policy_bypass.py` `REFUSED`;
  `probe_consent.py` `0 network calls / 1 network call`; `g1_review.py` exit 0. No
  real-desktop run; no gate called.
- **Freeze and docs:** `GATE_FREEZE.md`, the G2/G3/G4 sheets and TASK-025/026 name `421070b`;
  the freeze was announced on PR #112 before any run. User 3 did not author PR #140 and may rerun
  G3 on this head. G2–G5 stay **not called**; PR #112 stays unmerged (release DEFER).

## QA framework owner integration - 2026-12-22 (PR #139, merged)

- **PR #139 (`pilot/qa-framework-integration` -> `pilot/integration`, merged as `6fa983a`):**
  owner integration of User 2's QA stack #136/#137/#138 with his commits preserved unchanged.
  #136 could not pass `pr-guards` because it edits `.github/workflows/tests.yml`; #137/#138
  lacked a `Task:` line. It adds `qa/`, CI QA profiles, the fail-closed hardening stack and
  publication-prep corrections (credential redaction, unknown evidence filenames fail closed,
  passed-test floors raised by 16). #137/#138 were closed as superseded; #136 was auto-marked
  merged when its commits entered `pilot/integration`.
- **Owner commits:** `c8678fc` clears the SonarCloud gate failures: the S5863 reliability bug on
  #136 (`assert new_run_id() != new_run_id()`) and the 3.9% new-code duplication on #137 (shared
  `tests/qa_helpers.py` fixture; 4 duplicated blocks removed); `2ba6108` appends the log entry;
  `5fa6bdf` updates the docs. Owner-authored (AI-assisted), not gate evidence.
- **Verification:** CI, `pr-guards` and SonarCloud passed on the PR head (quality gate OK:
  reliability A, 0.6% new-code duplication); local ten-file QA run `217 passed in 32.54s`;
  Ruff clean; local full suite on the merged tree `1655 passed, 6 skipped`. No gate called;
  G2-G5 remain **not called**.
## 2026-12-21 — G3 dry-run blockers fixed; freeze moved to `6585635`; acceleration plan

- **PR #134 (`6585635`, merged as `414415c`)** is owner-authored (AI-assisted; disclosed, not
  independent gate evidence). It fixes User 3's 2026-12-20 dry-run blockers: editor kind selector
  + `FOCUS_WINDOW` + absolute path default; authorized-folder forwarding/persistence; repair
  retry copies picked element identity so it works with smart replay off; real process clue
  (`explorer.exe`); unnamed password refusal via UIA property `30019`; failed retry shown as
  Failed; readable inspector combos and no horizontal scroll; read-only
  `scripts/show_run_evidence.py` for run ids/`override_applied`. `tasks/TASK-029.md` records it.
- **Checks on `6585635`** (owner checks only): full suite `1436 passed, 6 skipped`; Ruff clean;
  four `accept_*.py --fake` -> `PASS` with `acceptance_claim: false`; `probe_policy_bypass.py`
  `REFUSED`; `probe_consent.py` `0 network calls / 1 network call`; `g1_review.py` exit 0;
  `app.py --diagnose` exit 0; 100% app captures of editor/repair facts viewed (offscreen 960/1600
  and 150% width checks were layout-only because the offscreen platform has no bundled fonts; no
  real-desktop run).
- **Freeze and docs:** `GATE_FREEZE.md` now names `6585635`
  (`6585635999b29629dff85a8b0bd9ee455ab2c3c3`); G2/G3/G4 sheets and TASK-025/026 updated
  together on the docs head; PR #112 announcement posted. G3 sheet now covers the real editor,
  Explorer row picking and the evidence helper.
- **Acceleration plan:** `docs_recovery/ACCELERATION_PLAN_2026-12-21.md` — G2 (User 2) and G3
  (User 3) in parallel today; G4 after G2 in the same sitting (User 2, or another independent
  runner with its basis stated); G5 recruitment now and sessions after the G2 record is read;
  owner reads records within 2 hours and updates rows from records only. Hard stop 18:00 on
  2026-12-22. **No gate was called; G2–G5 remain not called; D4 stays G5 DEFER, release DEFER.**

## 2026-12-21 — G2 frozen-head conflict resolved (docs only; superseded by re-freeze above)

- **Issue #132:** a runner checked out `e3e6c70` detached and found the docs inside that commit
  still named `fed15d9`. Confirmed `e3e6c70` (`e3e6c70bccd34f72c0322d690fbaa8317dcaecb9`) as the
  authoritative G2/G3/G4 code head. The freeze applies to code and tests.
- **Fix and guard:** added `docs_recovery/GATE_FREEZE.md` and `tests/test_gate_freeze_docs.py`;
  the G2/G3/G4 run sheets and TASK-025/026 now say to read the sheet and brief from the docs
  head on `origin/pilot/integration`, not from the checked-out frozen tree. G2 baseline on
  `e3e6c70`: `1412 passed, 6 skipped`; the three G2 fake harnesses report `PASS` with
  `acceptance_claim: false` (wiring only).
- **QA Framework:** authorized v1.1/v1.2 stacked work under `tasks/TASK-028.md` (branches still
  local; owner review required before merge). No code changed, no gate called; G2–G5 remain
  **not called** and D4 stays **G5 DEFER, release DEFER**.

## D4 outcome — 2026-12-17

- **UI polish pass:** PR #129 (`e3e6c70`) merged into `pilot/integration` after the 2026-12-17 UI
  recheck. It fixes four visible defects without touching the gate paths: checkbox border and check
  mark, high-DPI icon DPR clipping, EmptyState action width and the empty Details canvas. Verified
  on `e3e6c70`: full suite `1412 passed, 6 skipped`; Ruff clean; real-Windows UI audit `total: 0`;
  12 app-window captures at 100%/150% plus the checked dialog capture viewed; G1 harness, probes
  and four fake harnesses green. The gate code freeze moves to `e3e6c70`; every commit after it is
  docs/dev-probe only.
- **Merged to `pilot/integration` today:** #117 (evidence template), #118 (privacy checklist),
  #119 (pick-one dialog + read-only run report), #120 (two scenario-lab cases), and owner
  integration PR #121 (Hedi's #116 migration-2 atomicity, #113 history dict read, #115
  approved-override guard) -> head `089f3a1`. Checks and review notes are in
  `docs_recovery/REVIEW_QUEUE_2026-12-17.md` and the 2026-12-17 daily-log entry.
- **Later owner pass:** #114 merged (`bb2f645`); #123 (`ce1025d`) and #124 (`f0b3615`) merged;
  #125 (`3806634`) and #126 (`64fc8a3`) reviewed and merged; PR #111 was approved by User 3
  (`@Hedi-Choukeni`) on the UI half and merged as `fed15d9`. User 2's audit half of
  `docs/REVIEW_PR111.md` was not reviewed before merge; a follow-up review is welcome.
- **Open:** only #112 (release PR to `main`, **DEFER** per the D4 decision and its conditions).
- **Gates:** no independent runner posted a record. G2, G3, G4 and G5 remain **not called**.
  The written D4 decision is `docs_recovery/D4_RELEASE_DECISION.md`: **G5 DEFER**
  (0 participants) and **release DEFER** (PR #112 unmerged). The run sheets and TASK-025/026
  now name the re-frozen code head `e3e6c70` (it superseded `fed15d9`, which superseded `1ef35e1`,
  before any gate run).

## Where the code is

- **2026-12-17 UI polish pass:** PR #129 (`e3e6c70`) follows the 100%/150% screenshot recheck.
  It fixes the checkbox border/check mark, high-DPI icon DPR clipping (the Build arrow at 150%),
  the full-width EmptyState action on Repair, and hides the empty Details canvas. Pre-check on
  `e3e6c70`: full suite `1412 passed, 6 skipped`; Ruff clean; real-Windows UI audit (3 scales ×
  3 sizes) -> `total: 0`; `g1_review.py` exit 0; probes refused/allowed as designed; four
  `accept_*.py --fake` -> `PASS` with `acceptance_claim: false`. The gate code freeze is
  `e3e6c70`; every commit after it is docs/dev-probe only.
- **2026-12-17 owner pass (earlier):** `pilot/integration` code head `fed15d9` merges #111, #125 and #126
  after #117–#124. Pre-check on `fed15d9`: full suite `1409 passed, 6 skipped`; Ruff clean;
  `scripts/ui_audit.py --scale 100 --offscreen` -> `findings: 0`; `g1_review.py` exit 0; four
  `accept_*.py --fake` -> `PASS` with `acceptance_claim: false`. That earlier freeze was
  superseded by `e3e6c70`; every commit after `e3e6c70` is docs/dev-probe only. The 2026-12-14 docs pass had
  neutralised the author mailbox and owner paths in tracked docs, captures and probes
  (residuals in `docs/known_limits.md`) and refreshed `README.md`.
- `origin/pilot/integration` was `56d732a` on 2026-12-09 (PR #109 **merged** as `31d5b75`, then
documentation commits). The branch carries
migration 2, saved targets, retry from the failed step, the repair panel, the covered-point click
refusal, the cancellable retry, live-retry ownership at close/navigation, and saved-target restore
after restart. It got there in three steps, all recorded in `docs/integration-publish-plan.md`: the
14 repair commits were pushed directly as a fast-forward (`5008f39` -> `43c0a40`), the PR #109
review commits (`ad40b84` Sonar grouping; `3e9ad63`, `2184fa8`, `1062d7b` records; `8ce8d6d` CI
trigger) were merged as `31d5b75`, and `.github/workflows/tests.yml` now runs the suite on pushes to
`pilot/integration` — the merge commit's push run `48245596926` passed in 6m18s. A release PR to
`main` still needs an independent code-owner review, which the owner cannot give on their own
branch. Run `git log -1 --oneline` for the live head rather than trusting a hash here.
- **The 2026-12-08 review PRs are merged** (integration @ `8732979`, PR #107): #101 publishes the
  U3 evidence summary and captures (`44e328b`), #102 fixes the `Edit` text-surface click for #96
  (`c53f90a`), #103 fits dialogs to their content (`aa7b13d`), #104 fixes V2/V4 (`5c9ecaa`), and
  #106 fixes the 960px row overflow (V11), the Home hero overlap (V6), V3/V7/V9, D5/D6 and the
  Activity list height (V12). #106 was stacked on #104, so it merged there as `efbfc07`; follow-up
  PR #107 (`8732979`) carried the same 27-file change into integration. #105 is this docs refresh.
  All PRs were green on CI, SonarCloud and pr-guards; no gate was called.
- **Independent review is still owed:** #102 is a Codebuff-generated, owner-committed fix; #103/
  #104/#106 are the same, and their captures were viewed by the author only. Merging them does not
  call a gate or close #96. #96 closes only after an independent real-desktop `Edit` run.
- PR #76 merged P0-13 packaging evidence and the `once.spec` fonts fix (`b4331ed`).
- PR #78 merged the stable resume handoff (`docs_recovery/RESUME.md`) as `3cf2e26`.
- **PR #79 merged** User 2's #74 fix (`20c1921`) via an owner review branch as `2411c32`. Commit
  author is preserved as `@AzerNaouai`; the owner wrote no engine/controller code and only resolved
  the append-only log conflict. Collaborator PR #77 is closed as superseded.
- PR #80 recorded the post-merge #79 evidence and the exact G1 re-review checklist.
- PR #81 added the mechanical G1 harness (`scripts/g1_review.py` + guard test) as `ff607e1`;
  post-merge harness exit 0 and full suite `1188 passed, 6 skipped in 654.61s`.
- PR #82 recorded the harness merge and the release audit as `4d7dcec`.
- Release PR #86 merged as `c0561d3` (`pilot/integration` -> `main`) on 2026-12-06 after code-owner approval; G1 passed and P0-03 passed. Integration then advanced via PR #88 (P0-05 rerun harness, `a13606a`), PR #89 (TASK-021 brief, `b5b068be`), PR #90 (release-PR pr-guards exemption, `6709b0f`), PR #85 (U3 #44 mapping + replay integration, `a7f6d75` after a green full-suite CI rerun on head `c142052`), and PR #87 (U3-6 review page, `d63e691` after owner review and approval of User 3's branch). Docs for the launch root cause and review merge landed via PR #92 (`d28bd1b`). User 2's completed P0-08 safety gate (PR #91, commits `210ba14`/`a9c5ace`) was integrated through the owner review branch as PR #93 (`46366b2`); P0-08 moves to **Passed at L0**. P0-08 evidence and the tracker updates landed via PR #94 (`46749ac`), and the stale "F1 methods missing" text was corrected via PR #95 (`a404ebe`). The P0-05 rerun and the blocked G2 attempt are recorded in `EVIDENCE.md`; `tasks/TASK-023.md` (retry backend) and `tasks/TASK-024.md` (F1 harness isolation) are the next briefs.
- PR #52 merged User 2's step interfaces (`88b0ea2`) with owner review fixes (`b78a671`).
- PR #62 integrated User 2's UIA window-target fix and opt-in smart-replay test from draft PR #61.
- PR #63 integrated User 3's app-wide visible-text token check (U3-12).
- PR #64 recorded the post-#63 evidence; PR #66 fixed the opt-in test harness and recorded the A3
  controlled-window result (`abcde87`).
- PR #69 merged as `6c3cda2`; it added the two contracted P0-05 tests and the opt-in Calculator
  Standard → Scientific L2 test. It is test-only; no product code changed.
- PRs #40, #43, #45 and #51 were closed as already integrated or superseded. Their branches are kept.
- PR #61 remains open as User 2's draft for the real-desktop run; its code is already on
  `pilot/integration`, so it must not be merged to `main` as a second path.
- Issue #65 records the test-harness defect found when the opt-in test was first run. The
  harness-only fix is merged via PR #66 (`be9b6dd`); it is owner-authored, so User 2 should review
  and close #65.
- PR #95 (`a404ebe`) and PR #97 (`ae83abd`) closed the 2026-12-07 docs tasks and records: TASK-023
  and TASK-024 briefs, plus the P0-05 rerun and blocked G2 attempt. Integration head is now
  `ae83abd`.
- PR #99 (`37bd400`) implemented the TASK-024 F1 harness rework and recorded the real F1 tour on
  Character Map; the G2 status line above is current.
- **Repair loop (TASK-023 + panel) is implemented on `pilot/integration`, tests only:** migration 2
  (`target_overrides`, `repairs`), `workflow_fingerprint`, `start_at_step_id`/`overrides` in the
  runner, `repair_step`/`save_override`/`retry_from_step`/`record_repair`/`list_repairs` in the
  controller, and `ui/pages/repair.py` (commit `08fc3d7`). A failed run in Activity offers
  **Repair**; the panel reads the control under the pointer with Ctrl+Alt+P, saves that target for
  one step, approves the updated workflow through the existing gate, and retries off the GUI
  thread. `retry_from_step` gained `allowed_root` (a path check after the repaired step can be
  verified) and `cancel_check`, so the footer **Stop** and `Ctrl+Alt+Q` stop a retry like any
  other run; a cancelled retry is reported `CANCELLED` and still linked. Leaving the panel or
  restarting Once restores a saved target only when applying it to the workflow file reproduces
  the fingerprint it was stored with; an edited workflow shows "The saved target is out of date"
  and leaves retry disabled. No gate, no real-desktop run.
- **UI audit harness (TASK-007) is on `feat/ui-audit-harness`, not merged, and now passes:** the
  six checks measure what a person sees, skip a stacked page that is not current, and wait for the
  layout to settle; the band title may overhang by `BAND_CROP_PX` and no more. `--scale` and
  `--offscreen` really apply now (a single-scale run re-execs itself). 13 tests pass; the full audit
  on the real Windows platform (3 scales × 3 sizes) reports **0 findings**, and the offscreen runs
  report 0 at 100%, 125% and 150%. The two real defects it found are fixed: the parameter dialog's
  platform buttons (1.08:1 and 1.89:1) are now the tokenised buttons and field styles, and the
  details title is "Review draft" instead of a word cut at 960px. The 1280x800 "list/label overlap"
  and the 1.68:1 running-row button were harness measurements (a stale layout and a hidden stacked
  page), not UI defects. Captures at 100%/150% viewed. A reviewer other than the author is still
  owed before merge.
- **G2/G3 run sheets are prepared:** `docs/RUN_SHEET_G2.md` and `docs/RUN_SHEET_G3.md`. They are
  instructions for an independent reviewer, not evidence. `scripts/accept_repair.py --fake` now
  drives the whole repair loop with inert adapters (`PASS`, `acceptance_claim: false`); it proves
  no real pick and no real click.
- Evidence: `docs_recovery/EVIDENCE.md`, `DAILY_LOG.md`, `evidence/integration-0c6f3f3.log`,
  `evidence/integration-be9b6dd.log`, `evidence/full-suite-6c3cda2.log`,
  `evidence/post-merge-6c3cda2-probes.log`, `evidence/p0-13-build.log`,
  `evidence/p0-13-home-100.png`, `evidence/p0-13-home-150.png`.

## Verified on the integration branch (not gate acceptance)

| Check | Observed |
| --- | --- |
| `./.venv/Scripts/python.exe -m pytest -q` | `1181 passed, 6 skipped in 327.15s`, exit 0 on merged `5df5127` (three real-desktop, two symlink, one opt-in Calculator skip) |
| Full suite on the #106 stack (2026-12-08) | `1328 passed, 6 skipped in 625.41s`, exit 0 |
| Final head after #105 (2026-12-08) | `1333 passed, 6 skipped in 240.53s`; policy probe `REFUSED`; consent `0 network calls / 1 network call`; `g1_review.py` exit 0 |
| CI on a `pilot/integration` push (2026-12-09) | `56d732a`: run `48351938919` green; `verify.ps1` ran `pytest -q`, `ruff check`, `ruff format --check`, both smoke tests and the log gate |
| Local full suite (2026-12-09) | `1381 passed, 6 skipped in 170.55s`, exit 0; probes `REFUSED` and `0 network calls / 1 network call`, both exit 0 |
| `scripts/probe_policy_bypass.py` | `REFUSED`, exit 0 |
| `scripts/probe_consent.py` | `0 network calls / 1 network call`, exit 0 |
| `scripts/accept_notepad.py --fake` | `PASS`, `acceptance_claim: false` |
| `scripts/accept_second_app.py --fake` | `PASS`, `acceptance_claim: false` |
| `scripts/accept_f1.py --fake` | On the rebuilt #85 head: `PASS`, `acceptance_claim: false` (five kinds now execute in fake mode); no real-desktop acceptance claimed |
| `scripts/accept_repair.py --fake` | `PASS`, `acceptance_claim: false`: one run fails at the click, a target is saved, the updated workflow is approved through the real gate, and the retry reports the prior step `SKIPPED` with `override_applied=click`; `repairs_recorded: 1` |
| `scripts/ui_audit.py` (2026-12-13) | Real Windows platform, 3 scales × 3 sizes: `total: 0`, platforms `["windows"]`, exit 0; offscreen 100/125/150 each `findings: 0` with `"platform": "offscreen"`; full suite `1395 passed, 6 skipped in 140.33s`; `app.py --screenshot` for details and automations at 100% and 150% viewed, `--diagnose` reports Anton/Inter and 24x24 icons |
| Repair panel captures (2026-12-08) | `shots/repair/`: empty, picked and retried at 100% and 150%, plus a 728px narrow pass; viewed, no clipping, Anton/Inter correct, banner wraps at narrow width |
| Settings screenshots, 100% and 150% | regenerated, viewed, `0` changed pixels each; `--diagnose` reports Anton/Inter and 24x24 icons |
| `ONCE_REAL_DESKTOP=1 ... tests/test_smart_replay_real_desktop.py` | `1 passed in 11.71s`, re-ran `1 passed in 14.85s`, and on merged `abcde87` `1 passed in 16.22s`; Windows 11 build 10.0.26300.10075 (controlled local Qt window; A3, not G2/F1) |
| P0-05 L0 + L2 (PR #69, merged `6c3cda2`) | L0 `2 passed in 0.09s`; Calculator Standard → Scientific `1 passed in 3.48s`; Windows 11 build 10.0.26300.10075; resolution `RESOLVED` by `AUTOMATION_ID`, display 0 → 7; independent rerun still pending |
| P0-13 one-folder build | `python -m PyInstaller once.spec --noconfirm --clean` exit 0; `dist\Once\Once.exe --smoke-test --data-dir <temp>` exit 0 with isolated `logs`, `once.db`, `recordings`, `workflows`; 100% and 150% app-window captures viewed, fonts render correctly; named tests `2 passed in 2.06s`; suite `1181 passed, 6 skipped in 184.39s` |
| #74 fix integrated (PR #79, `2411c32`) | Targeted approval/policy tests `29 passed`; direct `DesktopApproval` construction raises `TypeError`; forged `object.__new__` approval refused; probes `REFUSED` / `0 network calls / 1 network call`; post-merge full suite `1186 passed, 6 skipped in 247.36s` |

No gate acceptance, demand interview or full external-application F1 tour has been performed. The
packaged build is verified for P0-13 only; it is not a release promise. The controlled-window A3
test and the narrow Calculator P0-05 replay are the only real-desktop runs so far.

## Gate status

| Gate | State | What is missing |
| --- | --- | --- |
| G0 | Prepared, not accepted | Collaborator confirmation |
| G1 | **Passed 2026-12-06**; first release **merged as `c0561d3`** | User 2 independently reviewed `684b9c0..2411c32` on a clean `4d7dcec` tree and recorded PASS on #50; the #74 fix was independently reviewed by the owner before integration. P0-03 moves to Passed. The first `pilot/integration` -> `main` release PR (#86, head `ec1f214`) merged after owner approval as `c0561d3`; post-merge CI run `47676673792` -> success. Follow-ups merged: #85 (U3 #44 mapping + replay, `a7f6d75`) after a green full-suite CI rerun, and #87 (U3-6 review page, `d63e691`) after owner review; pr-guards release-PR exemption merged as `3572c19` (PR #90) |
| G2 | Not called | The #96 `Edit` fallback is merged (#102); no G2 record exists. **Ready from re-frozen head `ad54891` (2026-12-26):** `docs/RUN_SHEET_G2.md` + `tasks/TASK-025.md`, default runner User 2. `421070b` cannot finish the sheet. No gate result exists |
| G3 | **Passed 2026-12-29** on `ad54891` | User 3 ran the repair loop on a real desktop from frozen `ad54891` and posted the record on PR #112 on 2026-12-26 (comment `8094645958`); the owner read it and called **G3 Passed 2026-12-29 on `ad54891`** (earlier pass 2026-12-22 on `421070b`, superseded by the re-freeze). Baseline `1da59fec` SUCCEEDED; renamed-target run `544289b1` FAILED (`Could not find the 'once-g3-target' listitem in g3-ad54891-run. after 1 attempt(s).`); retry `94387490` SUCCEEDED with step 1 `SKIPPED` / `Not repeated: completed in an earlier run.` and `override_applied=step-2`; own-window and password refusals quoted; restart restore and stale-target refusal verified. Independence: User 3 did not author the repair panel or the retry backend. See the 2026-12-29 section and `EVIDENCE.md` |
| G4 | Not called — withdrawn | Owner decision 2026-12-21: no eligible independent runner (all three team members authored files on the tested launch/click/inspect/close path; the owner cannot self-clear); the Windows 10 `CalculatorResults` mismatch in `scripts/accept_second_app.py` is recorded as a harness defect. Do not run `docs/RUN_SHEET_G4.md` in this window |
| G5 | Not called — DEFER | Go/no-go decision. **Pack ready:** `docs_recovery/G5_DECISION_PACK.md` (consent, 35-minute script, per-participant row, thresholds fixed before any session). 0 participants; the "G2 record read" precondition is also unmet, so sessions are blocked. **Owner answer 2026-12-29:** User 3 authored the recorder/recording flow a session uses, so User 3 cannot observe P3–P4; no other eligible team observer exists; G5 stays DEFER; a session needs an observer who wrote no code in this repository |

The author of a fix cannot be its independent reviewer. G1 satisfied that rule both ways: User 2
reviewed User 1's policy code, and User 1 reviewed User 2's #74 fix.

### Gate readiness (re-frozen 2026-12-26 at `ad54891`)

G2 is ready (not called); G3 passed 2026-12-22 on `421070b`; G4 is withdrawn; G5 is DEFER. Runs
start from the frozen head `ad54891` (`ad548918de213dd283a82813158cd58f937bcb20`, last code
commit `c87bdf4`; it superseded `421070b`, `6585635`, `e3e6c70`, `fed15d9` and `1ef35e1` before
any gate run). Pre-check on `ad54891`: full suite `1686 passed, 6 skipped`; Ruff clean; policy
probe `REFUSED`; consent probe `0 network calls / 1 network call`; `g1_review.py` exit 0; all
four `accept_*.py --fake` scripts report `"status": "PASS"` with `"acceptance_claim": false` —
wiring only, never evidence. The sheets' on-screen labels match `ui/strings.py`,
`requirements*.txt` exist, and the log path is `%LOCALAPPDATA%\Once\logs\once.log`. Read the
active sheet and brief from the docs head on `origin/pilot/integration`
(`docs_recovery/GATE_FREEZE.md`).

- **G2 → User 2:** `tasks/TASK-025.md` + `docs/RUN_SHEET_G2.md` (external app, Notepad `Edit`
  click, wrong-window/stale/covered refusals, 150%, kill switch).
- **G3 → User 3: PASSED 2026-12-22.** `tasks/TASK-026.md` + `docs/RUN_SHEET_G3.md`; record
  posted on PR #112 on `421070b` and read by the owner. See `EVIDENCE.md`.
- **G4 — withdrawn:** owner decision 2026-12-21, no eligible independent runner (all three team
  members authored files on the tested path); do not run `docs/RUN_SHEET_G4.md`.

The reviewer pastes the record template into a PR comment; only the owner edits the gate table.
`pilot/integration` (code head `421070b`) is pushed to `origin` so reviewers can check it out
without a push of their own.

The accelerated schedule is `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`; it replaces the
closed sprint dates with parallel lanes and checkpoints ending at the 18:00 hard stop on
2026-12-22. A missed slot goes to any independent runner; if none exists, the gates stay not
called.

### G1 review record (2026-12-06)

User 2 re-ran the policy review on a clean `4d7dcec` tree, comparing `684b9c0..2411c32`. The #50
comment reports harness exit 0, both probes green, six named tests passed, all 13 mutating kinds
refused, the mixed `REPORT` + `TYPE_TEXT` workflow refused before the report ran, and forged
approvals rejected. Owner decision: **G1 PASS**, P0-03 **Passed**. Full detail is in `EVIDENCE.md`.

The first `pilot/integration` -> `main` release merged as `c0561d3` on 2026-12-06 (PR #86, head
`ec1f214`, owner-approved merge, no admin). Both follow-up PRs are now integrated: #85 (`a7f6d75`)
after a green full-suite CI rerun, and #87 (`d63e691`) after owner review. The next engine step is
TASK-023 (retry/repair backend). TASK-024 harness isolation is merged (#99), and the provider `Edit`
fallback is merged (#102) but still needs an independent real-desktop run. The U3 mapping/replay and
the review page are in the tree.

## Next window assignments — accelerated plan (2026-12-21 → 2026-12-22 18:00)

Users 2 and 3 take the remaining work; the owner accepts their proposal because the
contribution is uneven. Plans: `docs_recovery/ACCELERATION_PLAN_2026-12-21.md` (remaining-hours
lanes and checkpoints) and `docs_recovery/NEXT_WINDOW_PLAN.md` (original split and rules). The
same short list is at the top of `docs_recovery/USER2_TASKS.md` and
`docs_recovery/USER3_TASKS.md`. Post each completed record template on PR #112 and tag the owner
(`@medamineessid`). Use the frozen code head `421070b`
(`git fetch origin && git switch --detach ad54891`; the 2026-12-26 re-freeze; `421070b` and
`6585635` are superseded) on an **English** Windows 10/11 PC.
Read the active run sheet and task brief from the docs head on `origin/pilot/integration`; the
checked-out `421070b` tree carries an older docs copy (`docs_recovery/GATE_FREEZE.md`).
Hard stop: 18:00 on Tue 2026-12-22.

- **User 2 (`@AzerNaouai`):** run G2 (`docs/RUN_SHEET_G2.md` + `tasks/TASK-025.md`: Notepad
  tour, `Edit` click #96, refusals, 150%, kill switch) and post the record; G4 is withdrawn, do not
  run it; recruit 2 G5 participants now and observe P1–P2 after G2 is read (only a flow you did not
  write); hand over the record list by 17:00 on 2026-12-22. If a gate fails, take at most one fix
  round and ask a non-author to re-run it.
- **User 3 (`@Hedi-Choukeni`):** today run G3 in parallel (`docs/RUN_SHEET_G3.md` +
  `tasks/TASK-026.md`: editor setup, baseline, rename, repair panel, `Ctrl+Alt+P` on the row,
  refusals, retry, skipped prior step, history, restart, stale target, evidence helper); keep
  PR #112 fresh; recruit 2 G5 participants now and observe P3–P4 after G2 is read; keep #112
  ready for the decision. If a gate fails, take at most one fix round and ask a non-author to
  re-run it.
- **Owner (User 1):** read each record within 2 hours, update the gate rows and `EVIDENCE.md`
  only from read records, review/approve #112 as code owner when the head is green and records
  support it, fill the G5 decision from the rows, and write the dated release decision by 17:00
  on 2026-12-22. The owner does not run G2–G5 as evidence. The owner PC is French (`fr-FR`), so
  the G4 Calculator harness stopped at `seven` (`Calculatrice` title); use an English Windows
  PC. No gate row moves without a record from an independent runner.

## Earlier role notes (historical; superseded by the section above)

### Gate sprint (closed 2026-12-17; next window from `e3e6c70`)

The 2026-12-14 → 2026-12-17 sprint closed with no gate record (see `D4_RELEASE_DECISION.md`).
`docs_recovery/GATE_SPRINT_PLAN.md` is the historical plan (its freeze was `1ef35e1`); the
current freeze is `e3e6c70`, and the run sheets + TASK-025/026 carry the detached checkout.
Rules in `AGENTS.md` (Gate run rules) and `docs/COLLABORATOR.md` still apply: independent
runner only, head freeze, one fix round per gate, only the owner moves a gate row, and the
floor is set by G5's real sessions, never by skipping.

- **Open PRs:** `docs_recovery/REVIEW_QUEUE_2026-12-14.md` lists all six with the targeted test
  run from today and the one decision each needs (triage, not review). `#113`/`#115`/`#116` fail
  `pr-guards` structurally on owner-only paths; `#110` would overwrite `tasks/TASK-025.md` and add
  a second G4 sheet; `#114` overclaims one regenerated capture.
- **Run sheets:** `docs/RUN_SHEET_G2.md`, `G3` and `G4` now name the frozen hash and the detached
  checkout, so a runner cannot test the wrong head by accident.

- **User 1:** D1 reviews handled and the head frozen; D2 read the records, update
  `EVIDENCE.md` and the gate rows; D3 decision pack and the collaborator release PR;
  D4 approve/merge, G5 decision, retrospective.
- **User 2:** D1 review PR #111 then run G2; D2 run G4; D3 policy answers; D4 retro.
- **User 3:** D1 review PR #111 then run G3; D2 G4 runner or capture pack; D3 capture
  pack; D4 retro.

The numbered assignments in the three sections below still apply outside the sprint window.

### User 2 (`@AzerNaouai`)

1. **Repair loop — review, then run G3:** `08fc3d7` adds `ui/pages/repair.py` on top of the
   retry backend. Review `retry_from_step`'s refusal order, the panel's approval call, and the
   new `allowed_root` passthrough and the close/navigation ownership fix; then run
   `docs/RUN_SHEET_G3.md` on your own desktop. The stack is published and merged (PR #109 ->
   `31d5b75`, now on `pilot/integration`), so it can be reviewed there; no push is owed. Do not
   call G3 from the fake harness output.
2. **#96 provider fallback is merged, verification still owed:** #102 (`c53f90a`) allows the
   existing verified centre fallback for `Edit`/`Document` and keeps the refusal for other
   non-invokable controls. It has no independent real-desktop run yet, so #96 stays open until a
   clean Notepad `Edit` click is verified. Do not edit the harness; TASK-024 is owner-side.
3. **Issue #53: resolved.** Your P0-08 implementation (PR #91) went beyond the owner fixes and
   merged via #93 (`46366b2`). Owner L0 verification: four contracted tests pass; targeted suites
   `187 passed, 1 skipped`; `g1_review.py` exit 0; local full suite `1311 passed, 6 skipped`.
4. **Defects #56, #57 and #60: fixed and closed** by #91/#93. Regression coverage lives in
   `tests/test_recording_provider.py`, `tests/test_safety_class.py` and `tests/test_workflow.py`.
5. **Provider methods: done** in PR #85 (`a7f6d75`). `accept_f1.py --fake` reports PASS with
   `acceptance_claim: false`; the real F1 tour on Character Map also passed but is harness evidence
   only. A real G2 tour is still not called.
6. **P0-05 (PR #69, merged `6c3cda2`):** independently rerun the two L0 tests and the opt-in Calculator test. The owner reran `scripts/p0_05_review.py` on 2026-12-07 (L0 `2 passed`, L2 `1 passed in 5.60s`, exit 0), but that is still an owner run. P0-05 stays Partial until you or the human owner confirm it on the tracking issue.
7. **PR #61:** closed as superseded on 2026-12-06. Its UIA fix and opt-in test are already on `pilot/integration`; its only unique commit edited the owner-only append-only log. Do not reopen it or merge it to `main`.
8. **#71:** review the test-only timing fix merged as `5df5127` (0.5 s -> 2.0 s in the two timed-out-agent tests; assertions unchanged). It removes a Windows flake; no product code changed.

### User 3 (`@Hedi-Choukeni`)

1. **No open PR required right now:** the #44 mapping + replay integration merged via PR #85
   (`a7f6d75`), and the U3-6 review page merged via PR #87 (`d63e691`) after the owner review — all
   three checks were green on `ed9e0ff`. Thank you.
2. **U3-12 evidence branch:** the extra activity/consent captures and U3 summary are preserved on
   `pilot/u3-evidence` and need their own task brief before they can merge; do not mix them into
   U3-6.
3. **U3-8/U3-9 are implemented; the independent run is what is missing:** `08fc3d7` adds the
   repair panel (`ui/pages/repair.py`) and the Activity entry point; linked history is shown in the
   panel. Review the panel's copy and states against `docs/RUN_SHEET_G3.md`; if a signature is
   missing, write the mismatch on #41 instead of faking a retry. `recorder/` is owner-only for
   `pr-guards`. Update the stale #41 checklist.

### User 1 / owner

1. G1 is **Passed** (2026-12-06); #50 and #74 are closed, and #53/#56/#57/#60 are fixed. The next
   engine item is **TASK-023** (retry/repair backend); do not write it yourself. Integrate User 2's
   branch through an owner review branch and disclose that you only resolved conflicts.
2. Release scope: `main` was released once as `c0561d3` (PR #86, owner-approved). Further
   `pilot/integration` -> `main` releases need a new, separately reviewed PR; branch protection
   still requires a code-owner approval, so ask a collaborator to open it. Never admin-merge.
3. A3 is proven for the controlled window (`1 passed in 11.71s`, 2026-12-04). P0-05 has a narrow
   scripted Calculator L2 proof (PR #69) and an owner rerun on 2026-12-07 (L0 `2 passed`, L2
   `1 passed in 5.60s`, exit 0), but stays Partial until User 2 or the human owner confirms it. The
   next proof is a full external application under G2, not a repeat of the controlled test.
4. P0-13 is recorded as Passed (L1 + L2): one-folder build, isolated `--data-dir` smoke test, and
   viewed 100%/150% captures. This is packaging evidence only; it does not call a gate.
5. **G2 status:** the 2026-12-07 attempt was blocked before any input; the TASK-024 harness
   rework then ran a real F1 tour on Character Map (`status: PASS`, run `SUCCEEDED`, exit 0), so
   the tour blocker is fixed. The #96 fallback is merged (#102), but the click still needs an
   independent real-desktop Notepad `Edit` run before the issue closes. G2 remains **not called**;
   the owner may decide on the call only after that run. Do not kill or close the person's open
   Notepad to make a title match.
6. After G2, run the independent F1 real-desktop tour and record L3 evidence. Do not record F1
   evidence before G2.
7. On every merge, rerun the full suite and both probes; do not accept fake-mode output as real-desktop evidence.

### Human owner

- Can perform the #50 review instead of User 2, but must actually run the five-step checklist
  (including `scripts/g1_review.py`), read the diff, and record the exact output.
- The only person who ticks the Definition-of-Done boxes.

## Commands to resume

Run these from a native Windows shell (PowerShell). Starting Windows Python from WSL through
`cmd.exe /c` hangs or crashes at Qt initialisation (`docs/known_limits.md`).

```bash
git fetch origin
git switch pilot/integration
git pull --ff-only
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe scripts/probe_policy_bypass.py
./.venv/Scripts/python.exe scripts/probe_consent.py
./.venv/Scripts/python.exe scripts/accept_f1.py --fake --scratch-root /tmp/opencode/acc_f1
./.venv/Scripts/python.exe scripts/accept_repair.py --fake --scratch-root /tmp/opencode/acc_repair
```

Then check the live state, because this table goes stale:

```bash
gh issue list --state open
gh pr list --state open
```

## Rules that must not be broken

- No direct commits to `main`. Publish through a branch and PR; no admin merge or bypass.
- Owner-only paths: `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `.github/`, `ui/styles/__init__.py`, `docs/ai_engineering_log.md`, `scripts/verify.ps1`, `scripts/check_log_append_only.py`.
- User 1 does not write engine, recorder or UI code. Owner-authored fixes must be disclosed and reviewed by someone else.
- A fake harness run always carries `acceptance_claim: false`. No real-desktop claim without a real run.
- A gate is not called early. No F1 evidence before G2; no repair evidence before G3.
- Do not weaken, delete or skip a failing test to get green.

## Defects resolved in P0-08 completion (2026-12-07)

- **#56** — smart-replay operational errors are now FAILED steps, retry-bounded and persisted
  (fixed by #91/#93).
- **#57** — `classify_safety` reads `RawDraftAction.source_event`; Save is `REVERSIBLE`, focus is
  `READ_ONLY` (fixed by #91/#93).
- **#60** — `PRESS_KEYS` is key-aware: delete/backspace and refused combinations stop; normal
  shortcuts stay reversible (fixed by #91/#93).

Follow-up found in owner review: the READ_ONLY-on-a-state-changing-kind refusal covers the
deterministic paths; smart replay relies on the resolver policy for those steps, so a hand-edited
workflow that mislabels a click READ_ONLY is not separately rejected there.

## Known gaps / risks

- The five new step kinds dispatch to real provider methods since `a7f6d75` (PR #85);
  `engine/workflow.py` maps them to `scroll_element` / `press_keys` / etc. and a missing provider
  method still fails closed with `INCONCLUSIVE`. What is unproven is the **real-desktop** tour, not
  the dispatch: no external application has been driven end to end (G2).
- The repair loop is proven with tests and inert adapters only. The pick mode has never read a
  real control through the panel, and no retry has run on a real desktop: G3 needs
  `docs/RUN_SHEET_G3.md` run by someone who did not write the panel. Closing the window now cancels
  and joins a live retry (`56d0b19`), and a saved target is restored after restart only while its
  fingerprint matches (`57bf7cf`), but both are tests-only too.
- The #102 centre-click fallback now verifies the window under the computed point and refuses a
  covered or unreadable point (`integrations/windows_desktop.py`, tests only). G2 should confirm it
  does not refuse an ordinary `Edit` click; a false refusal would be a regression.
- The opt-in smart-replay test passes against a controlled local Qt window (A3). No external
  application has been driven, so G2 and F1 remain unproven.
- No gate acceptance, packaged-build check or demand interview has been done.
- `tests/test_desktop_engine.py:174` emits a pre-existing `SyntaxWarning`; it is not a PR #52 regression.
- #71 (Windows agent-timeout flake) is fixed test-only in `5df5127`; User 2 should review the
  timing change. The product timeout path itself is unchanged.
- #74 is **fixed and closed**: `DesktopApproval` is no longer directly constructible, forged
  approvals are rejected, and the fix merged as `2411c32` (PR #79) before G1 passed on 2026-12-06.
- Working tree noise that predates this work: `ui/pages/home.py` line endings and `tmp/`.
  `tasks/TASK-005.md` and `tasks/TASK-006.md` were committed on 2026-12-14 as repaired briefs.
- **Local launch / full-suite hang (root cause found 2026-12-07):** starting Windows Python through
  `cmd.exe /c` from WSL hangs or crashes (exit 9 = `0xC0000409`) at Qt initialisation. The same app
  and full suite work when started from PowerShell: `--smoke-test` exit 0, `--diagnose` and
  `--screenshot` for `home` and `automations` exit 0, and the full suite is
  `1196 passed, 6 skipped in 178.23s` (exit 0) on `d63e691`. Use PowerShell for local runs; CI
  remains the gate evidence. The earlier PR #85 CI crash was a one-off; its rerun
  (`47687623344`) was green and #85 merged as `a7f6d75`.

## If work stops mid-step

Do not call a gate from partial work. Commit the documentation/evidence on a branch, open a PR into
`pilot/integration`, and leave the branch name and observed output in this file or in `DAILY_LOG.md`.
The next agent should start from the merged integration branch, not from an unmerged local branch.

## Update protocol (required)

After every meaningful PR/session, update before merge/handoff:
- this file (`HANDOFF.md`): date, head, gate/blocker, next actions, verification table;
- `docs_recovery/RESUME.md`: current-state block and head;
- `docs_recovery/EVIDENCE.md`: only when real evidence exists (no fake gate acceptance);
- `docs/STATE.md` / `docs/PLAN.md`: when capabilities/defects/plan status change;
- `docs_recovery/DAILY_LOG.md` and `docs/ai_engineering_log.md`: append-only.

Do not commit local-only scratch (`tmp/`, `shots/tmp/`) or unrelated worktree dirt
(`ui/pages/home.py`, `tasks/TASK-005.md`, `tasks/TASK-006.md` unless intentionally part of the PR).
