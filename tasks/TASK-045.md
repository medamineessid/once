# TASK-045 — Major vs routine: only major items come to the owner

Lane: `docs` · Difficulty: `easy` · Owner review required: `no` ·
Label: `lane/owner` · Size: `S`

## Goal

Owner decision (2026-12-29): "I'm not giving my ownership, but unless it's pretty major I
don't want to bother with it." Ownership is unchanged. The owner keeps `.github/CODEOWNERS`,
the `main` protection (code-owner review and the `CI` check), the gate rows, the release
decision and the rules in `AGENTS.md`. Only a **major** item comes to the owner window. The
two users close **routine** work without the owner, on a cross-review verdict and green CI.

This rule builds on TASK-043 (standing cross-review) and TASK-044 (delegation and fixed
owner window). It runs until the owner says stop in writing in
`docs_recovery/REVIEW_QUEUE_2026-12-26.md` or `docs_recovery/HANDOFF.md`.

## Major — waits for the owner window (17:00)

- Any PR with base `main`: the release. Only the owner merges to `main`, and only from
  `pilot/integration`. Another branch is not a release path.
- Product code: `engine/`, `integrations/`, `recorder/`, `storage/`, `controller/`, `ui/`,
  `ai/`, `app.py`. The approval gate, safety classes, step kinds and the one execution path
  are never routine.
- Guards, CI and dependencies: `.github/`, `scripts/verify.ps1`,
  `scripts/check_pr_guards.py`, `scripts/check_log_append_only.py`, `requirements*.txt`,
  `pyproject.toml`, `setup.cfg`.
- Rules and gate state: `AGENTS.md`, `docs/RUN_SHEET_G2.md`, `G3`, `G4`,
  `docs_recovery/EVIDENCE.md`, `docs_recovery/GATE_FREEZE.md`, the gate table in
  `docs_recovery/HANDOFF.md`, a gate row, a gate call.
- The deadline, the daily minimum, the owner window, this rule, or ending the policy.

A PR that touches one major path is major as a whole. The other user still posts the
cross-review verdict first, covering the whole diff; the owner reads only the major files.

## Routine — no owner step

- A new task brief under `tasks/` with a new TASK id (the brief lists `tasks/TASK-0NN.md`
  itself under "Files allowed").
- `qa/` and `tests/` (tests, helpers, the QA framework), test fixtures, and app-window
  captures under `shots/` (each under 300 KB).
- Routine docs: `docs_recovery/HANDOFF.md` (not the gate table), `RESUME.md`,
  `DAILY_LOG.md`, `USER2_TASKS.md`, `USER3_TASKS.md`, `BALANCE_PLAN_2026-12-26.md`,
  gate-record text and `docs/evidence/` added with a gate record, and sync lines in
  `docs/STATE.md` and `docs/PLAN.md` that record a change already decided (no new capability
  claim, no gate row move, limits unchanged).
- An append to `docs/ai_engineering_log.md` (append only; never edit an old line) and
  `.gitignore` entries for build output.

## How a routine item is closed

1. The other user posts one cross-review `APPROVE` verdict per `docs/REVIEW_PROMPT.md`.
2. `CI` and `pr-guards` pass and the PR touches no major path.
3. The author or the reviewer merges it into `pilot/integration` with a normal merge (no
   admin override, no force-push, never `main`).
4. The merge hash is written in the daily line on PR #112.

If an item is hard to classify, treat it as major and post it for the window.

## PR #156 ruling (2026-12-29)

`feat(qa): publish evidence-based QA framework to main` is major as it stands: its base is
`main` (a release decision) and it changes `.github/workflows/tests.yml`.

- Routine part (`qa/`, `tests/`, `docs_recovery/HANDOFF.md`, `RESUME.md`, `docs/STATE.md`,
  `docs/PLAN.md`, `.gitignore`, `tasks/TASK-028.md`, the log append): move it to a PR
  against `pilot/integration` from a branch based on `pilot/integration`; User 3
  cross-reviews it; close it under the routine rule.
- The 22-line `.github/workflows/tests.yml` change stays a small major PR for the owner
  window, after the QA files are on `pilot/integration`.
- The release to `main` stays with the owner and comes from `pilot/integration`.

Outcome (2026-12-29): PR #156 was closed without a merge. 19 of its 21 QA and test files
are byte-identical to `pilot/integration`; `qa/profiles.py` differs only by the pilot-only
`tests/test_repair.py`; `qa/quality_gates.py` differs only by the floors lowered to
`main`'s baseline; and `.github/workflows/tests.yml` on `pilot/integration` already runs
the QA profiles. No split is needed. Comment:
https://github.com/medamineessid/once/pull/156#issuecomment-8193895894

## Guard change

`scripts/check_pr_guards.py` no longer lists `docs/ai_engineering_log.md` as owner-only, so
a routine log append can pass the guard inside a brief. The append-only check in
`scripts/verify.ps1` still refuses any edit to an old log entry. `.github/CODEOWNERS` is
unchanged.

## Files allowed

- `tasks/TASK-045.md`, `scripts/check_pr_guards.py`, `tests/test_check_pr_guards.py`
- `docs_recovery/REVIEW_QUEUE_2026-12-26.md`, `docs_recovery/USER2_TASKS.md`,
  `docs_recovery/USER3_TASKS.md`, `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`,
  `docs/STATE.md`, `docs/PLAN.md`, `docs/COLLABORATOR.md`, `docs/WORKING_AGREEMENT.md`,
  `docs_recovery/DAILY_LOG.md`, `docs/ai_engineering_log.md`

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `recorder/`, `ui/`, `ai/`, `app.py`
- `.github/`, `scripts/verify.ps1`, `scripts/check_log_append_only.py`
- Gate rows in `docs_recovery/HANDOFF.md` and `docs_recovery/EVIDENCE.md` stay with the owner.

## Acceptance commands (run yourself)

```
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest tests/test_check_pr_guards.py tests/test_docs_index.py tests/test_governance_docs.py tests/test_team_plan_docs.py tests/test_gate_freeze_docs.py -q
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs/ai_engineering_log.md
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
```

Expected: guard tests pass, both append-only checks PASS, Ruff clean, `docs/STATE.md` <= 80
lines, `docs/PLAN.md` <= 120 lines.

## Done when

- The major list, the routine list, the routine closure steps and the PR #156 ruling are in
  the review queue, both task files, the handoff, `RESUME.md`, `docs/STATE.md` and
  `docs/PLAN.md`.
- `scripts/check_pr_guards.py` no longer blocks a routine log append, with a test.
- A reply is posted on PR #156 with the ruling.
- No product code changed, no gate row moved, no freeze moved.
