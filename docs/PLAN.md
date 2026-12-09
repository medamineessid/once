# Once — 10-day pilot closeout plan

Status: proposed
Last verified: 2026-12-09 · `pilot/integration` `6f71c22`
Owner: owner

## Finish line

This timebox aims to complete the pilot evidence and record a go/no-go, not to
claim production readiness. The candidate must demonstrate the approved
record/review/replay flow, a safe real-desktop failure and repair, a second
UIA-capable app without app-specific engine code, and a documented decision.

The original demo text calls for changed Chrome tabs/results. A5 is not built,
is sized L, and belongs to the owner-only replay/integration lane. `TASK-014`
adds scenario fixtures only; it is not the A5 implementation. The owner must
decide on Day 1 whether A5 is mandatory. Do not promise the exact Chrome demo
inside this timebox until A5 has a reviewed implementation and acceptance run.

## Baseline and evidence

- G1 **passed** 2026-12-06. G2, G3, G4 and G5 are not called.
- The repair loop is implemented and tested; the recorded full suite is
  `1381 passed, 6 skipped`. The integration head `6f71c22` has a green CI run.
  These are existing recorded results, not new runs from this plan.
- PR #102 and PR #109, including the repair panel/backend changes, were
  authored by the owner. The owner is therefore not an independent G2/G3
  reviewer. User 2 or User 3 may run those checks only after confirming they
  did not author the relevant changes and have a separate Windows desktop.
- The one-folder build was previously smoke-tested; a clean-machine release
  claim, installer, signing and public distribution are not in scope.

## Ten-working-day sequence

Assumes three contributors can work in parallel, two independent Windows
reviewers are available, and a collaborator can author the prepared release PR.
If any assumption fails, move the date rather than lowering the evidence bar.

| Days | Owner / lane | Deliverable |
| --- | --- | --- |
| 1 | Owner | Freeze A5 scope; decide the global smart-replay and acceptance-checker questions; confirm reviewers, Windows machines and interview availability. Ask a collaborator to prepare the `pilot/integration` → `main` release PR. |
| 1–4 | Owner (Lane A) | If A5 is mandatory, implement only the tab/result identity case in a separate branch and provide its tests. The owner owns the integration/replay paths; no collaborator should edit them. If A5 is deferred, record the narrowed demo claim. |
| 1–4 | User 2 / User 3 | Confirm independent-review eligibility, prepare G3/G2 runs, reserve separate Windows machines, and recruit interviewees. Do not call a gate before the candidate head is frozen. |
| 5–7 | User 2 / User 3 / Owner | Freeze and record the candidate head; User 2 runs G3, User 3 runs G2/#96, and the owner runs G4 with an independent repeat by User 2 or User 3. Use separate Windows desktops where possible; otherwise serialize the runs and preserve buffer. Record failures honestly. |
| 8 | Owner + reviewers | Re-run affected acceptance on the final candidate; run the documented full verification and packaging smoke checks. |
| 9 | User 3 + Owner | Rehearse the demo and finish the five qualitative interviews if participants are available. |
| 10 | Owner + reviewers | Complete `docs/pilot-review.md`; record G5 as continue, narrow or stop and list remaining risks. |

G4 uses Calculator through the existing generic harness and has a dedicated
run sheet in `docs/run-sheet-g4.md`. G2 and G3 use their existing run sheets.
`docs/repair-loop-next-plan.md` tracks owner decisions and the release PR.

## Scope control

Do first: G2–G5 evidence, the reviewed integration release, and honest status
documentation. Preserve safety checks and independent review.

Defer before cutting proof: the draft UI audit (#12), animation follow-ups,
non-blocking polish, remaining modal cleanup, licensing, installer/signing,
Windows 10 coverage, and other P1/P2 work.

If A5 is mandatory and cannot pass its Day 4 implementation/test checkpoint,
the original finish-line is at risk. The owner must either move the date or
formally narrow the demo; do not silently substitute TASK-014 fixtures for
browser functionality.

## Gate and evidence rules

| Gate | State on this plan | Required result |
| --- | --- | --- |
| G1 | Passed 2026-12-06 | Preserve the existing review and evidence record |
| G2 | Not called | Independent real-desktop external-app replay, including the Notepad `Edit` fallback and refusal checks |
| G3 | Not called | Independent real-desktop repair, fresh approval, retry and linked history |
| G4 | Not called | Calculator run through the generic UIA path; no app-specific engine implementation |
| G5 | Not called | Written go/no-go informed by gate evidence and, if completed, five qualitative interviews |

Fake runs and green CI are not real-desktop gate evidence. A failed gate is a
result to record, not a reason to weaken its acceptance criteria. If fewer than
five interviews happen, record the sample size and leave demand unknown; do not
call it market validation.

## Current decisions and dependencies

- **A5:** required for the exact Chrome/tab finish line or deferred with a
  narrower demo claim. No reliable effort estimate exists.
- **Independent reviewers:** confirm actual authorship and a separate Windows
  desktop before assigning G2/G3.
- **Release:** a collaborator authors the prepared release PR; the owner
  reviews it. Do not merge or bypass branch protection from this plan.
- **Policy questions:** the global smart-replay switch and whether the
  acceptance-checker ships require an owner ruling; keep them visible in
  `docs/repair-loop-next-plan.md`.
