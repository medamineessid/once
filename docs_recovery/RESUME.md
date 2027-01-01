# Resume here (for any coding agent)

Status: current
Last verified: 2027-01-01 (2026-12-30 owner steps recorded: temporary merge rights on `main` to 2027-01-03, PR #157 review `REQUEST CHANGES`, PR #154/#155 merged by User 2; major vs routine owner attention rule added; standing cross-review policy, increased daily load, delegation and fixed owner window; G2 re-frozen at `ad54891`; status comparisons read the engine enums; scan triaged; balanced lanes set) on `pilot/integration` (code head `ad54891`, last code commit `c87bdf4`; PR #153 merge `943812a`; PR #152 merge `2978378`; gate-frozen head `ad54891`; G3 **Passed 2026-12-29** on `ad54891` (2026-12-22 pass on `421070b`); G4 withdrawn; G2 not called; G5 DEFER; release DEFER)
Owner: owner

> **Coding agents — load notice (2026-12-28).** The owner raised the daily load to meet the
> release deadline and made cross-review a standing duty. Until the owner says stop, User 2
> (`@AzerNaouai`) and User 3 (`@Hedi-Choukeni`) review each other's work for **everything** they
> do: one verdict per item per `docs/REVIEW_PROMPT.md`, within one working day, on the PR or on
> PR #112. Each user's daily minimum: two owner-queue verdicts per working day (safety item
> first) until the queue is done; one cross-review verdict on the other user's new work; one
> step on the lane gate/blocker; the daily line on PR #112 by 18:00. A missed daily minimum is
> a blocker. Read `docs_recovery/REVIEW_QUEUE_2026-12-26.md` first; brief `tasks/TASK-043.md`.
> Never write a verdict for your own user's work. A cross-review verdict is not a gate record.
> From 2026-12-28 the owner stops writing product code and normal docs and keeps the gate
> role (TASK-044). Start your lane work without the owner; the owner-only list (gate rows,
> `STATE.md`, `EVIDENCE.md`, `GATE_FREEZE.md`, merges into `pilot/integration`, the release,
> `AGENTS.md`) waits for the owner window: one 60-minute window each working day at 17:00.
> Gates first: no new code push to `pilot/integration` while a gate run is in flight.
> Owner attention rule (2026-12-29, TASK-045): the owner keeps all ownership and wants only
> the major items. Routine work — a new task brief, `qa/` and `tests/`, routine docs, sync
> lines in `STATE.md`/`PLAN.md`, an append to the log — needs no owner step: one
> cross-review `APPROVE` from the other user plus green `CI` and `pr-guards` is enough, and
> the author or the reviewer merges it into `pilot/integration` (never `main`). Major items
> (any PR to `main`; product code; `.github/`, guard and verification scripts; dependencies;
> `AGENTS.md`, run sheets, `EVIDENCE.md`, `GATE_FREEZE.md`, the gate table, gate rows;
> deadline and daily minimum) wait for the owner window. Full lists in
> `docs_recovery/REVIEW_QUEUE_2026-12-26.md`.
>
> **Document-every-step rule (2026-12-29, owner decision, TASK-047):** every
> step — planning, edit, test run, failed attempt, decision, review, gate run,
> PR and merge — is written down in the same session with what was done, why,
> the exact command or action, the real result and the next step. Every GitHub
> issue you open, comment on, label or close states the reason, the evidence
> and the next step in the issue and in the repo record. An undocumented step is
> not finished; append-only logs keep their old lines.

Read this first when taking over with zero context.

## Read order

1. `docs_recovery/HANDOFF.md` — **live state**: current head, blockers, who does what next.
2. `docs_recovery/EVIDENCE.md` — what is actually proven (L0-L3) and what is not.
3. `docs/STATE.md` — owner summary of capabilities/defects.
4. `docs/PLAN.md` — short plan/status table.
5. `AGENTS.md` — rules and safety invariants.

## Resume commands

```bash
git fetch origin
git switch pilot/integration
git pull --ff-only
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe scripts/g1_review.py
./.venv/Scripts/python.exe scripts/probe_policy_bypass.py
./.venv/Scripts/python.exe scripts/probe_consent.py
```

## Current state (2026-12-29)

