# Pilot completion feasibility study

Status: historical study, salvaged 2026-12-17 (PR #110, TASK-027)
Last verified: 2026-12-09 · `pilot/integration` `6f71c22`
Owner: owner

This is a planning assessment, not gate evidence or a product-readiness claim.
It was written on 2026-12-09 for a conditional 8–10 day closeout. Superseded
facts as of 2026-12-17: the team ran a 4-day gate sprint (2026-12-14 → 2026-12-17)
and no independent runner posted a G2–G5 record, so G2–G5 remain **not called**.
Read the dates and figures below as the 2026-12-09 record, not current state.

## Bottom line

An 8–10 working-day **pilot closeout** is plausible if the three existing
contributors and independent Windows reviewers are available. Confidence is
medium-low: the remaining gates depend on real people and desktops, and the
repository has no measured delivery velocity.

That estimate does **not** mean the original Chrome/tab finish-line is done.
A5 is still unstarted, is sized L in `docs/PLAN.md`, and its implementation is
in the owner-only replay/integration lane. The `TASK-014` Chrome-style tab case
adds deterministic scenario fixtures; it does not implement A5. The owner must
decide on Day 1 whether A5 is mandatory for this finish. If mandatory, treat it
as a schedule risk, not as a three-day commitment: there is no estimate or
acceptance result in the repository to support that duration. If it cannot
pass its implementation and test checkpoint by Day 4, record the slip and
choose whether to defer A5 or extend the date; do not claim the original demo.

## Evidence checked

- G1 passed on 2026-12-06. G2, G3, G4 and G5 remain uncalled in the current
  handoff and evidence record.
- The repair loop is implemented. The current handoff records the full suite
  as `1381 passed, 6 skipped`; CI on `pilot/integration` head `6f71c22`
  completed successfully (run `48362616126`). These are recorded repository
  results, not runs performed for this study.
- PR #102 (Notepad `Edit` fallback) and PR #109 (repair loop) were authored by
  `medamineessid`. The repair implementation commits in `ui/pages/repair.py`,
  `controller/service.py` and `storage/overrides.py` are owner-authored.
  Therefore the owner must not be assigned the independent G2/G3 runs.
  `AzerNaouai` and `Hedi-Choukeni` are potential independent runners, subject
  to confirming their authorship and having their own Windows desktop available.
- The isolated Chrome DevTools provider already exists, but refuses multiple
  open pages. Tab selection by site when tab/result order changes is not built.
- `docs/repair-loop-next-plan.md` tracks G3, the independent Notepad run and the
  release PR, but it does not yet schedule G4/G5 or resolve the A5 mismatch.
- The pilot plan calls for five demand interviews. No interview results,
  costs, pricing, or market data were found; demand and economic feasibility
  remain unknown.

## Feasibility by area

| Area | Finding | Confidence / condition |
| --- | --- | --- |
| Implemented core | Ready for acceptance attempts; repair and replay code is in the integration branch | Medium; tests are not real-desktop proof |
| G2/G3 | Runnable from existing run sheets; needs independent reviewers and Windows PCs | Medium-low until reviewers confirm |
| G4 | Harness exists for Calculator, but no G4 run sheet or accepted result exists | Medium; run the generic harness on a real desktop, then have an independent person repeat |
| A5 | Isolated Chrome support exists; the required changed-tab/result identity path is not implemented | Low for the deadline until the owner scopes and tests it |
| Release to `main` | Release PR is prepared; a collaborator must author it and the owner must approve it | Feasible if collaborator and CI are available |
| Public/production release | Not demonstrated: clean-machine installation, signing, support and broad platform coverage remain out of scope | Not feasible to claim from this sprint |
| User demand / economics | No primary evidence or cost model | Cannot conclude; interviews can only give an initial qualitative signal |

## Schedule conditions and stop rules

The 8–10 day window assumes full-time availability, two independent Windows
reviewers, a collaborator available for the release PR, and five interviewees
who can be reached during the window. Calendar time is not guaranteed when any
of these are missing.

Protect G2–G5 evidence and safety checks before polish. Drop the UI-audit draft,
animation follow-ups, unrequested modal cleanup, licensing, installer/signing,
and other non-P0 work before cutting an independent run or falsification test.
If a gate fails, record the exact failure and use the buffer to fix and rerun;
never convert a failed or unavailable run into a pass.

If five interviews cannot be completed, G5 may record a **technical pilot
decision with demand unknown**, but it must not claim demand validation. The
pilot's existing demand stop rule (fewer than three of five recognize the pain
and none can name a task) remains unchanged.

## Decision required before the schedule is committed

1. Is A5 part of this deadline's acceptance, or is the demo explicitly narrowed
   to an already implemented, UIA-capable desktop scenario?
2. Are both independent Windows reviewers and the collaborator release author
   available during the window?
3. Will the five demand interviews happen, or should the final decision state
   that demand remains unknown?

Until these are answered, the plan is conditional. No effort-hour total is
claimed because the repository contains no reliable post-implementation
velocity or task estimate for A5.
