# TASK-042 — Assign the human review of the owner's recent work to User 2 and User 3

Lane: `gate` + `docs` · Difficulty: `normal` · Owner review required: `no` ·
Label: `lane/owner`, `gate/g2`, `gate/g3` · Size: `S`

## Goal

The owner wrote every code and docs change from 2026-12-18 to 2026-12-26 (TASK-030 to TASK-041),
and every `- Human review:` line in `docs/ai_engineering_log.md` since 2026-12-17 is blank. The
log is append-only, so those lines cannot be filled later. Give each pending human review to a
collaborator who did not author it, split by ownership and effort:

- **User 2 (`@AzerNaouai`)** — 8 items: engine, safety/approval gate, controller, QA/CI, defect
  scan, gate-head docs, QA-stack owner fixes.
- **User 3 (`@Hedi-Choukeni`)** — 7 items: recorder/drafts (`ai/provider.py`), recording service
  and launcher, UI confirmation checkboxes, modal cleanup, status enums, balance-plan docs.

The full table is `docs_recovery/REVIEW_QUEUE_2026-12-26.md`. Each item names the brief, the
commit, what to check and the targeted test command. One verdict comment per item on PR #112
(`APPROVE`, `REQUEST CHANGES`, or `ESCALATE`). A verdict is not a gate record and moves no row.

## Files allowed

- `docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `docs_recovery/USER2_TASKS.md`,
  `docs_recovery/USER3_TASKS.md`, `docs_recovery/BALANCE_PLAN_2026-12-26.md`,
  `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`, `docs/STATE.md`, `docs/PLAN.md`,
  `docs_recovery/DAILY_LOG.md`, `docs/ai_engineering_log.md`, `tasks/TASK-042.md`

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

- `REVIEW_QUEUE_2026-12-26.md` lists every pending owner item with one named reviewer and what to
  check.
- `USER2_TASKS.md` and `USER3_TASKS.md` name the items for each person; the balance plan and the
  handoff point to the queue.
- GitHub review requests: User 2 on PR #154 and PR #112; the queue is posted on PR #112.
- No product code changed, no gate row moved, no freeze moved.
