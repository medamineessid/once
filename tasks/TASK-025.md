# TASK-025 — Time-box the pilot finish and record feasibility

Lane: `owner` · Difficulty: `normal` · Owner review required: `yes` · Size: `M`

## Goal

Replace stale delivery sequencing with a current, evidence-based 8–10 working-day
pilot plan. Separate the already implemented pilot from the unstarted A5 browser
tab work, preserve all independent-review and real-desktop gate requirements,
and record feasibility limits without inventing team availability or effort data.

## Files allowed

- `tasks/TASK-025.md`
- `README.md`
- `docs/PLAN.md`
- `docs/feasibility-study.md`
- `docs/repair-loop-next-plan.md`
- `docs/run-sheet-g4.md`
- `docs/pilot-review.md`
- `docs/demo_checklist.md`
- `docs/product_vision.md`
- `docs/known_limits.md`
- `docs/gaps-and-risks.md`
- `docs/README.md`
- `docs/ai_engineering_log.md`

## Acceptance

- The plan distinguishes gates G2–G5, the release PR, and A5; it does not mark
  unrun work complete.
- The feasibility note identifies its assumptions, evidence source and unknowns.
- Independent-review eligibility is checked against the actual authorship of
  PRs #102 and #109; the owner is not assigned to independently review either.
- A G4 run sheet and an unfilled G5 decision template are available.
- Product and demo docs no longer claim smart replay is unwired or that only the
  old Notepad proof exists.
- `docs/STATE.md` and `docs_recovery/EVIDENCE.md` are not changed before new
  evidence exists.

## Verification

Run `pytest -q tests/test_docs_index.py` and inspect the final diff. This is
documentation work: do not claim a product test, desktop run, gate, or release.

## Not included

Implementing A5, changing resolver or safety policy, performing real-desktop
acceptance, calling a gate, or deciding the product-policy questions reserved
for the owner.