- **2026-12-30 / 2027-01-01 owner state:** temporary merge rights on `main` (`required_approving_review_count: 0`, `require_code_owner_reviews: false`, end 2027-01-03; required `CI` and conversation resolution still apply; restore with `tmp/restore-main-review.sh`). Owner code-owner review of PR #157 `REQUEST CHANGES` (process only: task brief, `Task:` line, User 3 cross-review, owner-only paths; focused tests `42 passed`; Ruff clean). PR #154 (`9aec6d7`) and PR #155 (`bbec926`) merged by User 2 on 2026-12-30. On 2027-01-01 the owner agent pulled `pilot/integration` to `bbec926` and recorded the 2026-12-30 steps in the repo docs. PR #112 `OPEN`, `MERGEABLE`, `CLEAN`, no reviews, release DEFER (G2 no record on `ad54891`); PR #157 `OPEN`, `CHANGES_REQUESTED`; issue #143 `OPEN`; `main` protection restore due 2027-01-03. No product code changed; no gate row moved. On 2027-01-01 User 3 posted the PR #157 cross-review `REQUEST CHANGES` for process only (`8283075601`), daily lines on PR #112 (`8283087843`, `8284253844`), nudges to User 2 (`8284124820`, `8284125763`), and routine docs PR #158 (`5a3f9af`, local `pr-guards` 0 failures, awaits User 2 cross-review `APPROVE`); the U3-11 live-session checklist/evidence template was prepared locally outside the repo and remains unrun (`not verified`).
- **2026-12-29 owner check (TASK-045 follow-up):** PR #154 (`ui/`, `18a50ee`) got the owner
  code-owner review `APPROVE` (CI, pr-guards, Sonar pass; six captures viewed; focused tests
  `17 passed`); merge waits for User 2's peer review and the G2 record on `ad54891`. G3
  re-run record on `ad54891` complete, owner call pending. PR #112 is `DIRTY` (conflicts in
  `README.md`, `docs/README.md`, `docs/ai_engineering_log.md` with `main` `b1bc1a0`); release
  DEFER. Review-queue record table filled for User 3 R1–R7. Owner call later on 2026-12-29:
  G3 **Passed on `ad54891`** from the 2026-12-26 re-run record; G5 observer answer: User 3
  cannot observe P3–P4, no eligible team observer, G5 stays DEFER; G2 not called.
- **2026-12-29 major vs routine (TASK-045):** the owner keeps all ownership (`CODEOWNERS`,
  `main` protection, gate rows, release decision, `AGENTS.md`) and wants only the major
  items at the 17:00 window: any PR to `main`, product code, `.github/` and guard/verify
  scripts, dependencies, rules and gate state, deadlines. Routine work (task briefs, `qa/`
  and `tests/`, routine docs, sync lines in `STATE.md`/`PLAN.md`, an append to the log)
  needs no owner step: one cross-review `APPROVE` plus green `CI` and `pr-guards`, merged
  into `pilot/integration` by the author or the reviewer. `scripts/check_pr_guards.py` no
  longer lists the log as owner-only; `CODEOWNERS` and the append-only check are unchanged.
  PR #156 is major as it stands (base `main`, CI change); its routine part moves to a PR
  against `pilot/integration`. Brief `tasks/TASK-045.md`; no gate row moved.
- **2026-12-28 delegation and fixed owner window (TASK-044):** the owner stops writing product
  code and normal docs and keeps the gate role (reads records, moves gate rows, approves merges
  into `pilot/integration`, decides the release). User 2 and User 3 decide alone: order of
  work, branches, their own task briefs, gate runs and verdicts, one fix round if the fix is in
  their lane. Owner-only list and the one 60-minute owner window each working day at 17:00
  (same clock as the 18:00 daily line): `docs_recovery/REVIEW_QUEUE_2026-12-26.md`; brief
  `tasks/TASK-044.md`. Guardrails: gates first (no new code push while a gate run is in
  flight), the fix author never runs or reviews that gate, one fix round per gate. Not a gate
  record; no gate row moved.
