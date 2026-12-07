# State — once (as of the last owner PR)

Status: current
Last verified: 2026-12-06 · `4d7dcec` (`pilot/integration`; PR #82 merged)
Owner: owner


Owner-only. Updated by the owner in the PR that changes what works, so a fresh
session can continue from the repo alone.

## Last updated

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
- #74 is fixed: `DesktopApproval` is no longer directly constructible, forged approvals are
  rejected, and the fix is merged at `2411c32` (PR #79) after owner review. G1 **passed** on
  2026-12-06 after User 2's independent review on `4d7dcec`.
- Full suite reliability (2026-12-06, root-caused 2026-12-07): the local full `pytest -q` run hung
  at `tests/test_activity_page.py::test_activity_page_lists_history_runs` and the PR #85 CI run ended
  with a fatal crash (exit `-1073740791`). Root cause: launching Windows Python through `cmd.exe /c`
  from WSL hangs/crashes at Qt initialisation. Started from PowerShell, the same suite is
  `1196 passed, 6 skipped in 178.23s` (exit 0) on `d63e691`, and `--smoke-test` / `--diagnose` /
  `--screenshot` succeed. The PR #85 CI rerun was green and #85 merged as `a7f6d75`. Use PowerShell
  for local runs; CI remains the gate evidence.

G1 is **passed**, and the first `pilot/integration` -> `main` release **merged as `c0561d3`** on
2026-12-06 after code-owner approval (collaborator release PR #86, head `ec1f214`; owner-approved
merge, no admin; post-merge CI run `47676673792` -> success; P0-03 **Passed**).

Post-release integration state (2026-12-06): PR #88 (P0-05 rerun harness) merged as `a13606a`;
PR #89 (TASK-021 brief) merged as `b5b068be`; PR #90 (release-PR pr-guards exemption) merged as
`6709b0f`. PR #85 (U3 #44 mapping + replay integration, head `c142052`) **merged as `a7f6d75`** after
a green full-suite CI rerun (`47687623344`: `1196 passed, 4 skipped, 1 warning`); it is no longer
held. PR #87 (U3-6 review page) **merged as `d63e691`** after owner review and approval (all three
checks green on `ed9e0ff`; screenshots reviewed at 960px, including the skipped state).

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
