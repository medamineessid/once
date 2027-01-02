# G5 decision pack — real-user sessions and the go/no-go decision

Status: prepared, no session run · 2026-12-13 · updated 2026-12-22 (0 participants; "G2 record read" precondition unmet — no G2 record) · updated 2026-12-29 (observer eligibility answered: no team member is eligible; G5 stays DEFER)
Last verified: 2026-12-29 · no participant has been observed yet
Owner: User 1 (owner) · Sessions may be run by any team member who did not
write the code the participant uses, with the owner present or reading the record

G5 is the only gate that measures a person, not the software. This pack makes it
answerable in one afternoon per participant instead of an open-ended pilot, and
it fixes the thresholds **before** any session so the decision is not shaped by
the result.

## The question G5 answers

> Can a person who did not build Once take a repetitive task from their own
> work, record it, understand what they are approving, and replay it — and would
> they trust it enough to use it again next week?

Nothing wider. G5 does not measure speed against a stopwatch, does not test a
second application (that is G4), and does not test the repair loop unless G3 has
already been called.

## Preconditions (all required)

- [ ] G2 record read (and G3 if the session includes a repair).
- [ ] The participant did **not** write any code in this repository.
- [ ] The participant's real machine, their real task, their real data — with
      their consent, and with a backup of anything the task modifies.
- [ ] No network: the app runs with its normal local data folder; no cloud
      analysis is enabled for the session.
- [ ] Consent script read and answered (below). A participant may stop at any
      moment and their data is deleted.

## Consent, in plain words (read it out, 2 minutes)

- "This is a local program on your computer. Nothing is sent anywhere."
- "I will watch you use it and write notes. I will not type for you."
- "May I take screenshots of the app window only? Not of your whole screen, not
  of your documents, and not of anything else on the desktop."
- "Your task may change files. We will back up the folder first, and I will stop
  the run if it targets something you did not choose."
- "You can stop and I will delete the recording and the notes."

Record only the answers (yes/no), never the participant's name in the evidence
document — use `P1`, `P2`, …

## Owner answer 2026-12-29 — observer eligibility

User 3 asked on PR #112 (`8068234493`) whether another eligible observer runs the P3–P4
sessions or which flow outside User 3's authorship User 3 may observe.

**Owner answer (2026-12-29):** a G5 session uses the recorder and the recording flow, which
User 3 authored, and the review/approval/run part, which the owner authored; User 2 also
authored engine and approval files on that flow. Therefore User 3 cannot observe P3–P4
sessions, no other eligible observer exists on the team, and the owner cannot self-clear.
G5 stays **Not called — DEFER** (0 participants). A session may run only under an observer
who wrote no code in this repository, with the owner reading the record first; the
preconditions above still apply.

## Session script (35 minutes)

| Minutes | Step |
| --- | --- |
| 0–3 | Consent, back up the target folder, close unrelated windows |
| 3–5 | Participant opens Once and finds "Create automation" unaided |
| 5–15 | Participant records a task they actually do (5–10 actions) |
| 15–22 | Participant reviews the draft, reads the approval text aloud, approves once, runs once |
| 22–28 | If a step fails naturally: participant points at the control and approves the retry (only if G3 passed) |
| 28–35 | Debrief questions, then stop |

Rules for the observer: do not touch the keyboard or mouse; if the participant
asks how to proceed, answer with a question, not a click; write down the exact
moment they hesitate.

## What to record per participant

Copy one row per person into the session table:

```
Participant:            P1
Date / Windows build:
Task (one line, no client names):
Did they complete a run unaided?         yes / no / with help (what help)
Time to first approved run:              __ min
Did they read the approval text?         yes / partly / no (quote)
Did any run touch a target they did not approve?   yes / no
If yes: what happened, and did the run stop?
Repair attempt (if reached):             succeeded / failed / not reached
Would they use it weekly?                1–5
Would they trust it with a real folder?  1–5
Biggest blocker in their words (quote):
Consent to app-window captures:          yes / no
Screenshots taken (paths):               —
Anything NOT checked:
```

Never write an aggregate that the rows do not support. "3 of 4 completed" is a
count, not a claim about all users.

## The decision, fixed in advance

All three need at least **three** participants who did not write the code.

- **GO** — at least 3 of 5 complete one approved run unaided, none reports a run
  touching a target they did not approve, and the median trust answer is ≥ 4/5.
- **GO WITH CONDITIONS** — the run works but one named usability blocker repeats
  (for example the approval text is not understood). Conditions are listed, with
  the person who owns each and a date; the pilot repeats only that step.
- **DEFER** — between 40% and 60% completion, or fewer than three participants
  observed. The gate stays **Not called**; the reason and the next date are
  written down.
- **NO-GO / STOP** — any run performed a mutating action the participant did not
  approve, or a participant cannot tell whether an action is read-only. This is
  a safety failure, not a usability finding: stop, open an issue against the
  approval path, and do not continue sessions until it is fixed and reviewed.

A single "it clicked the wrong thing" is a **stop**, regardless of the other
scores. The gate is about trust in the gate, not about averages.

## What invalidates a session

- The participant wrote code in this repository (not independent).
- The run used `--fake`, a harness, or a scripted fixture instead of the real app.
- The desktop changed mid-run (another app stole focus, a display scale changed).
- A capture was taken without consent, or shows more than the app window.
- The observer typed, clicked, or approved on the participant's behalf.

An invalid session is listed as such and does not count toward the three.

## After the sessions (owner only)

1. Paste the rows and the captures into the review thread; keep the participant
   identifiers only.
2. Write the decision paragraph: GO / GO WITH CONDITIONS / DEFER / STOP, with
   the counts that support it and the rows that do not fit.
3. Move the G5 row in `docs_recovery/HANDOFF.md` and `docs_recovery/EVIDENCE.md`
   to the decision, citing the record. Only the owner moves a gate row.
4. If the decision is GO, the release decision (D4) uses it. If DEFER or STOP,
   the release does not ship and `STATE.md` says why in one line.
5. Delete participant data and captures the consent did not cover.

## What this pack does not do

- It does not create G5 evidence by existing. G5 is **not called** until rows
  from real people exist.
- It does not replace G2–G4: a good session on a build whose gates were never
  called is a usability data point, not a gate result.
