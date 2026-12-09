# Resume here (for any coding agent)

Status: current
Last verified: 2026-12-09 against `origin/pilot/integration` @ `43c0a40` (PR #109 open on its 2 review commits; run `git log -1 --oneline` for the live head)
Owner: owner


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

## Current state (2026-12-08)

- Branch/head when verified: `origin/pilot/integration` @ `43c0a40` — the 14 repair commits were
  pushed on 2026-12-09 as a fast-forward of `5008f39` (plan and checks in
  `docs/integration-publish-plan.md`). **PR #109** (`pilot/repair-loop` -> `pilot/integration`) now
  adds only `ad40b84` and `3e9ad63`; run `git log -1 --oneline` for the live head. Full suite on
  `3e9ad63`: `1381 passed, 6 skipped`. CI, pr-guards and SonarCloud are green (0 open new-code
  issues, reliability A) and the merge state is CLEAN, but the PR is **not merged**. A push to
  `pilot/integration` runs no CI: the workflow triggers on `push` to `main` and on pull requests.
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
- First `main` release: allowed now. `main` is an ancestor and integration is 99 commits ahead with
  no deletions or dependency/storage changes. Branch protection requires a code-owner approval and
  only the owner is a code owner, so a collaborator must open the release PR; the owner approves it.
  Never admin-merge.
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
