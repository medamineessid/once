# State — once

Status: current
Last verified: 2027-01-02 (owner extended the temporary merge rights on `main` from 2027-01-03 to 2027-01-10; 2026-12-30 owner steps recorded: temporary merge rights, owner review of PR #157 `REQUEST CHANGES`, PR #154/#155 merged by User 2; document-every-step rule; PR #112 conflicts resolved; major vs routine owner attention rule; standing cross-review and daily load; delegation and fixed owner window; G2 re-frozen at `ad54891`; status comparisons read the engine enums; scan hits 9 -> 2 accepted; balanced lanes) · `pilot/integration` code head `ad54891` (docs head `0f738c2`)
(PR #153 merge `943812a`; PR #152 merge `2978378`; gate-frozen head `ad54891` `ad548918de213dd283a82813158cd58f937bcb20`; G3 **Passed 2026-12-29** on `ad54891` (2026-12-22 pass on `421070b`); G4 withdrawn; G2 not called; G5 DEFER; release DEFER)
Owner: owner

Owner-only. Updated by the owner in the PR that changes what works, so a fresh
session can continue from the repo alone.

## Last updated

2027-01-02 — Owner decision: the temporary merge rights on `main` are extended from 2027-01-03 to **2027-01-10** (reason: the team still needs the time). `main` protection stays at `required_approving_review_count: 0`, `require_code_owner_reviews: false`, required `CI` and conversation resolution on; restore on 2027-01-10 with `tmp/restore-main-review.sh`. Recorded on PR #112. No product code changed; no gate row moved; no merge to `main`.
2027-01-01 — Owner agent ("do what u can and document every step"): pulled `pilot/integration` to `bbec926` (14 commits; PR #154 `9aec6d7` and PR #155 `bbec926` merged by User 2 on 2026-12-30); recorded the 2026-12-30 owner steps that were missing from the repo docs: temporary merge rights on `main` (`required_approving_review_count: 0`, `require_code_owner_reviews: false`, end 2027-01-03, restore script `tmp/restore-main-review.sh`), owner code-owner review `REQUEST CHANGES` on PR #157 (process only; head `12dd136`), and the PR #112 status comment (`8236374581`). State check: `main` protection still at the temporary values (restore due 2027-01-03); PR #112 `OPEN`, `MERGEABLE`, `CLEAN`, no reviews, release DEFER (G2 no record on `ad54891`); PR #157 `OPEN`, `CHANGES_REQUESTED`, waits on User 2; issue #143 `OPEN`; no new comments since 2026-12-30T22:17Z. No product code changed; no gate row moved; no freeze moved; no merge to `main`.
2026-12-29 — Document-every-step rule (TASK-047) set for everyone: every step and every GitHub issue is written down in the same session; PR #112 conflicts with `main` resolved on `pilot/integration` by merging `main` (README, docs/README, log entry order; docs only, no product code); PR #112 mergeable, release still DEFER (G2 no record).
2026-12-29 (later) — Owner check (TASK-045 follow-up): PR #154 (`ui/`, `18a50ee`) got the owner code-owner review `APPROVE` (CI, pr-guards and Sonar pass; six captures viewed; focused tests `17 passed`); merge waits for User 2's peer review and the G2 record on `ad54891`. G3 re-run record on `ad54891` is complete and waits for the owner call. PR #112 is `DIRTY` (`README.md`, `docs/README.md`, `docs/ai_engineering_log.md` conflict with `main` `b1bc1a0`); release DEFER. G5 still needs the owner answer on observer eligibility. Review-queue record table filled for User 3 R1–R7; no merge. Owner call later on 2026-12-29: G3 **Passed on `ad54891`** from the 2026-12-26 re-run record (row moved in `HANDOFF.md`/`EVIDENCE.md`; no other row moved); G5 observer answer: User 3 cannot observe P3–P4, no eligible team observer, G5 stays DEFER; frozen head `ad54891`; G2 not called; release DEFER.
2026-12-29 — Major vs routine (TASK-045): the owner keeps all ownership (`CODEOWNERS`, `main` protection, gate rows, release decision, `AGENTS.md`) and wants only the major items at the 17:00 window: any PR to `main`, product code, `.github/` and guard/verify scripts, dependencies, rules and gate state, deadlines. Routine work (task briefs, `qa/` and `tests/`, routine docs, sync lines in `STATE.md`/`PLAN.md`, an append to the log) needs no owner step: one cross-review `APPROVE` plus green `CI` and `pr-guards`, merged into `pilot/integration` by the author or the reviewer. `scripts/check_pr_guards.py` no longer lists the log as owner-only; `CODEOWNERS` and the append-only check are unchanged. PR #156 is major as it stands; later on 2026-12-29 it was closed without a merge because 19 of its 21 QA/test files are already identical on `pilot/integration` and the other two are `main`-baseline adjustments; the release to `main` comes from `pilot/integration`. No product code changed; no gate row moved.
2026-12-28 — Delegation and fixed owner window (TASK-044): the owner stops writing product code and normal docs and keeps the gate role; User 2 and User 3 decide their lane work alone; owner-only items (gate rows, `STATE.md`, `EVIDENCE.md`, `GATE_FREEZE.md`, merges to `pilot/integration`, the release, `AGENTS.md`) wait for one 60-minute owner window each working day at 17:00; gates first; the fix author never runs that gate. No product code changed; no gate row moved.
2026-12-28 — Standing cross-review (TASK-043): User 2 and User 3 review each other's work for everything they do, until the owner says stop; daily minimum raised to two queue verdicts, one cross-review verdict, one lane step and the daily line on PR #112 by 18:00; coding-agent notice in `USER2_TASKS.md`, `USER3_TASKS.md` and `RESUME.md`. No product code changed; no gate row moved.
2026-12-26 — G2 re-frozen at `ad54891` (last code commit `c87bdf4`): `421070b` cannot finish the G2 sheet (close always refused, second recording blocked, wait/typing merge missing); G3 stays Passed on `421070b` only; status comparisons read the `WorkflowStatus`/`StepStatus` enums; scan hits 9 -> 2 accepted; mypy, mutmut and PR #112 stay deferred. Balanced lanes (`BALANCE_PLAN_2026-12-26.md`, TASK-041): G3 re-run on `ad54891` required before release (User 3), #143 clean-PC check (User 3), peer reviews both ways, two G5 rows each. Human review of the owner's work since 2026-12-17 is assigned in `REVIEW_QUEUE_2026-12-26.md` (User 2: 8 items, User 3: 7 items; one verdict per item on PR #112; not a gate record). Tests and docs only, no real desktop on the new head.
2026-12-24 — PR #152 merged `fix/confirm-destructive-step-2026-12-23` into `pilot/integration` as `2978378` after CI run `51566957515`, SonarCloud and pr-guards passed (earlier CI run `51564409503` exposed the append-only base bug, fixed in `TASK-036`/`e82d986`); updated stale `docs/gaps-and-risks.md` and `docs/known_limits.md`; closed task issues #15–#19 and #20–#26 after evidence checks; tests only (`1674 passed, 6 skipped`; full local verify `1675 passed, 6 skipped`), real desktop not re-run yet.
2026-12-23 (later 3) — `Close Notepad` failed after typing because `CLOSE_APPLICATION` is `DESTRUCTIVE` and had no per-run confirmation. Added explicit confirmation of named destructive steps on `DesktopApproval`, checkboxes in the editor / My automations / repair panels, plain-word approval details, 0.6 s pacing between visible desktop steps, and failed-step name in the editor banner; the editor now scrolls at 960×600 with two action rows; tests only (`1674 passed, 6 skipped`), real desktop not re-run yet.
2026-12-23 (later 2) — Notepad opened but typing failed: smart replay looked for the window before it appeared and slow typing split into four chunks; added a bounded 5 s element wait for smart-replay steps and merge adjacent TEXT_INPUT chunks (tests only; real desktop not re-run yet).
2026-12-23 (later) — second recording works again: `RecordingService.stop()` now clears its stopping flag; `Once.cmd` double-click launcher and Desktop shortcut added; tests only, no real-desktop check yet.
2026-12-23 — owner recording practice on French Windows 11 failed at the recorded `SearchHost` `Rechercher` first step; fix `dc29469` (owner-authored, AI-assisted) filters shell noise and keeps clean cloud drafts. PR #146 merged as `538f211` and PR #145 merged as `9c1e730` after CI, pr-guards and SonarCloud passed. Tests only, no real-desktop replay yet; no gate called or moved. See `docs/recording-walkthrough.md`.
2026-12-22 (afternoon, owner decision) — G3 **Passed 2026-12-22**: User 3 posted the G3 record on PR #112 on `421070b` (retry `96536fbd` SUCCEEDED, prior step `SKIPPED`,`override_applied=step-2`; suite corrected to `1655 passed, 6 skipped`); owner read and called it. G4 withdrawn (no eligible independent runner). G2 has no record; G5 0 participants and its "G2 record read" precondition is unmet; release DEFER. Earlier: PR #140 (`421070b`) fixed the G3 editor safety blocker; PR #139 (`6fa983a`) merged the QA Framework.

Earlier: 2026-12-21 PR #134 (`6585635`) fixed the G3 dry-run blockers and issue #132 was resolved
(docs-head read rule); 2026-12-18 Users 2/3 take remaining work; 2026-12-17 PR #129 UI polish,
#125/#126/#111 merged; 2026-12-08 repair loop tests-only; 2026-12-06 G1 **Passed** (User 2 review
on `4d7dcec`, P0-03 Passed).
## Capabilities

| capability | status | evidence level | notes |
| --- | --- | --- | --- |
| Bounded workflow model and validation | Done | tests only | `engine/workflow.py`, `storage/workflows.py`; schema 4 loads older files unchanged |
| Workflow persistence and history SQLite | Done | tests only | `storage/`; runs, step results, decisions |
| GUI: shell, Home, My automations, Activity, Settings, editor | Done | tests only | `ui/`, `app.py`; shell is the default, `--classic` is the escape hatch |
| Record → review → approve → run a desktop task | Done for launch/close; destructive-step confirmation added 2026-12-23 | real desktop (Notepad launch/close) | `scripts/prove_notepad_flow.py`; typing and clicks replay only when the step carries a descriptor; confirmation/pacing are tests only |
| Smart replay (resolver, policy, adapters, lab) | Default-off; controlled-window rerun proven | real desktop (controlled test window) | Full external-application changed-screen tour remains open (G2) |
| Repair loop: saved targets, cancellable retry, linked repairs, repair panel | Done; dry-run blockers fixed | real desktop (G3) | `storage/overrides.py`, `engine/workflow.py`, `controller/service.py`, `ui/pages/repair.py`; G3 **Passed 2026-12-22** |
| G3 blocker fixes (2026-12-21/22) | Fixed (owner-authored, disclosed) | tests only + owner captures | PR #134 (`6585635`) and PR #140 (`421070b`, `tasks/TASK-030.md`): editor kind/FOCUS_WINDOW, allowed folder, retry target with smart replay off, process clue, unnamed password refusal, failed-retry label, read-only evidence helper, editor kind change re-derives safety |
| QA Framework and CI profiles | Merged (PR #139) | tests only | `qa/` profiles, evidence and gates; CI runs fast/integration/safety/extended; owner Sonar fixes `c8678fc`; not gate evidence |
| P0-05 moved/renamed control handling | Moved found by identity; renamed stops | tests + scripted L2 | Calculator Standard → Scientific opt-in test (2026-12-04); independent rerun pending; not G2 |
| P0-13 one-folder packaging | Passed (L1 + L2) | packaged build + viewed captures | `dist\Once\Once.exe --smoke-test` exit 0; 100%/150% captures viewed (2026-12-04); no gate |
| UI audit harness and spec | Clean on the real shell | tests only + viewed captures | full real-Windows audit 0 findings (2026-12-13) |
| Pick-one dialog and read-only run report | Merged (#119) | tests only + viewed captures | not wired to a real resolver conflict yet |
| Approved-override guard and atomic migration 2 | Merged (#121) | tests only | `run_desktop_approved` refuses an unapproved override; migration 2 rolls back cleanly |
| File-management integration | Archived / historical | not verified | `docs/archive/`; not built in this line |

## Known defects / limits

- G2 is **not called** (re-frozen 2026-12-26 at `ad54891`; `421070b` cannot finish the sheet); G4 **withdrawn**; G5 **DEFER** (0 participants); G3 **Passed 2026-12-29** on `ad54891`; PR #112 unmerged (release DEFER; conflicts resolved).
- UIA password-property read falls back to the name heuristic when unreadable; Activity does not
  show run ids/`override_applied` (G3 uses the read-only helper); Explorer property-cell picking
  is a sheet instruction, not a picker rewrite.
- #96's click fallback is merged (#102) and refuses a covered point, but still needs an
  independent real-desktop run; the issue stays open. Smart replay's changed-screen external tour
  is unproven; packaging is verified for the one-folder build only, with no distribution decision.

G1 **passed**; the first release to `main` **merged as `c0561d3`** (2026-12-06, PR #86).

## Next steps

1. G2 (User 2) record on `ad54891` (G3 re-run passed 2026-12-29); the owner reads it at the 17:00 window; PR #157 waits on User 2 (task brief, `Task:` line, User 3 cross-review); restore `main` branch protection on 2027-01-10 (extended from 2027-01-03) (`tmp/restore-main-review.sh`: `require_code_owner_reviews: true`, `required_approving_review_count: 1`); issue #143 open; standing cross-review and human review of owner work (`REVIEW_QUEUE_2026-12-26.md`); G4 withdrawn; G5 DEFER; PR #112 open (release DEFER).
2. No gate row moves without a read record from an independent runner; the owner cannot self-clear.
3. Re-check V10 if the chip overlap reappears; run `REAL_DESKTOP_CHECKLIST.md` and record per
   `docs/evidence/TEMPLATE.md`.

## How to read an evidence level

- **tests only** — green pytest for the relevant tests; no real desktop run.
- **tests + own real screen** — tests green **and** captures from the real `app.py` path viewed.
- **real desktop** — an approved, repeated run on a real Windows desktop with a completed
  `docs/TEMPLATE.md`.
- **not verified** — not done; claim only if you are prepared to run it.
