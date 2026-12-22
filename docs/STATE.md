# State — once

Status: current
Last verified: 2026-12-22 (re-freeze after PR #140) · `pilot/integration` code head `421070b`
(`421070bf7cb5c9de137a3e1b91ca2b639a6118e0`, merged as `1cce42f`; docs after it are docs-only;
`1655 passed, 6 skipped` on 2026-12-22; QA Framework #139 merged; G3 editor safety blocker
fixed; G2–G5 not called; PR #112 open and DEFER)
Owner: owner

Owner-only. Updated by the owner in the PR that changes what works, so a fresh
session can continue from the repo alone.

## Last updated

2026-12-22 (re-freeze after PR #140) — owner-authored PR #140 (`421070b`, code commit `e6879b3`,
merged `1cce42f`, brief `tasks/TASK-030.md`) fixes the remaining G3 blocker: a visual-editor kind
change now re-derives the step safety class with `classify_safety`, so an editor-built
`CLICK_UI_ELEMENT` runs. PR #139 (`6fa983a`) integrated User 2's QA Framework stack
#136/#137/#138 with owner Sonar fixes `c8678fc` (S5863 reliability bug fixed; duplicated fixture
moved to `tests/qa_helpers.py`). Checks on `421070b` (owner only): full suite `1655 passed, 6
skipped`; four fake harnesses `PASS` with `acceptance_claim: false`; Ruff clean; policy/consent
probes and `g1_review.py` pass. Freeze moved to `421070b`; G2–G5 stay **not called**; PR #112
stays unmerged (release DEFER).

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
| Record → review → approve → run a desktop task | Done for launch/close | real desktop (Notepad) | `scripts/prove_notepad_flow.py`; typing and clicks replay only when the step carries a descriptor |
| Smart replay (resolver, policy, adapters, lab) | Default-off; controlled-window rerun proven | real desktop (controlled test window) | Full external-application changed-screen tour remains open (G2) |
| Repair loop: saved targets, cancellable retry, linked repairs, repair panel | Done; dry-run blockers fixed | tests only | `storage/overrides.py`, `engine/workflow.py`, `controller/service.py`, `ui/pages/repair.py`; G3 not called |
| G3 blocker fixes (2026-12-21/22) | Fixed (owner-authored, disclosed) | tests only + owner captures | PR #134 (`6585635`) and PR #140 (`421070b`, `tasks/TASK-030.md`): editor kind/FOCUS_WINDOW, allowed folder, retry target with smart replay off, process clue, unnamed password refusal, failed-retry label, read-only evidence helper, editor kind change re-derives safety |
| QA Framework and CI profiles | Merged (PR #139) | tests only | `qa/` profiles, evidence and gates; CI runs fast/integration/safety/extended; owner Sonar fixes `c8678fc`; not gate evidence |
| P0-05 moved/renamed control handling | Moved found by identity; renamed stops | tests + scripted L2 | Calculator Standard → Scientific opt-in test (2026-12-04); independent rerun pending; not G2 |
| P0-13 one-folder packaging | Passed (L1 + L2) | packaged build + viewed captures | `dist\Once\Once.exe --smoke-test` exit 0; 100%/150% captures viewed (2026-12-04); no gate |
| UI audit harness and spec | Clean on the real shell | tests only + viewed captures | full real-Windows audit 0 findings (2026-12-13) |
| Pick-one dialog and read-only run report | Merged (#119) | tests only + viewed captures | not wired to a real resolver conflict yet |
| Approved-override guard and atomic migration 2 | Merged (#121) | tests only | `run_desktop_approved` refuses an unapproved override; migration 2 rolls back cleanly |
| File-management integration | Archived / historical | not verified | `docs/archive/`; not built in this line |

## Known defects / limits

- G2–G5 are **not called** and PR #112 is unmerged; D4 stays **G5 DEFER, release DEFER**.
- UIA password-property read falls back to the name heuristic when unreadable; Activity does not
  show run ids/`override_applied` (G3 uses the read-only helper); Explorer property-cell picking
  is a sheet instruction, not a picker rewrite.
- #96's click fallback is merged (#102) and refuses a covered point, but still needs an
  independent real-desktop run; the issue stays open. Smart replay's changed-screen external tour
  is unproven; packaging is verified for the one-folder build only, with no distribution decision.

G1 **passed**; the first release to `main` **merged as `c0561d3`** (2026-12-06, PR #86).

## Next steps

1. Accelerated window (2026-12-21 → 2026-12-22 18:00): User 2 runs G2 then G4; User 3 runs G3
   in parallel; both recruit/observe G5 participants after G2 is read; owner reads records,
   updates gate rows/`EVIDENCE.md`, reviews/approves #112 as code owner, writes the dated
   decision. Rules: `ACCELERATION_PLAN_2026-12-21.md`; freeze: `GATE_FREEZE.md`.
2. No gate row moves without a read record from an independent runner; the owner cannot
   self-clear. #112 stays open until all D4 conditions hold.
3. Re-check V10 if the chip overlap reappears; run `REAL_DESKTOP_CHECKLIST.md` and record per
   `docs/evidence/TEMPLATE.md`.

## How to read an evidence level

- **tests only** — green pytest for the relevant tests; no real desktop run.
- **tests + own real screen** — tests green **and** captures from the real `app.py` path viewed.
- **real desktop** — an approved, repeated run on a real Windows desktop with a completed
  `docs/TEMPLATE.md`.
- **not verified** — not done; claim only if you are prepared to run it.
