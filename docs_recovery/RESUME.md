# Resume here (for any coding agent)

Status: current
Last verified: 2026-12-21 (G2 frozen-head docs) on `pilot/integration` (code head `e3e6c70`; suite `1412 passed, 6 skipped` on 2026-12-17; #111/#125/#126/#129 merged; issue #132 resolved; TASK-028 QA Framework authorized; PR #112 open, release DEFER; G2-G5 not called; 5-day handover plan active)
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

## Current state (2026-12-21)

- **5-day handover window (2026-12-18 → 2026-12-22):** Users 2 and 3 take the remaining work
  because the contribution is uneven (owner 593 of 656 non-merge commits, 90.4%, including 99
  owner-instructed AI co-authored commits; User 3 54, User 2 7, Copilot-author 2). The full
  day-by-day split and rules are in `docs_recovery/NEXT_WINDOW_PLAN.md`; the short list is at
  the top of `docs_recovery/USER2_TASKS.md` and `docs_recovery/USER3_TASKS.md` and in
  `HANDOFF.md` "Next window assignments".
- **Code unchanged:** `pilot/integration` code head is still `e3e6c70` (#111/#125/#126/#129
  merged; only #112, the release to `main`, stays open). Pre-check on `e3e6c70`: full suite
  `1412 passed, 6 skipped`, Ruff clean, four fake harnesses `PASS` with
  `acceptance_claim: false`, real-Windows UI audit `total: 0`.
- **G2 docs unblocked (2026-12-21):** issue #132 is resolved. `e3e6c70` is the authoritative
  gate code head; active run sheets and TASK-025/026 say to read the sheet and brief from the
  docs head on `origin/pilot/integration`, not from the checked-out frozen tree
  (`docs_recovery/GATE_FREEZE.md`, guard `tests/test_gate_freeze_docs.py`). G2 baseline on
  `e3e6c70`: `1412 passed, 6 skipped`; three fake harnesses `PASS` with `acceptance_claim:
  false`. QA Framework v1.1/v1.2 local stacked work is authorized by `tasks/TASK-028.md` but
  not pushed; no gate called.
- **Gates:** no independent runner posted a record; **G2, G3, G4, G5 remain not called**. Written
  D4 decision (`docs_recovery/D4_RELEASE_DECISION.md`): **G5 DEFER** (0 participants) and
  **release DEFER** (#112 unmerged). The run sheets and TASK-025/026 point at `e3e6c70`.
- **QA Framework:** `tasks/TASK-028.md` authorizes the v1.1/v1.2 stacked PRs (baseline,
  evidence integrity, Git attribution, JUnit parser hardening, protected CI/test changes); the
  branches stay local until the brief is on `pilot/integration`.
- **New roles in this window:** Users 2/3 run G2/G3/G4, book and observe G5 sessions (P1–P4),
  and keep #112 fresh. The owner reads records, updates the gate rows/`EVIDENCE.md`, reviews as
  code owner and writes the final decision. Post records and daily lines on PR #112.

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