- **2026-12-28 standing cross-review and increased daily load (TASK-043):** until the owner says stop, User 2 and User 3 review each other's work for everything they do (every PR, commit, brief, doc change, gate record and verdict; one verdict per item within one working day) and each raises their daily target: two owner-queue verdicts per working day (safety item first), one cross-review verdict on the other user's new work, one lane gate/blocker step and the daily line on PR #112 by 18:00. Rules, daily load table and coding-agent notice: `docs_recovery/REVIEW_QUEUE_2026-12-26.md`; brief `tasks/TASK-043.md`; both task files, the balance plan and `HANDOFF.md` updated. Not a gate record; no gate row moved.
- **2026-12-26 human review queue (TASK-042):** the owner's work since 2026-12-17 is assigned for human review in `docs_recovery/REVIEW_QUEUE_2026-12-26.md`: User 2 = 8 items (engine, safety/approval gate, controller, QA/CI, defect scan, gate-head docs, QA-stack owner fixes); User 3 = 7 items (recorder/drafts, recording service and launcher, UI confirmation checkboxes, modal cleanup, status enums, balance-plan docs). One verdict comment per item on PR #112; a verdict is not a gate record. The log's `Human review:` lines stay blank because the log is append-only. Review requested from User 2 on PR #154 and PR #112.
- **2026-12-26 balanced lanes (TASK-041):** remaining work is re-split for equal difficulty in `docs_recovery/BALANCE_PLAN_2026-12-26.md`: User 2 = G2 on `ad54891`, #143 start data from own PC, peer review of PR #154, G5 P1–P2; User 3 = G3 **re-run on `ad54891` required before release**, #143 clean-PC start check, PR #154 rebase (remove the `tasks/TASK-039.md` collision), peer review of `c87bdf4`, G5 P3–P4. G3 stays Passed on `421070b` only; no gate row moved; PR #112 stays open (release DEFER); no product code changed.
- **2026-12-26 G2 re-frozen at `ad54891` (TASK-040):** `421070b` cannot finish `docs/RUN_SHEET_G2.md` (close always refused, second recording blocked, wait/typing merge missing). Use `ad54891`; discard `6585635` and `421070b`. G3 stays Passed on `421070b` only. Status comparisons now read `WorkflowStatus`/`StepStatus`; scan hits 9 -> 2 accepted; mypy/mutmut and PR #112 deferred. Details in `docs_recovery/HANDOFF.md` and `docs/defect-analysis.md`.
- **2026-12-24 PR #152 merged; stale docs fixed; 12 task issues closed:** PR #152 merged `fix/confirm-destructive-step-2026-12-23` into `pilot/integration` as `2978378` after CI run `51566957515`, SonarCloud and pr-guards passed (first CI run failed on the log gate against `origin/main`, fixed in `TASK-036`/`e82d986`); stale `docs/gaps-and-risks.md` and `docs/known_limits.md` updated; issues #15–#19 and #20–#26 closed with evidence comments (open: #33, #34, #41, #96, #143); local full verify `1675 passed, 6 skipped`. Real desktop not re-run; no gate moved; PR #112 open/DIRTY (release DEFER).
- **2026-12-23 (later 3) destructive confirmation, pacing and failure step name (branch `fix/confirm-destructive-step-2026-12-23`, commits `ce86190`/`61ad55f`, merged with `pilot/integration` `6ba87f4`; PR to `pilot/integration` pending; brief `tasks/TASK-035.md`):** runs `ec5b328b` and `af8a2a2c` failed at step 3 `Close Notepad` after visible typing because `CLOSE_APPLICATION` is `DESTRUCTIVE` and the runner had no per-run confirmation. `approve_desktop_workflow(..., confirmed_destructive_steps=...)` now stores confirmed step ids on the `DesktopApproval` only; the editor, My automations and repair panels require explicit checkboxes for those steps; editor approval details use plain words; the failure banner names the failed step and reason; `DESKTOP_STEP_PACING_SECONDS = 0.6` pauses between successful visible desktop steps. Final full suite `1674 passed, 6 skipped in 195.89s`; targeted UI tests `49 passed`; editor layout tests `88 passed` after wrapping the editor in `ScrollPage` and splitting its actions into two rows (found at 960×600); Ruff clean; captures at 960×600, 1280×800, 1600×1000 and 150% viewed. Tests only plus own screen captures; docs tests `63 passed`, both append-only logs PASS, `docs/STATE.md` 78 lines. Old workflows are unchanged. Next real-desktop check (not verified yet): close the old Once process, start Once again with `Once.cmd` or the Desktop shortcut, open the saved automation, press Run, tick the `Close Notepad` confirmation, press **Approve and run**. Freeze `421070b`.
- **2026-12-23 (later 2) Notepad typing fix (branch `fix/notepad-typing-2026-12-23`, brief `tasks/TASK-034.md`):** runs `8b770aae` and `35414570` launched Notepad and then failed at the first `TYPE_TEXT` with `could not be found in the current view` because smart replay (enabled in the owner's `smart-replay.json`) looked for the window before it appeared; slow typing also split `hello im alive` into four type steps with changing titles. `controller/service.py::desktop_smart_replay_step` now adds a bounded 5 s `ELEMENT_PRESENT` wait to a descriptor step with no wait budget; `ai/provider.py` merges adjacent `TEXT_INPUT` chunks on one control/application into one step with the first window title and joined text. Targeted tests `49 passed`, ruff clean; the real recording maps to 3 steps and resolves on Notepad (`RESOLVED`). Tests only; real desktop not re-run. Old saved `Recorded task draft` still has the four split type steps: delete and re-record. No gate called or moved; freeze `421070b`.
- **2026-12-23 (later) second recording fix + easy launcher (branch `fix/recording-restart-launcher-2026-12-23`, brief `tasks/TASK-033.md`):** `RecordingService.stop()` now clears its `_stopping` flag in `finally`, so the next **Start recording** works without restarting Once. New `Once.cmd` (double-click, `pythonw.exe app.py`, clear message when `.venv` is missing), old `run-shell.bat` delegates to it, `.gitattributes` adds `*.cmd text eol=crlf`, and a Windows shortcut `Once.lnk` was created on the owner's Desktop pointing to the repo `.venv\Scripts\pythonw.exe app.py`. Regression tests: `tests/test_recording_service.py`, `tests/test_shell.py`, `tests/test_launcher.py`. Local targeted tests `42 passed`, docs tests `63 passed`, ruff clean, `pythonw` smoke exit 0, `Once.cmd` smoke logged `Once started`. Tests only; real-desktop confirmation pending. No gate called or moved; freeze remains `421070b`.
- **2026-12-23 PR #145 and PR #146 merged:** code head is `538f211` (PR #146 merge of fix
  `dc29469`, brief `tasks/TASK-032.md`); PR #145 merged as `9c1e730`. Both passed CI, `pr-guards`
  and SonarCloud; local `pilot/integration` pulled to `538f211`, smoke `--smoke-test` exit 0,
  targeted tests `108 passed`, docs tests `63 passed`. Owner practice on French Windows 11
  failed because both saved drafts began with `FOCUS_WINDOW` on `SearchHost.exe` `Rechercher`
  (the Windows key is never recorded); the fix filters transient shell noise, redundant focus
  and post-close clicks from local and cloud drafts and removes the cloud-draft override. Tests
  only; no real-desktop replay yet. Old saved workflows still need delete and re-record.
  Gate-frozen code head stays `421070b`; a future G2 needs a new owner freeze. Details:
  `docs/recording-walkthrough.md`.
