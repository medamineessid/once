# State — once (as of the UI audit branch)

Status: current
Last verified: 2026-12-21 (G2 frozen-head docs) · `pilot/integration` code head `e3e6c70` (#111/#125/#126/#129 merged; docs after it are docs-only; `1412 passed, 6 skipped` on 2026-12-17; issue #132 resolved; TASK-028 QA Framework authorized; G2-G5 not called; 5-day handover plan)
Owner: owner

Owner-only. Updated by the owner in the PR that changes what works, so a fresh
session can continue from the repo alone.

## Last updated

2026-12-21 (G2 docs) — issue #132 resolved: `e3e6c70` confirmed authoritative gate head; active sheets/briefs read from the docs head on `origin/pilot/integration`, not the frozen checkout (`GATE_FREEZE.md` + guard test); `TASK-028` authorizes QA Framework. Code unchanged; G2-G5 not called; D4 stays **G5 DEFER, release DEFER**.

2026-12-18 (docs handover) — Users 2 and 3 take the remaining work for the 5-day window 2026-12-18 → 2026-12-22 (`NEXT_WINDOW_PLAN.md`); code head still `e3e6c70`; G2-G5 not called; D4 stays **G5 DEFER, release DEFER**.

2026-12-17 (UI polish) — PR #129 (`e3e6c70`): checkbox, high-DPI icon DPR, EmptyState action and empty Details canvas fixed; sheets frozen at `e3e6c70`; G2-G5 not called; D4 still **G5 DEFER, release DEFER** (`D4_RELEASE_DECISION.md`).

2026-12-17 (later) — #125/#126 and PR #111 (User 3 APPROVE, UI half; audit half not reviewed) merged into `pilot/integration` (`fed15d9`); sheets re-frozen at `fed15d9`; G2-G5 not called; D4 still **G5 DEFER, release DEFER**.

2026-12-17 — D4 review: #117-#124 merged; #113/#115/#116 superseded; #110 closed; no gate record.
2026-12-08 — repair loop complete (migration 2, saved targets, retry-from-step, repair panel;
fake harness `PASS`); review PRs #101–#107 merged; head `32b35a7` `1333 passed, 6 skipped`; G3 not called.

2026-12-06 — G1 **Passed**: User 2 reviewed `684b9c0..2411c32` on `4d7dcec` and recorded PASS on #50 (both probes, six named tests, 13 mutating kinds refused, forged approvals rejected); #74 fix reviewed by User 1; P0-03 Passed.

## Capabilities

| capability | status | evidence level | notes |
| --- | --- | --- | --- |
| Bounded workflow model and validation | Done | tests only | `engine/workflow.py`, `storage/workflows.py`; schema 4 loads older files unchanged |
| Workflow persistence and history SQLite | Done | tests only | `storage/`; runs, step results, decisions |
| GUI: shell, Home, My automations, Activity, Settings, editor | Done | tests only | `ui/`, `app.py`; shell is the default, `--classic` is the escape hatch |
| Record → review → approve → run a desktop task | Done for launch/close | real desktop (Notepad) | `scripts/prove_notepad_flow.py`; typing and clicks replay only when the step carries a descriptor |
| Buttons and sidebar defects V5, V8 | Fixed | tests only | PR #27; `ui/components/buttons.py`, `ui/components/sidebar_item.py` |
| Delete confirmation defect V1 | Fixed | tests only | PR #29; `ui/components/delete_confirm.py` + `ui/components/dialog.py` |
| Smart replay (resolver, policy, adapters, lab) | Implemented behind default-off switch; approval → rerun proven on a controlled real window | real desktop (controlled test window) | The controller routes descriptor steps; Settings persists the local switch and failed writes are surfaced. The opt-in test saved, approved, reloaded, reordered the target control, re-resolved it, reran and checked history on Windows 11 (2026-12-04). A full external-application changed-screen tour remains open |
| Repair loop: saved targets, cancellable retry from the failed step, linked repairs, repair panel | Done | tests only | `storage/overrides.py`, `engine/workflow.py`, `controller/service.py`, `ui/pages/repair.py`; 41 named tests; close cancels a live retry; restore follows the fingerprint; G3 not called |
| P0-05 moved/renamed control handling | Moved control found by identity; renamed control stops | tests + scripted real desktop (L2) | Two contracted tests in `tests/test_uia_adapter.py`; Calculator Standard → Scientific opt-in test `1 passed in 3.48s` on Windows 11 build 10.0.26300.10075 (2026-12-04, PR #69 merged as `6c3cda2`). The tests and run are owner-authored; independent review pending. Not G2 |
| P0-13 one-folder packaging | Passed (L1 + L2) | packaged build + viewed captures | `once.spec` now collects `assets/fonts`; `dist\Once\Once.exe --smoke-test --data-dir <temp>` exit 0 with isolated `logs`, `once.db`, `recordings`, `workflows`; 100%/150% captures viewed, fonts correct (2026-12-04). Packaging evidence only; no gate |
| UI audit harness and spec | Clean on the real shell | tests only + viewed captures | 13 harness tests; full audit (3 scales × 3 sizes, real Windows platform) 0 findings; hidden stacked pages, unsettled layouts and the designed title crop measured correctly; the parameter dialog and the details title are fixed. Draft PR #12 superseded |
| UI polish (2026-12-17) | Fixed | tests + own real screen | PR #129 (`e3e6c70`): checkbox border and check mark, high-DPI icon DPR (Build arrow at 150%), EmptyState action width, hidden empty Details canvas; full suite `1412 passed, 6 skipped`; real-Windows audit `total: 0`; 12 app captures at 100%/150% plus checked dialog viewed |
| Pick-one dialog and read-only run report | Merged to `pilot/integration` (#119) | tests only + viewed captures | Sample-fed views; non-modal picker, read-only report with no controls and no rendered internal ids; six captures at 960/1600 and 100%/150% viewed; not wired to a real resolver conflict yet |
| Approved-override guard and atomic migration 2 | Merged to `pilot/integration` via #121 | tests only | `run_desktop_approved` refuses an override not identical to an approved target; migration 2 rolls back cleanly; `37 passed` targeted; Hedi's commits, owner integration PR |
| Team workflow: branch protection, merge settings | Done | GitHub API output | required CI check, 1 review, code-owner review; squash and rebase disabled; branches auto-deleted |
| File-management integration | Archived / historical | not verified | `docs/archive/`; not built in this line |

## Known defects

- V2, V3, V4, V6, V7, V9, V11 and V12 are fixed and merged (#103/#104/#106); D5/D6 are merged
  too. V10 was not reproducible. #96's click fallback is merged (#102) and now refuses a covered
  point, but still needs an independent real-desktop run; the issue stays open.
- Smart replay's approval → rerun loop is proven on a controlled local Qt window, and P0-05's
  Standard → Scientific replay passes (L2); the full external tour is unproven (G2).
- Remaining `QMessageBox` call sites are not yet on the tokenised dialog. The parameter dialog now
  uses the tokenised buttons and field styles.
- #74 is fixed: `DesktopApproval` is no longer directly constructible and forged approvals are
  rejected; merged at `2411c32` (PR #79) and G1 **passed** after User 2's review on `4d7dcec`.
- Full suite reliability (2026-12-07): launching Windows Python through `cmd.exe /c` from WSL hangs
  at Qt init; use PowerShell locally, and treat CI as the gate evidence.

G1 **passed**; the first release to `main` **merged as `c0561d3`** (2026-12-06, PR #86, P0-03
Passed); post-release #88/#89/#90, #85 (`a7f6d75`) and #87 (`d63e691`) merged (see HANDOFF).

## Next steps

1. 5-day window (2026-12-18 → 2026-12-22): Users 2/3 run G2/G3/G4 from `e3e6c70` (read sheets/briefs from `origin/pilot/integration`), book and
   observe >=3 G5 participants, keep PR #112 fresh; owner reads records, updates gate rows and
   `EVIDENCE.md`, and writes the decision. Rules/split: `NEXT_WINDOW_PLAN.md`; freeze: `GATE_FREEZE.md`.
2. G2-G5 remain **not called** and #112 stays blocked (G5 DEFER, release DEFER in
   `D4_RELEASE_DECISION.md`); the owner does not run gates as evidence.
3. Re-check V10 if the chip overlap reappears; run `REAL_DESKTOP_CHECKLIST.md` and record it per `docs/evidence/TEMPLATE.md`.

## How to read an evidence level

- **tests only** — green pytest for the relevant tests; no real desktop run.
- **tests + own real screen** — tests green **and** captures from the real
  `app.py` path that a person has looked at.
- **real desktop** — an approved, repeated run on a real Windows desktop with a
  completed `docs/TEMPLATE.md`.
- **not verified** — not done; claim only if you are prepared to run it.
