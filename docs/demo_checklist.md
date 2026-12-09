# Demo checklist

Status: current
Last verified: 2026-12-09 · `pilot/integration` `6f71c22`
Owner: lane C (proof and delivery)

The pilot demo must show only behavior verified on the candidate head. Smart
replay is wired into the approved desktop path, but the independent G2/G3 runs
are still pending. The exact Chrome tab/result-order beat also depends on A5,
which is not implemented. Do not say the resolver is unwired or claim the
Chrome beat until A5 is built and accepted.

## Before the demo

- Use the reviewed candidate commit and a scratch scenario on a Windows PC.
- Close unrelated Notepad, Calculator and File Explorer windows. Do not use
  personal files or sensitive data.
- Confirm which acceptance gates have actually passed in
  `docs_recovery/EVIDENCE.md`.
- Do not touch the mouse or keyboard during a live run. If it behaves
  unexpectedly, use Stop or `Ctrl+Alt+Q` and record what happened.

## Pilot demo

Run this only after the relevant real-desktop acceptance has passed. Use
`docs/RUN_SHEET_G2.md` for external replay and `docs/RUN_SHEET_G3.md` for repair.

1. **Record and review.** Record the harmless scratch task from the accepted
   run sheet. Show replayable versus observation-only steps and the approval
   information. Say that nothing runs before approval.
2. **Change the target.** Reproduce the exact target change from the accepted
   scenario; do not substitute a different control or another person's window.
3. **Show the honest stop.** Run the workflow and read the first failure
   message and step outcome from Activity. Never imply that the resolver found
   a target if the evidence says it stopped.
4. **Repair and retry.** If G3 passed, point at the replacement target, save it
   for that step, approve the updated workflow, retry, and show that earlier
   steps were not repeated and history links the runs.
5. **Stop safely.** Show the visible Stop control or the accepted kill-switch
   run, then show the persisted Activity history.

## Optional Chrome/tab beat

Include the "more tabs / wanted result lower" beat only after A5's changed-tab
and result-order tests pass and its real-desktop acceptance is recorded. The
current provider refuses multiple open pages; do not improvise a multi-tab
demo from the single-page path.

If A5 is deferred, say explicitly that the Chrome/tab scenario is not in this
candidate. A Calculator or File Explorer acceptance does not prove browser tab
selection.

## If an acceptance run is not ready or fails

Do not demonstrate a fake run as product evidence. Stop at the last verified
beat, state which gate is uncalled, and record the exact failure or missing
precondition in `docs/pilot-review.md` and `docs_recovery/EVIDENCE.md`. Update
`docs/STATE.md` only after a real result is reviewed and linked.