- **Frozen code head `ad54891`** (`ad548918de213dd283a82813158cd58f937bcb20`, last code commit
  `c87bdf4`; re-frozen 2026-12-26; superseded `421070b`, `6585635`, `e3e6c70`, `fed15d9` and
  `1ef35e1` before any gate run; `docs_recovery/GATE_FREEZE.md`). G3 stays **Passed 2026-12-22**
  on `421070b`; the repair panels changed after it, so a G3 re-run on `ad54891` is an owner
  release decision. Older bullet: PR #140 (`421070b`) was owner-authored (AI-assisted; disclosed,
  not independent gate evidence) and fixed User 3's remaining 2026-12-21 G3 blocker: a
  visual-editor kind change now re-derives the step safety class with `classify_safety`, so an
  editor-built `CLICK_UI_ELEMENT` step runs (`tasks/TASK-030.md`).
- **QA Framework merged:** PR #139 (`6fa983a`) integrated User 2's #136/#137/#138 stack plus
  owner SonarCloud fixes `c8678fc` (S5863 reliability bug; duplicated test fixture moved to
  `tests/qa_helpers.py`). CI, pr-guards and SonarCloud passed (quality gate OK, reliability A,
  0.6% new-code duplication). Test tooling only; no gate called.
- **Verification on `421070b`** (owner checks only): full suite `1655 passed, 6 skipped in
  169.75s`; Ruff format/check clean; four `accept_*.py --fake` `PASS` with
  `acceptance_claim: false`; `probe_policy_bypass.py` `REFUSED`; `probe_consent.py` `0 network
  calls / 1 network call`; `g1_review.py` exit 0. No real-desktop run.
