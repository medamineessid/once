# TASK-044 — Give User 2 and User 3 room to work without the owner, with one fixed owner window

Lane: `gate` + `docs` · Difficulty: `normal` · Owner review required: `no` ·
Label: `lane/owner`, `gate/g2`, `gate/g3` · Size: `S`

## Goal

The owner wrote more than 92% of the project so far and participation is graded. From 2026-12-28,
until the owner says stop:

- The owner stops writing product code and normal docs. The owner keeps the gate role: reads
  records, moves gate rows, approves merges into `pilot/integration`, and decides the release.
- User 2 (`@AzerNaouai`) and User 3 (`@Hedi-Choukeni`) get more freedom to choose their work,
  their branches, their task briefs and the order of their work.
- The owner gives attention in one fixed window each working day, not all day.

## Rules written down

- `docs_recovery/REVIEW_QUEUE_2026-12-26.md`: "Delegation and fixed owner window — from
  2026-12-28, until the owner says stop", and the coding-agent notice.
- `docs_recovery/USER2_TASKS.md` and `docs_recovery/USER3_TASKS.md`: the top notice and item 8.
- `docs_recovery/BALANCE_PLAN_2026-12-26.md`: decision 10 and the failure paths.
- `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`.
- A notice comment on PR #112 that tags both users and states the freedom, the owner-only list
  and the owner window.

## What the two users decide alone

- The order of their own lane work; branches (`pilot/u2-*`, `pilot/u3-*`) and PRs.
- Their own task briefs under `tasks/` with a new TASK id.
- The gate runs (G2 for User 2, G3 re-run for User 3) and the gate records.
- Cross-review verdicts and owner-queue verdicts (standing rule, TASK-043).
- One fix round when a gate fails, if the fix is in their own lane.
- Docs in their own lane: task briefs, daily lines, verdict comments, gate records.

## What stays with the owner (waits for the owner window)

- Moving a gate row or calling a gate Passed or Failed.
- Editing `docs/STATE.md`, `docs_recovery/EVIDENCE.md`, `docs_recovery/GATE_FREEZE.md`, or the
  gate table in `docs_recovery/HANDOFF.md`.
- Approving and merging into `pilot/integration` (CODEOWNERS) and merging to `main`.
- Deciding the release.
- Changing the frozen code head or the rules in `AGENTS.md`.
- Naming a new deadline, ending this policy, or changing the daily minimum.

## Fixed owner window

- One 60-minute window each working day at 17:00, on the same clock as the 18:00 daily line.
- In the window the owner reads PR #112 and the open PRs, reads new gate records, answers
  ESCALATE verdicts and blockers, moves gate rows from read records, and merges or asks for
  changes.
- Outside the window the owner is not expected to answer. Work does not wait for the owner
  unless it is on the owner-only list.
- An ESCALATE verdict or a blocker that needs the owner waits at most until the next window.
  Post it on PR #112 before the window and state it in the daily line.
- The owner may answer outside the window when present, but no work depends on that.

## Guardrails

- **Gates first.** Do not push new code to `pilot/integration` while a gate run is in flight.
  A moved head voids the run. Finish the G2 and G3 re-run records on `ad54891` before any new
  code merge.
- **Independence.** The author of a fix never runs or reviews the gate that tests it. User 2
  runs G2; User 3 runs the G3 re-run. If one user fixes a failed gate, the other user runs that
  gate. A fix in the other lane goes to the other user; if neither can do it, it waits for the
  owner window.
- **One fix round per gate.** A second failure stops the gate and waits for the owner window.
- Small PRs on topic branches; cross-review verdict first, then the owner code-owner review at
  the window.
- Cross-review does not give write access to owner-only paths. `pr-guards` still blocks a PR
  that edits `engine/`, `integrations/`, `recorder/`, `storage/`, `controller/`, `.github/`,
  `tasks/`, `tests/`, `ui/`, `docs/ai_engineering_log.md`, `docs/STATE.md`, `docs/PLAN.md`,
  `AGENTS.md` or `scripts/verify.ps1` until the owner reviews and approves it at the window
  (`.github/CODEOWNERS`). A PR to `main` is a release: the owner decides it. The other user's
  cross-review verdict does not replace the owner approval.
- No admin merge, no force-push, no `--fake` gate evidence, no gate row written by a runner or
  reviewer.
- A missed daily minimum is a blocker (TASK-043).
- End condition: the policy runs until the owner says stop in writing in
  `docs_recovery/REVIEW_QUEUE_2026-12-26.md` or `docs_recovery/HANDOFF.md`.

## Files allowed

- `docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `docs_recovery/USER2_TASKS.md`,
  `docs_recovery/USER3_TASKS.md`, `docs_recovery/BALANCE_PLAN_2026-12-26.md`,
  `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`,
  `docs_recovery/DAILY_LOG.md`, `docs/ai_engineering_log.md`, `tasks/TASK-044.md`

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `recorder/`, `ui/`, `ai/`, `app.py`
- `scripts/`, `.github/`, `tests/`
- Gate rows in `docs_recovery/HANDOFF.md` and `docs_recovery/EVIDENCE.md` stay with the owner.

## Acceptance commands (run yourself)

```
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest tests/test_docs_index.py tests/test_governance_docs.py tests/test_team_plan_docs.py tests/test_gate_freeze_docs.py -q
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs/ai_engineering_log.md
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
```

Expected: guard tests pass, both append-only checks PASS, Ruff clean, `docs/STATE.md` <= 80 lines,
`docs/PLAN.md` <= 120 lines.

## Done when

- The freedom list, the owner-only list, the fixed window and the guardrails are in the queue,
  both task files, the balance plan, the handoff, `RESUME.md`, `docs/STATE.md` and
  `docs/PLAN.md`.
- A notice comment is posted on PR #112 that tags both users.
- No product code changed, no gate row moved, no freeze moved.
