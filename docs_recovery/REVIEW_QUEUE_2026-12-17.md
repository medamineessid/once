# Review queue — 2026-12-17 (D4)

Status: current, 2026-12-17
Last verified: 2026-12-17 · `pilot/integration` code head `e3e6c70` (#111/#125/#126/#129 merged); docs commit follows
Owner: User 1 (owner). This is triage plus the owner review results for today.

## Merged today into `pilot/integration`

| PR | Author | Result | What was checked |
| --- | --- | --- | --- |
| #117 | Hedi | **MERGED** `21c6237` | Read diff; `tests/test_docs_truth.py` -> `1 passed`; CI/Sonar/pr-guards green. Adds `docs/evidence/TEMPLATE.md` and points the checklist at a dated copy |
| #118 | Hedi | **MERGED** `1c0d4bd` | Read diff; `tests/test_docs_truth.py` -> `1 passed`; CI/Sonar/pr-guards green. Privacy checklist. Its leak note is accurate on this base: `pilot/integration` still had the account name in `p0-13-build.log`; `feat/ui-audit-harness` `f980bed` already neutralised it |
| #119 | Hedi | **MERGED** `92c3aa7` | Read `pick_one_dialog.py`, `run_report.py`, shell/strings wiring; viewed all six `shots`-style captures in `docs/ui-reference/` (960x600, 960x600@150%, 1600x1000) — no clipping, no leaked ids, disabled button readable; `tests/test_run_report.py tests/test_shell.py tests/test_b4_status_labels.py tests/test_contrast.py` -> `81 passed`; CI/Sonar/pr-guards green. The audit script was not run: TASK-007 is not on that base |
| #120 | Hedi | **MERGED** `dba8e9c` | Read the two new lab cases; no resolver weight or policy change; `tests/test_scenarios_lab.py` -> `8 passed` (16/16 variants, 0 wrong actions); CI/Sonar/pr-guards green |
| #122 | owner | **MERGED** `d0c50f5` | Salvage from #110: `docs/feasibility-study.md`, `docs/pilot-review.md`, `tasks/TASK-027.md`. Docs-only; CI/Sonar/pr-guards green. #110 closed as superseded |
| #114 | Hedi | **MERGED** `bb2f645` | U3 summary refresh; owner wording commit `2cc79ca` narrowed the capture claim to the five changed images and kept the 100% consent capture as unchanged from 2026-12-08. Docs tests `26 passed`; ruff clean; CI/Sonar/pr-guards green |
| #124 | Hedi | **MERGED** `f0b3615` | `docs/demo_checklist.md` refreshed against `bb2f645`: points at `docs/evidence/TEMPLATE.md` and `PRIVACY_CHECKLIST.md`; docs-only; CI/Sonar/pr-guards green |
| #123 | Hedi | **MERGED** `ce1025d` | `docs/DEMO.md` + `docs/evidence/demo_run.md` refreshed against `bb2f645` (stale PR #120 text removed, 8 scenarios noted); docs-only; CI/Sonar/pr-guards green |
| #121 | owner | **MERGED** `089f3a1` | Owner integration PR for #116, #113, #115 (commits cherry-picked with Hedi's authorship kept, no code rewritten): migration 2 atomic, `dict(row)` history read, approved-override guard. `pytest -q tests/test_migrations.py tests/test_storage_safety.py tests/test_history.py tests/test_repair.py tests/test_controller_service.py` -> `37 passed`; `ruff check .` clean; CI/Sonar/pr-guards green |
| #125 | Hedi | **MERGED** `3806634` | Docs-only privacy-checklist link to `docs/evidence/TEMPLATE.md`; read diff; docs tests `26 passed`; CI/Sonar/pr-guards green |
| #126 | Hedi | **MERGED** `64fc8a3` | Docs-only smart-replay design/review refresh (merged controller wiring, 17-variant lab); read diff; CI/Sonar/pr-guards green |
| #111 | owner | **MERGED** `fed15d9` | User 3 (`@Hedi-Choukeni`) APPROVED the UI half on `fea2d6c`; two non-blocking doc corrections applied in this pass; User 2's audit half was not reviewed before merge. Owner verified on the merged head: full suite `1409 passed, 6 skipped`, Ruff clean, UI audit offscreen 100% `findings: 0`, G1 harness exit 0, four fake harnesses `PASS` with `acceptance_claim: false`, CI/Sonar/pr-guards green |
| #129 | owner | **MERGED** `e3e6c70` | UI polish from the 100%/150% screenshot recheck: checkbox border and check mark, high-DPI icon DPR clipping, EmptyState action width, empty Details canvas. Owner verified: full suite `1412 passed, 6 skipped`, Ruff clean, real-Windows UI audit `total: 0`, 12 app captures + checked dialog viewed, G1 harness exit 0, probes refused/allowed, four fake harnesses `PASS` with `acceptance_claim: false`; CI/Sonar/pr-guards green |

#113, #115 and #116 were closed as superseded by #121 (they failed `pr-guards` structurally on owner-only paths).

## Still open

| PR | Author | Head | Needs |
| --- | --- | --- | --- |
| #112 | Hedi | `pilot/integration` | Release PR to `main`. **DEFER** per `docs_recovery/D4_RELEASE_DECISION.md`; conditions 2–5 still open (G2/G3 records, fresh head/CI, owner approval, new decision paragraph). No merge until they hold |


## Gate sprint outcome (2026-12-14 → 2026-12-17)

No gate record was posted by any independent runner in the sprint window. Read records:
none. Therefore, by the sprint rules:

- **G2, G3, G4, G5: not called** — no independent runner completed a run sheet.
- **G5 decision: DEFER** — 0 real participants observed.
- **Release decision: DEFER** — written in `docs_recovery/D4_RELEASE_DECISION.md`; `#112`
  stays open and unmerged. Revisit conditions are listed there (starting with the #111 review).
- **Gate freeze:** `e3e6c70` is the code hash the run sheets now name (`fed15d9` and `1ef35e1` were superseded before any gate run); `#111`/`#125`/`#126`/`#129` merged into `pilot/integration`. Docs after `e3e6c70` are docs-only.

## Next actions

Superseded on 2026-12-18 by the 5-day handover window (`docs_recovery/NEXT_WINDOW_PLAN.md`):
Users 2 and 3 run G2/G3/G4, book and observe G5 sessions, and keep PR #112 fresh; the owner reads
records, updates the gate rows and decides. The old list below is kept for history.

1. Independent runner: run G2 and G3 sheets from the frozen head `e3e6c70` on a clean desktop,
   then G4; post the record template verbatim.
2. User 1 + independent observer: book G5 sessions with at least 3 people who did not write code.
3. Owner: after G2/G3 records, update the gate rows and revisit the D4 release decision; only
   then can #112 proceed.
4. User 2 (optional): review the PR #111 audit half from `docs/REVIEW_PR111.md`; file any finding
   as a new PR.
