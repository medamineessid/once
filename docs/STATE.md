# State — once (as of the last owner PR)

Status: current
Last verified: 2026-12-06 · `ff607e1` (`pilot/integration`; PR #81 merged)
Owner: owner


Owner-only. Updated by the owner in the PR that changes what works, so a fresh
session can continue from the repo alone.

## Last updated

2026-12-06 — PR #79 merged User 2's owner-verified #74 fix as `2411c32` (author preserved; owner wrote no engine code); post-merge full suite `1186 passed, 6 skipped`, both probes green; PR #80 recorded the evidence and the G1 checklist; PR #81 added `scripts/g1_review.py`, a mechanical harness that cannot call G1, and its guard test, with post-merge suite `1188 passed, 6 skipped`; G1 remains not called until the reviewer records the five-step checklist on #50; User 3's merged work is already on integration and needs no revision; live head is tracked in `docs_recovery/HANDOFF.md`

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
| P0-05 moved/renamed control handling | Moved control found by identity; renamed control stops | tests + scripted real desktop (L2) | Two contracted tests in `tests/test_uia_adapter.py`; Calculator Standard → Scientific opt-in test `1 passed in 3.48s` on Windows 11 build 10.0.26300.10075 (2026-12-04, PR #69 merged as `6c3cda2`). The tests and run are owner-authored; independent review pending. Not G2 |
| P0-13 one-folder packaging | Passed (L1 + L2) | packaged build + viewed captures | `once.spec` now collects `assets/fonts`; `dist\Once\Once.exe --smoke-test --data-dir <temp>` exit 0 with isolated `logs`, `once.db`, `recordings`, `workflows`; 100%/150% captures viewed, fonts correct (2026-12-04). Packaging evidence only; no gate |
| UI audit harness and spec | Not merged | not verified | draft PR #12 (`ui/audit-harness-wip`) |
| Team workflow: branch protection, merge settings | Done | GitHub API output | required CI check, 1 review, code-owner review; squash and rebase disabled; branches auto-deleted |
| File-management integration | Archived / historical | not verified | `docs/archive/`; not built in this line |

## Known defects

- V2, V3, V4, V6, V7, V9, V10 are open in `docs/UI_DEFECTS.md`.
- Smart replay's approval → rerun loop is proven on a real desktop against a
  controlled local Qt window, and P0-05's narrow Calculator Standard → Scientific
  replay passes (L2). A full external-application changed-screen tour is still
  unproven (G2).
- Remaining `QMessageBox` call sites are not yet on the tokenised dialog.
- #74: `DesktopApproval` can be constructed directly, so a hand-made approval for a valid workflow
  can run without `approve_desktop_workflow`. User 2 reports a local patch; G1 stays not called
  until it is pushed, reviewed, and the four steps are re-run.

G1 is **not called**: #74 must be fixed and the four-step review re-run. Do not merge
`pilot/integration` to `main` before that.

## Next five steps

1. Land the UI audit harness (draft PR #12) so the remaining V-defects can be
   enumerated and checked.
2. Close V2 and V3 on My automations (approval panel, toolbar row).
3. Extend the A3 proof to a full external-application G2 tour. The controlled
   window and the narrow Calculator P0-05 replay pass; the five F1 provider
   methods are still missing.
4. Take the Chrome tab case (A5) or record why it slips.
5. Run `docs/REAL_DESKTOP_CHECKLIST.md` on a real PC and record the result in
   `docs/evidence/TEMPLATE.md`.

## How to read an evidence level

- **tests only** — green pytest for the relevant tests; no real desktop run.
- **tests + own real screen** — tests green **and** captures from the real
  `app.py` path that a person has looked at.
- **real desktop** — an approved, repeated run on a real Windows desktop with a
  completed `docs/evidence/TEMPLATE.md`.
- **not verified** — not done; claim only if you are prepared to run it.
