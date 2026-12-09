# State — once (as of the last owner PR)

Status: current
Last verified: 2026-12-09 · `6f71c22` (`pilot/integration`; repair stack, G3 not called)
Owner: owner

Owner-only. Updated by the owner in the PR that changes what works, so a fresh
session can continue from the repo alone.

## Last updated

2026-12-08 — the repair loop is complete in the app: migration 2, saved targets,
`workflow_fingerprint`, retry from the failed step, linked repairs, and `ui/pages/repair.py`
(Activity → Repair → point → save → approve → retry). `accept_repair.py --fake` drives the loop
with inert adapters (`PASS`, `acceptance_claim: false`); captures at 100%/150%/728px viewed.
A live retry cancels and joins on close; a saved target is restored on restart only while its fingerprint matches. G3 not called; run sheets prepared (`docs/RUN_SHEET_G2.md`, `docs/RUN_SHEET_G3.md`).

2026-12-08 — the 2026-12-08 review PRs are merged: #101 U3 evidence, #102 #96 click fallback,
#103 dialog fit, #104 V2/V4, #106 V3/V6/V7/V9/V11/V12/D5/D6 (stacked on #104, integrated via
#107), and #105 docs refresh. Final head `32b35a7`: full suite `1333 passed, 6 skipped`; both
probes and the G1 harness exit 0. No gate was called.

2026-12-06 — G1 **Passed**. User 2 independently reviewed `684b9c0..2411c32` on a clean `4d7dcec` tree and recorded PASS on #50: harness exit 0, both probes green, six named tests passed, all 13 mutating kinds refused, forged approvals rejected. The #74 fix (author User 2, integrated by owner PR #79 as `2411c32`) was independently reviewed by User 1. P0-03 is Passed. PR #81 added the mechanical G1 harness, PR #82 recorded the release audit. The first `pilot/integration` -> `main` release is allowed and needs a collaborator-authored PR because the owner is the only code owner; live head is tracked in `docs_recovery/HANDOFF.md`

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
| UI audit harness and spec | Implemented on `feat/ui-audit-harness`; finds real defects | tests only + viewed captures | 10 harness tests; audit at 100% reports 9 findings: parameter-dialog OK/Cancel contrast (6), clipped details title (1), list/label overlap at 1280x800 (1), running-row contrast (1). Draft PR #12 is superseded |
| Team workflow: branch protection, merge settings | Done | GitHub API output | required CI check, 1 review, code-owner review; squash and rebase disabled; branches auto-deleted |
| File-management integration | Archived / historical | not verified | `docs/archive/`; not built in this line |

## Known defects

- V2, V3, V4, V6, V7, V9, V11 and V12 are fixed and merged (#103/#104/#106); D5/D6 are merged
  too. V10 was not reproducible. #96's click fallback is merged (#102) and now refuses a covered
  point, but still needs an independent real-desktop run; the issue stays open.
- Smart replay's approval → rerun loop is proven against a controlled local Qt window, and P0-05's
  narrow Calculator Standard → Scientific replay passes (L2); the full external tour is unproven (G2).
- Remaining `QMessageBox` call sites are not yet on the tokenised dialog.
- #74 is fixed: `DesktopApproval` is no longer directly constructible and forged approvals are
  rejected; merged at `2411c32` (PR #79) and G1 **passed** 2026-12-06 after User 2's review on
  `4d7dcec`.
- Full suite reliability (2026-12-07): the local `pytest -q` hang and PR #85's CI crash came from
  launching Windows Python through `cmd.exe /c` from WSL at Qt init. Use PowerShell locally; CI is
  the gate evidence.

G1 **passed**; the first `pilot/integration` -> `main` release **merged as `c0561d3`**
(2026-12-06, collaborator PR #86, owner-approved, post-merge CI green; P0-03 Passed).

Post-release: PRs #88/#89/#90, #85 (`a7f6d75`) and #87 (`d63e691`) merged. Details in
`docs_recovery/HANDOFF.md`.

## Next five steps

1. Run `docs/RUN_SHEET_G3.md` on a real desktop with a reviewer who did not write the panel.
2. Independently verify the #96 `Edit` click fallback on a real desktop; close #96 only after it.
3. Run the real external-application G2 tour (the Character Map F1 tour passed; G2 is not called).
4. Re-check V10 if the step-chip overlap reappears; capture it and reopen #18.
5. Review `feat/ui-audit-harness` (it replaces draft PR #12) and fix the defects its audit found: the parameter dialog's OK/Cancel contrast, the clipped details title, and the list/label overlap at 1280x800.
6. Run `docs/REAL_DESKTOP_CHECKLIST.md` on a real PC and record it in `docs/TEMPLATE.md`.

## How to read an evidence level

- **tests only** — green pytest for the relevant tests; no real desktop run.
- **tests + own real screen** — tests green **and** captures from the real
  `app.py` path that a person has looked at.
- **real desktop** — an approved, repeated run on a real Windows desktop with a
  completed `docs/TEMPLATE.md`.
- **not verified** — not done; claim only if you are prepared to run it.