- **Acceleration plan (2026-12-21):** `docs_recovery/ACCELERATION_PLAN_2026-12-21.md` — G2
  (User 2) and G3 (User 3) run in parallel on `421070b` (read sheets/briefs from
  `origin/pilot/integration`, not the frozen tree); G4 follows G2 in the same sitting or by
  another independent runner; G5 sessions after the G2 record is read; owner reads records
  within 2 hours and writes the dated decision by 17:00 on 2026-12-22. Hard stop 18:00.
- **G3 Passed 2026-12-22:** User 3 posted the G3 sheet record on PR #112 at 12:45 UTC on frozen
  `421070b` (corrected 13:31 UTC: local suite `1655 passed, 6 skipped`). Record: baseline
  `ba73c888` SUCCEEDED; renamed-target run `0003305e` FAILED; retry `96536fbd` SUCCEEDED with
  step 1 `SKIPPED` / `Not repeated: completed in an earlier run.` and `override_applied=step-2`;
  restart restore and stale-target refusal verified. The owner read it on 2026-12-22 and called
  **G3 PASS**, with the basis that User 3 did not author the repair panel/backend, pick mode,
  override storage or history UI and `d9699ca` is an approved-override safety guard in the shared
  approval gate. Gate row and `EVIDENCE.md` updated.
- **G4 withdrawn (owner decision 2026-12-21, PR #112):** no eligible independent runner (all
  three team members authored files on the tested path; the owner cannot self-clear); the
  Calculator harness also has a Windows 10 `CalculatorResults` mismatch recorded as a harness
  defect.
- **Gates:** G3 **Passed 2026-12-22**; G2 **not called** (no record); G4 **withdrawn**; G5
  **DEFER** (0 participants; "G2 record read" precondition unmet). Written D4 decision
  (`docs_recovery/D4_RELEASE_DECISION.md`): **G5 DEFER** and **release DEFER** (#112 unmerged;
  conditions 2, 4, 5 open). PR #112 head `1efa211` is green on CI, pr-guards and SonarCloud.
- **Other current items:** `tasks/TASK-030.md` records the G3 editor safety fix; issue #132
  resolved; posts records and daily lines on PR #112.

## Previous state (2026-12-14)

- **Docs pass on `feat/ui-audit-harness`:** head `3ef6d21` is green (CI, `pr-guards`,
  SonarCloud) and clean. Personal data was neutralised in tracked docs, captures and
  probes; residuals are in `docs/known_limits.md`. `README.md`, `TASK-005` and `TASK-006`
  were repaired. (That 2026-12-14 snapshot had PR #111 at 0 reviews and the freeze at
  `1ef35e1`; both changed on 2026-12-17 above.)
- `origin/pilot/integration` @ `56d732a`: the repair stack before the audit branch. The 14 repair commits were
  pushed on 2026-12-09 as a fast-forward of `5008f39`, and **PR #109 merged** as `31d5b75` (review
  commits `ad40b84`, `3e9ad63`, `2184fa8`, `1062d7b`, `8ce8d6d`); plan and checks in
  `docs/integration-publish-plan.md`. Run `git log -1 --oneline` for the live head.
  `pytest -q` on this stack: `1381 passed, 6 skipped`. SonarCloud reports 0 open new-code issues and
  `new_reliability_rating=1.0` (A). **CI now runs on pushes to `pilot/integration`** as well as
  `main` and pull requests; the merge commit's push run `48245596926` passed in 6m18s.
- **UI audit harness (TASK-007) is on the pushed `feat/ui-audit-harness` and now passes:** 13
  tests; the real-platform audit (3 scales × 3 sizes) reports 0 findings. The two real defects it
  found are fixed (parameter dialog buttons, details title), and the 1280x800 list/label overlap plus
  the 1.68:1 running-row button turned out to be harness measurements (a hidden stacked page and an
  unsettled layout), now fixed in the audit itself. `--scale`/`--offscreen` really apply. Draft PR
  #12 is superseded by this branch. Full suite `1395 passed, 6 skipped`.
