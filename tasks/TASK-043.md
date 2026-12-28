# TASK-043 — Standing cross-review and increased daily load for User 2 and User 3

Lane: `gate` + `docs` · Difficulty: `normal` · Owner review required: `no` ·
Label: `lane/owner`, `gate/g2`, `gate/g3` · Size: `S`

## Goal

From 2026-12-28, until the owner says stop:

- User 2 (`@AzerNaouai`) and User 3 (`@Hedi-Choukeni`) review each other's work for **everything**
  they do, not only the 15 owner-queue items and the two initial peer reviews.
- Both users raise their daily task target so the release deadline can be met.
- The coding agents of both users are told about the new review duty and the higher load.

## Rules written down

- `docs_recovery/REVIEW_QUEUE_2026-12-26.md`: "Standing cross-review policy — from 2026-12-28,
  until the owner says stop", "Increased daily load (owner decision 2026-12-28)" and "Coding
  agent notice (2026-12-28)".
- `docs_recovery/USER2_TASKS.md` and `docs_recovery/USER3_TASKS.md`: the coding-agent notice at
  the top and item 7 of the current assignment.
- `docs_recovery/BALANCE_PLAN_2026-12-26.md`: decision 9.
- `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`.
- A notice comment on PR #112 that tags both users and states the new duty and the higher load.

## Files allowed

- `docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `docs_recovery/USER2_TASKS.md`,
  `docs_recovery/USER3_TASKS.md`, `docs_recovery/BALANCE_PLAN_2026-12-26.md`,
  `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`,
  `docs_recovery/DAILY_LOG.md`, `docs/ai_engineering_log.md`, `tasks/TASK-043.md`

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

- The standing rule, the daily minimum target and the coding-agent notice are in the queue, both
  task files, the balance plan, the handoff, the resume file, `docs/STATE.md` and `docs/PLAN.md`.
- A notice comment is posted on PR #112 that tags both users and states the new duty and the
  increased load.
- The coding-agent notice is at the top of `USER2_TASKS.md`, `USER3_TASKS.md` and `RESUME.md`.
- No product code changed, no gate row moved, no freeze moved.
