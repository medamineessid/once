# Next window plan — 5 days, 2026-12-18 → 2026-12-22

Status: active plan, updated 2026-12-22; remaining-hours schedule in
`docs_recovery/ACCELERATION_PLAN_2026-12-21.md`
Last verified: 2026-12-26 · `pilot/integration` code head `ad54891`
(`ad548918de213dd283a82813158cd58f937bcb20`; last code commit `c87bdf4`; docs after it are docs-only;
`1686 passed, 6 skipped` on 2026-12-26); G3 **Passed 2026-12-22** on `421070b`; G4 withdrawn;
G2 not called; G5 DEFER; release DEFER
Owner: User 1 (`@medamineessid`)

> **2026-12-26 balance plan:** the remaining lanes are re-split for equal difficulty in
> `docs_recovery/BALANCE_PLAN_2026-12-26.md` (brief `tasks/TASK-041.md`). Frozen head is
> `ad54891`. User 2: G2 on `ad54891`, #143 start data from own PC, peer review of PR #154,
> G5 P1–P2. User 3: G3 **re-run** on `ad54891` (required before release), #143 start check on a
> clean PC, PR #154 rework, peer review of `c87bdf4`, G5 P3–P4. The original day table below is
> the closed D1–D5 plan.
>
> **2026-12-26 correction:** the freeze moved to `ad54891` (last code commit `c87bdf4`; see
> `docs_recovery/GATE_FREEZE.md`). The 2026-12-25 answer `421070b` is superseded: on `421070b`
> the G2 sheet cannot finish (closing Notepad is always refused, a second recording does not
> start without a restart, and the launched-window wait and typing merge are missing). A
> worktree prepared at `6585635` or `421070b` is not valid G2 evidence; discard it and check
> out `ad54891`. Where this page and `docs_recovery/GATE_FREEZE.md` disagree, the freeze file
> wins, and this page now agrees with it.
>
> **2026-12-25 correction:** User 2 asked which revision to use for the G2 acceptance, because
> this page (rule 2 and the D1 row) still told a runner to check out the superseded head
> `6585635`. That question was right and the text was a documentation defect.
>
> **2026-12-22 update:** G3 was run by User 3 on `421070b` and the owner read the record and
> called **G3 Passed 2026-12-22** (on `421070b` only). G4 is withdrawn (no eligible independent
> runner). G2 has no record yet; G5 has 0 participants and its "G2 record read" precondition is
> unmet. The dated lanes and checkpoints are in `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`;
> the G4 lane there is withdrawn. No gate is skipped.

Users 2 and 3 proposed to take the remaining work because the contribution is uneven. The
owner accepts. The remaining work is gate evidence, G5 sessions and release-PR upkeep. The
owner keeps code-owner review, the gate rows, the state docs and the final decision.

## Why this is reasonable

Contribution snapshot from `git log --all --no-merges` on 2026-12-18:

| Author | Non-merge commits | Share | Net lines (added − removed) | Share |
| --- | ---: | ---: | ---: | ---: |
| User 1 (`medamineessid`) | 593 | 90.4% | 127,909 | 91.0% |
| User 3 (`Hedi-Choukeni`) | 54 | 8.2% | 9,035 | 6.4% |
| User 2 (`AzerNaouai`) | 7 | 1.1% | 3,413 | 2.4% |
| Copilot (author) | 2 | 0.3% | 240 | 0.2% |
| **Total** | **656** | **100%** | **140,597** | **100%** |

- Per `AGENTS.md`, the owner's AI-assisted commits count as the owner's authorship. The
  owner's 593 commits include 87 with a Copilot co-author trailer and 12 with a Codebuff
  co-author trailer (99 commits; the owner reports 86 + 11, a ±1 counting difference). Those
  owner-instructed AI commits are already inside the 90.4%. Without any AI co-author trailer,
  the owner's direct commits are 494 of 656 (75.3%).
- The remaining work is small, and it is exactly the work the owner cannot do as evidence:
  independent real-desktop gate runs (G2, G3, G4), G5 sessions and release-PR upkeep. Users 2
  and 3 already own those slots. Taking them is fair and needs no code handoff from the owner.
- Limits: the owner stays code owner for `engine/`, `integrations/`, `recorder/`, `storage/`,
  `controller/`, `ui/`, `tests/`, `tasks/`, `docs/STATE.md`, `docs/ai_engineering_log.md` and
  `.github/`. The owner reads each record and moves a gate row. The owner makes the final
  go/no-go and release decision.

## The window

For the remaining hours (2026-12-21 → 2026-12-22), use the checkpoints in
`docs_recovery/ACCELERATION_PLAN_2026-12-21.md`. The table below is the original D1–D5 plan.

| Day | Date | Hard checkpoint (18:00) |
| --- | --- | --- |
| D1 | Fri 2026-12-18 | G2 and G3 runs started or done; records or blockers posted on PR #112 |
| D2 | Sat 2026-12-19 | G2 and G3 records posted (or written blocker); G4 run or booked |
| D3 | Sun 2026-12-20 | G4 record posted; G5 bookings confirmed; first G5 sessions |
| D4 | Mon 2026-12-21 | At least 3 G5 rows recorded; any fix round completed and re-run assigned |
| D5 | Tue 2026-12-22 | Evidence handoff, gate rows, G5 decision and release decision written |

The window is five calendar days, like the closed sprint. Hard stop: 18:00 on Tue 2026-12-22.
No extension without a written owner decision.

## Who does what

