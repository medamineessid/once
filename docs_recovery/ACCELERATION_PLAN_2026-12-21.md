# Acceleration plan — 2026-12-21 → 2026-12-22 (hard stop 18:00)

Status: historical plan · Issued 2026-12-21 · Updated 2026-12-22 · Corrected 2026-12-25 and 2026-12-26 · Owner: User 1 (`@medamineessid`)

**2026-12-26 balance plan.** The remaining work is re-split for equal difficulty in
`docs_recovery/BALANCE_PLAN_2026-12-26.md` (`tasks/TASK-041.md`): G2 stays with User 2, G3
re-run on `ad54891` is required before release and belongs to User 3, User 3 does the #143
clean-PC start check, User 2 reviews PR #154, User 3 reviews `c87bdf4`, and G5 stays two
participants each. The lanes and D1–D5 dates below are the closed 2026-12-21 plan.
**2026-12-26 correction.** The freeze moved to `ad54891` (last code commit `c87bdf4`) for G2.
The 2026-12-25 answer `421070b` is superseded: on `421070b` the G2 sheet cannot finish
(closing Notepad is always refused, a second recording does not start without a restart, and
the launched-window wait and typing merge are missing). Discard any worktree at `6585635` or
`421070b`; use `ad54891`. Where this page and `docs_recovery/GATE_FREEZE.md` disagree, the
freeze file wins.
**2026-12-25 correction.** The lane text below still named the superseded head `6585635` as the
checkout. That text was a documentation defect; User 2 asked the question before any run.
Frozen code head: `ad54891` (`ad548918de213dd283a82813158cd58f937bcb20`) — last code commit
`c87bdf4` (superseded `421070b`, `6585635`, `e3e6c70`, `fed15d9` and `1ef35e1` before any gate
run; see `docs_recovery/GATE_FREEZE.md`). Update 2026-12-22: G3 record posted by User 3 on
PR #112 and called **G3 Passed 2026-12-22** on `421070b`; G4 withdrawn (no eligible independent
runner); G2 has no record; G5 has 0 participants and its "G2 record read" precondition is
unmet. Lane C below is historical and withdrawn.
Baseline on `ad54891` (owner checks, not gate evidence; 2026-12-26): full suite `1686 passed, 6 skipped`;
four `accept_*.py --fake` reports `PASS` with `acceptance_claim: false`; Ruff clean; policy
probe `REFUSED`; consent probe `0 network calls / 1 network call`; `g1_review.py` exit 0.
The earlier baseline on `421070b` was `1655 passed, 6 skipped` (2026-12-22).
No real-desktop run has been made on `ad54891`. **G2 is not called; G4 and G5 stay not called;
PR #112 stays unmerged.**

This plan replaces the day-by-day D1–D4 schedule for the hours left in the window. It does
not skip a gate, lower a threshold or let the owner self-clear a gate. Its purpose is to run
the independent work that is left in parallel instead of sequentially, and to keep every
record, gate row and decision complete before the 18:00 hard stop on 2026-12-22.

## What changed today (2026-12-21)

1. Owner-side PR #134 (`6585635`) removed the G3 dry-run blockers: editor kind selector and
   `FOCUS_WINDOW`, authorized-folder forwarding/persistence, repair retry with smart replay
   off, real process clue (`explorer.exe`), unnamed password refusal, honest failed-retry
   label, and read-only `scripts/show_run_evidence.py` for run ids/`override_applied`.
2. PR #134 was merged into `pilot/integration` as `414415c` after CI, SonarCloud and
   `pr-guards` passed.
3. The freeze moved to `6585635`; `GATE_FREEZE.md`, G2/G3/G4 sheets and TASK-025/026 were
   updated together on the docs head. PR #112 was refreshed and announced with the new head.
4. The G3 sheet now describes the real editor path, Explorer row picking and the read-only
   evidence helper. No gate was called.

## Parallel lanes (start immediately after the PR #112 announcement)

| Lane | Runner | Task | Order | Target |
| --- | --- | --- | --- | --- |
| A — G2 | **User 2** (`@AzerNaouai`) | G2 sheet + TASK-025: Notepad tour, `Edit` click, refusals, 150%, kill switch | First | Record posted on PR #112 **today 2026-12-21** |
| B — G3 | **User 3** (`@Hedi-Choukeni`) | G3 sheet + TASK-026: editor setup, baseline, rename, repair panel, pick/refusals, retry, restart, stale target, evidence helper | In parallel with lane A | Record posted on PR #112 **today 2026-12-21** |
| C — G4 | **User 2** (or User 3 if lane A is blocked) | G4 sheet: Calculator harness route at 100% and 150% + app Activity check + `grep` + close check | Same sitting as G2 if G2 record is posted and User 2 remains independent of the tested path | Record posted **today 2026-12-21 or by 10:00 on 2026-12-22** |
| D — G5 | **Users 2/3 recruit and observe; owner reads rows** | G5 decision pack: 35-minute sessions with participants who wrote no code | Start recruiting **now**; first sessions **after the G2 record is read** (pack precondition) | At least 3 valid participant rows by **14:00 on 2026-12-22** |
| E — Owner | **User 1** (`@medamineessid`) | Read records, check independence, update gate rows/`EVIDENCE.md`, refresh/approve #112, write dated decision | Continuous | Gate rows/evidence within **2 hours** of each posted record; final decision by **17:00 on 2026-12-22** |

