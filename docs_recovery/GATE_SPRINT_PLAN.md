# Gate sprint plan — 4 days (floor 3), 2026-12-14 → 2026-12-17

Status: closed plan, 2026-12-13 (compressed from the same day's 10-day draft)
Last verified: 2026-12-13 · head `0322360`; audit clean; four fake harnesses `PASS`
Post-sprint note (2026-12-17): the window closed with no gate record (see
`D4_RELEASE_DECISION.md`). The next-window gate freeze is `e3e6c70` (it superseded `fed15d9`,
which superseded `1ef35e1`; no gate run used an earlier hash); this page is historical.
Successor plan (2026-12-18): the 5-day handover window 2026-12-18 → 2026-12-22 gives the
remaining work to Users 2 and 3; see `docs_recovery/NEXT_WINDOW_PLAN.md`.
Owner: User 1 · Default runners: User 2 (G2, G4), User 3 (G3)
**Frozen head: `1ef35e1`** on `feat/ui-audit-harness` (pushed; PR #111). CI, `pr-guards`
and SonarCloud are green there and `pytest -q` is `1395 passed, 6 skipped`. A fix that
changes the hash moves the runs to the new hash; nothing runs on an unfrozen tree.
Supersedes, for this sprint: the day plans in `docs_recovery/USER1_TASKS.md`,
`USER2_TASKS.md` and `USER3_TASKS.md`. Their role and ownership sections still apply.

This plan closes G2, G3, G4, the G5 decision and the release decision. It is a plan,
not evidence: **no gate is called until its record is read by the owner**. The rules
added to `AGENTS.md` (Gate sprint rules; now Gate run rules) and `docs/COLLABORATOR.md` govern it.

## Why four days, and why not fewer

The engineering left is hours: the audit is clean, the four fake harnesses pass, each
run sheet is one session (G2 ≈2–3 h, G3 ≈2–3 h, G4 ≈1–2 h), and the G4 sheet now exists.
What cannot be compressed is **G5**, which needs real people who did not write the code,
and the **release PR**, which needs a collaborator author and a green CI run.

- **Floor: 3 days (target 2026-12-16).** Reachable only if the G5 sessions are already
  booked by D1 and the release PR is opened on D2 evening.
- **Target: 4 days (2026-12-17).** Includes one buffer evening for the G5 sessions.
- **Slip: 5 days (2026-12-18).** If the D1 review changes the head, the runs move to D2
  morning and everything shifts one day.
- Never below 3: a gate that has no independent runner, or a G5 decision with no real
  sessions, is recorded as "not called", not faked to hit a date.

## The rules for this sprint

1. **Independence is the only requirement.** Any person who did not author the code
   under test may run a gate sheet. The owner's AI-assisted commits count as the
   owner's authorship, so the owner cannot run G2–G5 as evidence. The named runner is
   the default, not a requirement.
2. **One runner may clear two gates in one sitting.** A runner independent of both
   fixes may run G2 and G3 back to back (≈4–6 h) and post two records; a third hour adds
   G4.
3. **Head freeze.** Paste `git log -1 --oneline` into the record before the first
   action. Do not push the tested branch while a run is in flight; a changed head voids
   the run and it is repeated.
4. **One fix round per gate, on the next working day.** A failed gate gets one fix and
   one re-run; a second failure stops the sprint and goes to the owner's cut list.
5. **Only the owner moves a gate row**, after reading the record. A reviewer never edits
   the gate table, `docs/STATE.md` or `docs_recovery/EVIDENCE.md`.
6. **Daily line.** Every person posts one line per working day on PR #111
   (done / next / blocker, or "no change"). Silence by 18:00 is a blocker.
7. **Evidence format.** Paste the run sheet's record template verbatim, with real
   values. `--fake` output never counts. App-window captures only, each under 300 KB.
8. **The floor rule.** No gate is skipped to protect the date. If a runner or a G5
   session is missing on the day, D4 records "not called — no independent runner" and
   the release decision is made without it, in writing.

## Day by day

| Day | Date | User 1 (owner) | User 2 | User 3 |
| --- | --- | --- | --- | --- |
| D1 | Mon 12-14 | Reviews handled; **freeze the head at 12:00**; confirm the G4 sheet; book the G5 sessions; record the PR #111 merge route | Review PR #111 (audit measurement + tests), then run `docs/RUN_SHEET_G2.md` in the afternoon and post the record | Review PR #111 (dialog/styles/captures), then run `docs/RUN_SHEET_G3.md` in the afternoon and post the record |
| D2 | Tue 12-15 | Read the G2/G3 records; update `EVIDENCE.md` and the gate rows; one fix round only if a gate failed | Run G4 (`docs/RUN_SHEET_G4.md`, 1–2 h); G5 session 1 | G4 runner if free; G5 sessions 2–3 |
| D3 | Wed 12-16 | Fill in the G5 decision pack (`docs_recovery/G5_DECISION_PACK.md`); release PR opened by a collaborator from the tested head; CI green | G5 session 4; policy/safety answers | G5 session 5; capture pack |
| D4 | Thu 12-17 | Approve as code owner, merge the release PR; record the G5 decision; retro; update `STATE.md`/`HANDOFF.md` | Retro line in the daily log | Retro line in the daily log |

If the head changes on D1 after the review, the two runs move to D2 morning, G4 to D2
afternoon, G5 to D3 and D4, and the release/decision to D5 (Fri 2026-12-18).

## Per-person checklist

### User 1 — owner

- [x] D1 morning: head frozen at `1ef35e1` (all three checks green); PR #111 review
      checklist written (`docs/REVIEW_PR111.md`) and the reviewers asked on the PR.
- [ ] D1 morning: review comments handled; the merge route recorded (owner merge or
      collaborator review branch).
- [ ] D1: the G4 sheet names Calculator and its refusals (it is already in `docs/`); the
      G5 sessions are booked with people who did not write the code.
- [ ] D2: `EVIDENCE.md` and the gate rows updated only from records you read.
- [ ] D2: at most one fix round per gate; a decision in writing if a gate is not called.
- [ ] D3: decision pack filled in from the rows (`docs_recovery/G5_DECISION_PACK.md`, thresholds
      already fixed); release PR opened by a collaborator (never an owner PR).
- [ ] D4: release merged without admin rights; G5 decision written; `STATE.md`,
      `HANDOFF.md`, `DAILY_LOG.md` current.

### User 2 — `@AzerNaouai`

- [ ] D1: review PR #111 — `scripts/ui_audit.py` measurement fixes and their tests —
      APPROVE or REQUEST CHANGES with reasons. If you cannot run G2 that day, say so by
      12:00 and the slot goes to any other independent runner.
- [ ] D1: run `docs/RUN_SHEET_G2.md`, post the record template verbatim (head hash, full
      suite, fake harness results, run ids, statuses, step messages, the `Edit` result,
      the refusals, the 150% result, the kill switch).
- [ ] D2: run `docs/RUN_SHEET_G4.md`; if G2 failed, one fix or one re-run — not both.
- [ ] D3: answer what Once will and will not do, for the go/no-go pack.
- [ ] D4: retrospective line.

### User 3 — `@Hedi-Choukeni`

- [ ] D1: review PR #111 — `ui/components/parameter_dialog.py`, `ui/styles`,
      `ui/strings.py` and the captures — APPROVE or REQUEST CHANGES. If you cannot run
      G3 that day, say so by 12:00 and the slot goes to another independent runner.
- [ ] D1: run `docs/RUN_SHEET_G3.md`, post the record template verbatim (head hash,
      `accept_repair.py --fake`, baseline, failed run, picked target, refusals, retry,
      skipped prior step, history, restart, stale target).
- [ ] D2: G4 runner if free; if G3 failed, one fix round inside your allowed files.
- [ ] D3: the go/no-go capture pack (app windows only) and the UI claims.
- [ ] D4: retrospective line.

## What completes the sprint

- G2, G3, G4: a read record and the owner's gate-row update, or a written "not called"
  with the reason.
- G5: a decision recorded (go / no-go / defer) with the sessions listed.
- Release: PR merged or explicitly deferred, with the reason.
- `STATE.md`, `HANDOFF.md`, `EVIDENCE.md`, `DAILY_LOG.md` current.

## If a slot is missed

A missed run does not extend the sprint. The owner asks any independent person (a
colleague who has not touched `engine/`, `ui/`, or the fix under test) to run the same
sheet the next day. If nobody can, the D4 outcome records the gate as
"not called — no independent runner" and the release decision is made without it.