| Day | User 2 (`@AzerNaouai`) | User 3 (`@Hedi-Choukeni`) | Owner (`@medamineessid`) |
| --- | --- | --- | --- |
| D1 | Run G2 from `docs/RUN_SHEET_G2.md` + `tasks/TASK-025.md` on an English Windows PC from `ad54891`; post the record on PR #112; book 2 G5 participants | Run G3 from `docs/RUN_SHEET_G3.md` + `tasks/TASK-026.md` on an English Windows PC from `421070b` (the head of the passed G3 record; a re-run uses `ad54891`); post the record on PR #112; book 2 G5 participants | Read any posted record within one working day; answer blockers; no gate runs |
| D2 | Run G4 from `docs/RUN_SHEET_G4.md`; post the record. If G2 failed, take the one fix round inside your lane and hand the re-run to a non-author | Refresh PR #112 head if code or docs moved; run G4 only if User 2 cannot. If G3 failed, take the one fix round inside your lane and hand the re-run to a non-author | Read records; update gate rows and `EVIDENCE.md` only from read records |
| D3 | Observe G5 sessions P1–P2 once the G2 record is read; app-window captures only, with consent | Observe G5 sessions P3–P4; capture pack | Check G5 rows against the fixed thresholds; review any fix PR |
| D4 | Finish G5 rows; review or re-run a gate after a User 3 fix (if any) | Finish G5 rows; review or re-run a gate after a User 2 fix (if any) | Fill the G5 decision from the rows; check `#112` is fresh and green |
| D5 | Give the owner the final record list; post the retro line | Keep `#112` ready for the decision; post the retro line | Write the dated decision paragraph; merge or keep `#112` as DEFER; update `STATE.md`, `HANDOFF.md`, `RESUME.md` |

The owner does not run G2–G5 as evidence: the owner's AI-assisted commits count as the owner's
authorship. For G5, the participant did not write code. A session is observed by a team member
who did not write the code the participant uses; the owner may be present or read the record.

## Rules for this window

1. **Independence.** A runner must not have authored the code under test. The owner's
   AI-assisted commits count as the owner's authorship. If a collaborator authors a fix for a
   failed gate, the other collaborator (or another non-author) must re-run that gate. The fix
   author cannot run or review their own fix. The owner cannot self-clear.
2. **Head freeze.** `git fetch origin && git switch --detach ad54891`; paste
   `git log -1 --oneline` into the record before the first action. The freeze applies to
   code and tests; read the active run sheet and task brief from the docs head on
   `origin/pilot/integration`, not from the checked-out frozen tree (`docs_recovery/GATE_FREEZE.md`).
   Do not push the tested branch during a run. A changed head voids the run, and it is repeated.
   A worktree or checkout prepared at an older head is not reused: discard it and check out
   `ad54891`. The freeze moved from `e3e6c70` to `6585635` (superseded) on 2026-12-21, to
   `421070b` on 2026-12-22 through PR #140, then to `ad54891` on 2026-12-26, before any gate
   run.
3. **One fix round per gate, on the next day.** A second failure stops that gate and goes to
   the owner's cut list. No gate is skipped to hit 2026-12-22.
4. **Evidence format.** Paste the run-sheet record template verbatim with real values on
   PR #112 and tag `@medamineessid`. `--fake` runs never count. App-window captures only, each
   under 300 KB.
5. **Owner-only paths.** `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`,
   `docs/ai_engineering_log.md`, `docs/STATE.md`, `scripts/verify.ps1`,
   `scripts/check_log_append_only.py` and `.github/` stay owner-only. Collaborator fixes go
   through a PR with a task brief; the owner gives code-owner approval. Only the owner moves a
   gate row or edits `docs/STATE.md`, `docs_recovery/EVIDENCE.md`, `HANDOFF.md`, `RESUME.md` or
   `docs/ai_engineering_log.md`.
6. **Daily line.** Each person posts done / next / blocker on PR #112 by 18:00 every day
   (D1–D5). Silence by 18:00 is treated as a blocker.
7. **Release.** PR #112 stays unmerged until G2 and G3 records are read, G4 is run or deferred
   in writing, the head is fresh with green CI, SonarCloud and pr-guards, the owner gives the
   code-owner approval, and a new dated paragraph is added to `D4_RELEASE_DECISION.md`. No
   admin merge. Collaborators do not merge to `main`.
8. **G5.** Participants must not have written code. A session is observed by a team member who
   did not write the code the participant uses (Users 2/3; if the flow includes your code, the
   other collaborator observes). Read the consent script; record only `P1`, `P2`, `P3`, `P4`,
   `P5` (no names). Thresholds stay fixed in `docs_recovery/G5_DECISION_PACK.md`. Stop on any
   unapproved mutation: that is a NO-GO.
9. **If a step fails.** Record the exact message and stop. Do not edit the harness, panel, fix
   or a test to make it pass.
10. **Missed slot.** If a gate has no record by D4 18:00 and no independent runner is free, the
    owner writes "not called — no independent runner" and the release decision is made
    without that gate.

## End of window — what must be true

- [ ] G2 and G3 records posted on PR #112, or a written "not called" with the reason.
- [ ] G4 run and recorded, or explicitly deferred in writing.
- [ ] At least 3 G5 participant rows from people who did not write code.
- [ ] Owner updated the gate rows and `EVIDENCE.md` only from read records.
- [ ] PR #112 refreshed with a green head, or the release decision stays DEFER in writing.
- [ ] Daily lines for D1–D5, plus one retro line per person.