### Lane details and order

- **G2 first, then G4 in one sitting (User 2).** Use the frozen head `ad54891` detached and
  read the sheets/briefs from `origin/pilot/integration`. Run G2 completely (both display
  scales and kill switch), post the sheet's record template verbatim on PR #112, then run G4
  from `docs/RUN_SHEET_G4.md` in a fresh data folder and post its record. The AGENTS rule
  allows one runner to clear two gates in one sitting when independent of both. G4's
  independence basis must be stated in the record (the tested launch/click/inspect/close
  path; User 2's commit covers smart-replay window matching only). If the owner finds the
  basis does not hold, User 3 or another non-author runs G4.
- **G3 in parallel (User 3).** Use `ad54891` detached and the docs-head G3 sheet. Create a
  **new** saved automation in the visual editor (the sheet has the three targets), run the
  whole sheet, and post the record template verbatim on PR #112. Do not edit the panel,
  picker or tests; record exact messages. User 3 did not author PR #134, so User 3 can run
  G3. If a repair run fails for a new reason, record the exact step/message and stop; the
  owner decides whether it is the one allowed fix round.
- **G4 alternative (User 3).** If User 2 cannot post G2 and G4 today, User 3 runs G4 after
  G3 only if the owner confirms User 3's independence basis (other F1 kinds, not the four
  tested kinds). Otherwise recruit any other person who did not author the tested path.
- **G5 recruitment starts now, sessions after G2 is read.** Users 2 and 3 each ask at least
  two people who wrote no code in this repository (colleagues, friends, classmates); aim for
  5 booked slots to absorb a no-show. Keep the 35-minute script from
  `docs_recovery/G5_DECISION_PACK.md`; observe a session only on a flow you did not write
  (if the flow includes your code, the other collaborator observes). Record only `P1`, `P2`,
  `P3`, `P4`, `P5`, no names. As soon as the owner reads the G2 record (expected today),
  sessions may start; run them today and tomorrow morning. Stop immediately on any
  unapproved mutation (NO-GO).
- **Owner reads and updates.** For each posted record: verify the head pasted in the record is
  `ad54891` (`git log -1 --oneline` starts with `ad54891`), confirm the sheet template is
  complete, confirm the runner's independence basis, and only then update the gate row in
  `docs_recovery/HANDOFF.md` and `docs_recovery/EVIDENCE.md`. The owner does not run gates
  as evidence and does not approve their own fixes as independent verification. Keep PR #112
  fresh; after records are read and the head is green, give the code-owner review on #112
  (PR author is `@Hedi-Choukeni`) and write the dated decision paragraph in
  `docs_recovery/D4_RELEASE_DECISION.md`.

## Checkpoints

| Time | Checkpoint |
| --- | --- |
| 2026-12-21, now | PR #134 merged, freeze was `6585635` (now superseded by `ad54891`), docs PR merged, PR #112 announcement posted; G5 recruitment messages sent |
| 2026-12-21, +2h | G2 and G3 records posted (or exact blocker posted on PR #112); G4 record posted if User 2 has time; owner reading |
| 2026-12-21, 18:00 | Daily lines posted on PR #112 by each person (done / next / blocker); owner state line posted |
| 2026-12-22, 10:00 | G2/G3/G4 records read or gate explicitly marked "not called — blocker"; any one allowed fix round completed by its author and re-run assigned to a non-author |
| 2026-12-22, 14:00 | At least 3 valid G5 participant rows recorded; any missing row is a written DEFER reason |
| 2026-12-22, 17:00 | Owner writes the dated release/G5 decision, updates `STATE.md`/`HANDOFF.md`/`RESUME.md`/`EVIDENCE.md`, and leaves #112 unmerged if any required condition is unmet |
| 2026-12-22, 18:00 | Hard stop. No extension, no gate skipped to hit the date |

## Failure and fix-round rules (unchanged)

- One gate gets at most **one fix round**, and the fix author cannot run or review that gate;
  the other collaborator or another non-author re-runs it. A second failure stops that gate
  and goes to the owner's cut list.
- A changed code head voids runs in flight: freeze moves only through the `GATE_FREEZE.md`
  procedure (update `GATE_FREEZE.md`, all active sheets and TASK-025/026 together, then
  announce on PR #112 before a run).
- A second failure, a missing independent runner, or missing G5 participants is recorded as
  "not called" with the reason. The release decision is then made without that gate and PR
  #112 stays DEFER.
- Do not edit a harness, panel or test to make a run pass. Do not use `--fake` as evidence.

## What must be true at 18:00 on 2026-12-22

- [ ] G2 and G3 have records from independent runners, read by the owner, with gate rows and
      `EVIDENCE.md` updated — or a written "not called" with the reason.
- [ ] G4 is run and recorded by an independent runner, read by the owner — or explicitly
      deferred in writing with the independence/reason note.
- [ ] At least 3 G5 rows from people who wrote no code are recorded, or a written DEFER.
- [ ] PR #112 is fresh with green CI, SonarCloud and `pr-guards`; owner decision on approval
      is recorded; no merge unless all D4 conditions hold.
- [ ] Daily lines for 2026-12-21 and 2026-12-22 and a dated decision paragraph exist.
- [ ] No gate row was moved without a read record; no threshold was changed.
