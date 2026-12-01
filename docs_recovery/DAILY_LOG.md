# Daily log — pilot

Owner: User 1 (`@medamineessid`). Entries are written by whoever performed the work and must say
which checks were actually run. An entry is not evidence that a gate passed.

## 2026-11-30 — D1 preparation (owner work carried out by the AI agent; owner review pending)

- **Purpose, checked against `PURPOSE.md`:** "Once records what you do on your desktop and repeats
  it faithfully — and when the screen has changed, it stops and asks instead of guessing." One
  sentence, no app list, no runtime LLM.
- **P0 list:** `PILOT_REQUIREMENTS.md` §3, P0-01 through P0-13, adopted without removals. Nothing is
  ticked; `EVIDENCE.md` has one empty row per P0.
- **Interface contract:** `PILOT_PLAN.md` §5 adopted as written. The owner confirmed it; confirmation
  from User 2 and User 3 at kickoff is still pending, so **G0 is prepared, not accepted**.
- **Roles:** User 1 `@medamineessid` 8.5 days; User 2 `@AzerNaouai` 10 days (engine, resolver,
  replay, policy); User 3 `@Hedi-Choukeni` 10 days (recorder, review/repair UI, history).
- **Branches:** `pilot/integration` and `pilot/u1-acceptance` created from `6bd5e04`. The docs
  package remains in open PR #40, which is still awaiting a human review.
- **U1-2:** wrote `scripts/probe_policy_bypass.py` and `scripts/probe_consent.py` with four tests
  in `tests/test_probe_scripts.py`. Both probes fail against the unfixed baseline as intended;
  output is in `evidence/safety-probe-baseline.log`. This is **not** G1.

### Falsification rules, in my own words

1. If the approval bypass or the cloud-consent gate cannot be shown green with a probe and tests,
   feature work stops. A desktop app that cannot enforce its own rules is not ready.
2. If a renamed file breaks the workflow and a human cannot point at the new control and retry from
   that step, the general-product claim is wrong. Write the failure and change the product claim;
   do not add a guess.
3. If the second app needs special-case code, this is a per-app tool. Narrow `PURPOSE.md` and say
   so instead of adding an app-name branch.
4. If fewer than three of five people recognise the pain and can name a task they would record, do
   not widen the product. Write the demand result and keep it personal or stop.

A written stop with evidence is a result. Continuing after a failed gate is the failure.

### Next

Run D2 acceptance only after User 2's safety PRs merge and G1 is called. Do not record F1 evidence
before G2, repair evidence before G3, or second-app evidence before G4.
