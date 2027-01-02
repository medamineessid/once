# TASK-047 — Document every step (including issues); resolve PR #112 conflicts

Lane: `docs` · Difficulty: `easy` · Owner review required: `yes` ·
Label: `lane/owner` · Size: `S`

## Goal

Owner decision (2026-12-29): "make it a rule for everyone every single step should be well
documented even the issues". Every person and every coding agent writes down every step in
the same session, including GitHub issues. The owner also asked to find why PR #112 is
`DIRTY` and fix it.

## Rule — applies to the owner, User 2, User 3 and every coding agent

- Write down every step in the same session, before the next step: what you did, why, the
  exact command or action, the real result, and the next step.
- This covers planning, edits, test runs, failed attempts, decisions, reviews, gate runs,
  PRs and merges.
- GitHub issues count as steps. When you open, comment on, label or close an issue, write
  the reason, the evidence (command output, commit hash, link) and the next step in the
  issue itself and in the repo record (task brief, `DAILY_LOG.md`, `HANDOFF.md`, or the log
  entry).
- An undocumented step is not finished. If a step is blocked, record the blocker and the
  question. Do not leave silent work.
- Append-only files stay append-only: add a new entry, never edit old lines.
- A brief, PR or review verdict without this record is incomplete. The other user asks for
  the missing record before a verdict or merge.

## PR #112 conflict — cause and fix

- **Cause:** `main` `b1bc1a0` (PR #151 README refresh) changed `README.md`,
  `docs/README.md` and `docs/ai_engineering_log.md` after the branch point, so PR #112
  (`pilot/integration -> main`) was `DIRTY` with three conflicts.
- **Fix (`0b4fc57`):** merged `origin/main` into `pilot/integration`. Kept `main`'s
  refreshed `README.md`; kept the pilot `docs/README.md` line and added `CONTRIBUTING.md`;
  put `main`'s 2026-12-23 log entry first and appended the pilot entries after it (prefix
  mode). Docs only; no product code; frozen code head stays `ad54891`.
- **Release:** stays **DEFER** (G2 has no record; no owner approval review on #112). The
  owner said he bypasses peer review for #112; recorded on the PR comment.

## Files allowed

- `tasks/TASK-047.md`, `AGENTS.md`, `docs/WORKING_AGREEMENT.md`, `README.md`,
  `docs/README.md`, `docs/STATE.md`, `docs/PLAN.md`
- `docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `docs_recovery/USER2_TASKS.md`,
  `docs_recovery/USER3_TASKS.md`, `docs_recovery/RESUME.md`, `docs_recovery/HANDOFF.md`,
  `docs_recovery/D4_RELEASE_DECISION.md`, `docs_recovery/DAILY_LOG.md`,
  `docs/ai_engineering_log.md`

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `recorder/`, `ui/`, `ai/`, `app.py`
- `.github/`, `scripts/verify.ps1`, `scripts/check_log_append_only.py`
- Gate rows in `docs_recovery/HANDOFF.md` and `docs_recovery/EVIDENCE.md` stay with the owner.

## Acceptance commands (run yourself)

```
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest tests/test_docs_index.py tests/test_governance_docs.py tests/test_team_plan_docs.py tests/test_gate_freeze_docs.py tests/test_check_pr_guards.py -q
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs/ai_engineering_log.md
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/main docs/ai_engineering_log.md
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
```

Expected: doc and guard tests pass, all append-only checks PASS, Ruff clean, `docs/STATE.md`
<= 80 lines, `docs/PLAN.md` <= 120 lines.

## Done when

- The rule is in `AGENTS.md`, the review queue, both task files, `RESUME.md` and
  `docs/WORKING_AGREEMENT.md`.
- PR #112 has no conflicts with `main`; the cause and the fix are recorded in
  `HANDOFF.md`, `D4_RELEASE_DECISION.md`, both logs and a comment on PR #112.
- No product code changed, no gate row moved, no freeze moved, no merge to `main`.
