# TASK-022 — land the U3 evidence summary and captures

## Goal

Publish the U3 evidence page and its activity/consent captures that were
deliberately kept out of PR #87, so `docs_recovery/evidence/u3-summary.md` and
`shots/u3-evidence/` match the merged tree.

## Background

PR #87 merged the U3-6 review page as `d63e691`. To keep that PR scoped, the
evidence extras stayed on `pilot/u3-evidence` (commits `594b687` and `bd6b32c`).
They were never merged, so the current summary still says #85 is unmerged and
#87 is awaiting merge. Those statements are now stale.

## Files allowed

- `docs_recovery/evidence/u3-summary.md`
- `scripts/capture_u3_evidence.py`
- `shots/u3-evidence/`
- `docs_recovery/DAILY_LOG.md`

## Steps

1. Branch from the current `pilot/integration` head (do not reuse the old
   `pilot/u3-evidence` branch history; start a new `pilot/u3-evidence-merge`).
2. Bring over `docs_recovery/evidence/u3-summary.md`,
   `scripts/capture_u3_evidence.py` and the six `shots/u3-evidence/*.png`
   files from `pilot/u3-evidence`.
3. Update the stale statements in the summary: U3-5 part 2 merged via PR #85
   (`a7f6d75`); U3-6 merged via PR #87 (`d63e691`). Leave U3-8/U3-9/U3-11 as
   not done, with the same reasons.
4. Confirm each screenshot is app-window only and under 300 KB; view them at
   100% and 150% before pushing.
5. Open one PR with `Task: tasks/TASK-022.md` in the body.

## Out of scope

- No change to `ui/`, `engine/`, `storage/`, `controller/` or `recorder/`.
- No gate claim: G2, G3 and G4 stay not called.
- No repair panel (U3-8) or history grouping (U3-9) in this PR; those need the
  engine retry backend first.
- Do not edit `docs/ai_engineering_log.md`; the owner appends that entry.