- **G2 and G3 are ready and assigned, neither is called:** G2 → User 2 (`tasks/TASK-025.md`,
  `docs/RUN_SHEET_G2.md`), G3 → User 3 (`tasks/TASK-026.md`, `docs/RUN_SHEET_G3.md`). All four
  `accept_*.py --fake` runs are `PASS` with `acceptance_claim: false` (wiring only). The reviewer
  records the sheet template in a PR comment; only the owner edits the gate table.
- **Repair loop is implemented:** backend (`d753fbb`), `ui/pages/repair.py` (`08fc3d7`),
  covered-point click refusal (`32be044`), cancellable retry (`7d46884`), live-retry ownership at
  close/navigation (`56d0b19`), and saved-target restore after restart with a stale-target warning
  (`57bf7cf`). A failed run in Activity offers **Repair**; the panel reads the control with
  Ctrl+Alt+P, saves the target for that step, approves the updated workflow and retries from that
  step. Tests and inert-adapter runs only; `accept_repair.py --fake` is `PASS` with
  `acceptance_claim: false`. G3 is **not called**; `docs/RUN_SHEET_G3.md` is the prepared run. G2
  likewise has `docs/RUN_SHEET_G2.md` and is **not called**.
- The 2026-12-08 review PRs are merged: #101 (U3 evidence), #102 (#96 `Edit` fallback), #103
  (dialog fit), #104 (V2/V4), #106 (row overflow/Home hero/V3/V7/V9/V11/V12/D5/D6; integrated via
  #107), and #105 (docs refresh). Final-head full suite `1333 passed, 6 skipped`. None calls a
  gate.
- #96 stays open until an independent real-desktop Notepad `Edit` run confirms the merged #102
  fallback. V10 was not reproduced. G2 is **not called**.
- G1: **Passed 2026-12-06**. User 2 independently reviewed `684b9c0..2411c32` on a clean `4d7dcec`
  tree and recorded PASS on #50 (harness exit 0, both probes green, six named tests, all 13 mutating
  kinds refused, forged approvals rejected). The #74 fix (author `@AzerNaouai`) was independently
  reviewed by User 1 before integration. P0-03 is **Passed**.
- `main` was released once as `c0561d3` (PR #86). A further `pilot/integration` -> `main` release
  needs a new reviewed PR. Measured 2026-12-09: integration is 91 commits ahead, 134 files,
  `+10691/-859`, zero deleted files and no dependency changes — but it does add migration 2
  (`storage/overrides.py` and the overrides/repairs tables), so a release PR must say so. Branch
  protection requires a code-owner approval that only the owner has, so a collaborator must author
  the PR and the owner approves it. Never admin-merge. The ordered plan from here is
  `docs/repair-loop-next-plan.md`.
- User 3 (`@Hedi-Choukeni`): no new branch or PR; `hedi-work` @ `1aa080a` is already an ancestor of
  integration. Issue #41 checklist is stale (U3-10/U3-12 merged). The #44 mapping + replay merged via
  PR #85 and the U3-6 review page via PR #87; U3-8/U3-9 are implemented (`08fc3d7`) and wait on the
  independent G3 run, not on more code.
- P0-05: Partial (independent rerun pending). P0-13: Passed (L1+L2).
- Do not claim real-desktop evidence; do not merge to `main` without the collaborator-authored release PR.

## Local-worktree caveats (may exist; do not commit)

- modified `ui/pages/home.py`
- untracked `tasks/TASK-005.md`, `tasks/TASK-006.md`, `tmp/`
- `shots/tmp/` is ignored local-only evidence

## Update protocol (required after every meaningful PR/session)

Update these files in the same PR as the work:

- `docs_recovery/HANDOFF.md` — change "Last verified", head, gate/blocker status, and "Who does what next".
- `docs_recovery/EVIDENCE.md` — add/adjust only when there is real evidence; never mark gate acceptance without the gate.
- `docs/STATE.md` — update when capabilities/defects change.
- `docs/PLAN.md` — keep short (<=120 lines) and factual.
- `docs_recovery/DAILY_LOG.md` and `docs/ai_engineering_log.md` — append-only records.
- This file (`docs_recovery/RESUME.md`) — update the "Current state" block and head.

If you are unsure, record uncertainty as "not verified" / "Partial" rather than guessing.
