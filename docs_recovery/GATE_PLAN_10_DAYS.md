# 10-day gate sprint — 2026-12-14 → 2026-12-23

Status: active plan, 2026-12-13
Owner: User 1 · Default runners: User 2 (G2, G4), User 3 (G3)
Tested head at sprint start: `0322360` on `feat/ui-audit-harness` (pushed; PR #111)
Supersedes, for these ten days: the day plans in `docs_recovery/USER1_TASKS.md`,
`USER2_TASKS.md` and `USER3_TASKS.md`. Their role and ownership sections still apply.

This plan closes G2, G3, G4, the G5 decision and the release decision. It is a plan,
not evidence: **no gate is called until its record is read by the owner**. The rules
added to `AGENTS.md` (Gate sprint rules) and `docs/COLLABORATOR.md` govern it.

## Why ten days is enough

The engineering left is small: the audit is clean, the four fake harnesses pass, and
both run sheets take one session each (G2 ≈2–3 h, G3 ≈2–3 h). What has kept the gates
open is runner availability, not code. The sprint therefore fixes the calendar, not
the scope: one run session per gate on D2, one fix round maximum, and a written
decision on D10 even if a run is missing.

## The rules for these ten days

1. **Independence is the only requirement.** Any person who did not author the code
   under test may run a gate sheet. The owner's AI-assisted commits count as the
   owner's authorship, so the owner cannot run G2–G5 as evidence. The named runner is
   the default, not a requirement.
2. **One sitting may clear two gates.** A runner independent of both fixes may run G2
   and G3 back to back (≈4–6 h) and post two records.
3. **Head freeze.** Paste `git log -1 --oneline` into the record before the first
   action. Do not push the tested branch while a run is in flight; a changed head
   voids the run and it is repeated.
4. **One fix round per gate.** A failed gate gets one fix and one re-run inside two
   days. A second failure stops the sprint and goes to the owner's cut list; the pilot
   is not extended silently.
5. **Only the owner moves a gate row**, after reading the record. A reviewer never
   edits the gate table, `docs/STATE.md` or `docs_recovery/EVIDENCE.md`.
6. **Daily line.** Every person posts one line per working day on PR #111
   (done / next / blocker, or "no change"). Silence by 18:00 is a blocker.
7. **Evidence format.** Paste the run sheet's record template verbatim, with real
   values. `--fake` output never counts. App-window captures only, each under 300 KB.
8. **Weekend is buffer.** D6–D7 carry no scheduled sessions: they absorb a fix round
   or a missed run, never new scope.

## Day by day

| Day | Date | User 1 (owner) | User 2 | User 3 |
| --- | --- | --- | --- | --- |
| D1 | Mon 12-14 | Handle PR #111 review comments; publish the G4 sheet (app, steps, refusals); merge #111 — or record the route used if branch protection blocks an owner merge | Review PR #111 (audit measurement + tests), APPROVE or REQUEST CHANGES; confirm the G2 slot | Review PR #111 (dialog/styles + captures), APPROVE or REQUEST CHANGES; confirm the G3 slot |
| D2 | Tue 12-15 | Freeze the head and pin the hash; read each record within 24 h | Run `docs/RUN_SHEET_G2.md` end to end; post the record verbatim | Run `docs/RUN_SHEET_G3.md` end to end; post the record verbatim |
| D3 | Wed 12-16 | Triage findings; open at most one fix round per gate | One fix or one re-run for G2 (not both); otherwise G4 support | One fix or one re-run for G3 (not both); otherwise G4 support |
| D4 | Thu 12-17 | Read the G2/G3 records; update `EVIDENCE.md` and the gate rows | Run G4 as the independent runner if you hold the slot | Run G4, or prepare the go/no-go capture pack |
| D5 | Fri 12-18 | G5 sessions 1–2 with people who did not write the code | Answer the policy/safety questions in the decision pack | G5 sessions 3–4 support and captures |
| D6–D7 | Sat–Sun | buffer | buffer | buffer |
| D8 | Mon 12-21 | Write the G5 decision pack; admit no new scope | Review the pack's safety claims; APPROVE or name the mismatch | Review the pack's UI claims; APPROVE or name the mismatch |
| D9 | Tue 12-22 | Release PR green on CI; approve as code owner | Author the release PR if asked (branch protection needs a collaborator author) | Second review of the release PR |
| D10 | Wed 12-23 | Record the G5 decision, the retrospective, and update `STATE.md` / `HANDOFF.md` | Retrospective line in the daily log | Retrospective line in the daily log |

## Per-person checklist

### User 1 — owner

- [ ] D1: PR #111 review comments handled; the G4 sheet names one UIA-capable app, its
      steps, and the expected refusals; the merge route for #111 is recorded.
- [ ] D2: the head hash is frozen and pasted into every record; no push to it.
- [ ] D3: at most one fix round per gate; a decision in writing if a gate is not called.
- [ ] D4: `EVIDENCE.md` and the gate rows updated only from records you read.
- [ ] D5–D8: three to five G5 sessions with people who did not write the code.
- [ ] D9: release PR with a collaborator author, CI green, owner approval, no admin merge.
- [ ] D10: G5 decision written; `STATE.md`, `HANDOFF.md`, `DAILY_LOG.md` current.

### User 2 — `@AzerNaouai`

- [ ] D1: review PR #111 — `scripts/ui_audit.py` measurement fixes and their tests —
      APPROVE or REQUEST CHANGES with reasons. Confirm the D2 slot or hand it to another
      independent runner on D1.
- [ ] D2: run `docs/RUN_SHEET_G2.md` and post the record template verbatim (head hash,
      full suite, fake harness results, run ids, statuses, step messages, the `Edit`
      result, the refusals, the 150% result, the kill switch).
- [ ] D3: if G2 failed, one fix or one re-run — not both; leave the tree clean.
- [ ] D4: run G4 if you are its independent runner.
- [ ] D5: answer what Once will and will not do, for the go/no-go pack.
- [ ] D8: review the pack's safety claims.
- [ ] D9: author the release PR if the owner asks.
- [ ] D10: retrospective line.

### User 3 — `@Hedi-Choukeni`

- [ ] D1: review PR #111 — `ui/components/parameter_dialog.py`, `ui/styles`,
      `ui/strings.py` and the captures — APPROVE or REQUEST CHANGES. Confirm the D2 slot
      or hand it to another independent runner on D1.
- [ ] D2: run `docs/RUN_SHEET_G3.md` and post the record template verbatim (head hash,
      `accept_repair.py --fake`, baseline, failed run, picked target, refusals, retry,
      skipped prior step, history, restart, stale target).
- [ ] D3: if G3 failed, one fix round inside your allowed files; no engine edits.
- [ ] D4: run G4, or prepare the capture pack.
- [ ] D5: the go/no-go capture pack (app windows only) and the UI claims.
- [ ] D8: review the pack's UI claims.
- [ ] D9: second review of the release PR.
- [ ] D10: retrospective line.

## What completes the sprint

- G2 and G3: a read record and the owner's gate-row update, or a written "not called"
  with the reason.
- G4: the same.
- G5: a decision recorded (go / no-go / defer) with the sessions listed.
- Release: PR merged or explicitly deferred, with the reason.
- `STATE.md`, `HANDOFF.md`, `EVIDENCE.md`, `DAILY_LOG.md` current.

## If a slot is missed

A missed D2 run does not extend the pilot. The owner asks any independent person (a
colleague who has not touched `engine/`, `ui/`, or the fix under test) to run the same
sheet on D3. If nobody can, the D10 outcome records the gate as
"not called — no independent runner" and the release decision is made without it.
