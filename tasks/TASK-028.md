# TASK-028 — QA Framework v1.1/v1.2: baseline, evidence integrity, attribution, parser hardening and protected CI

Lane: `tests` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/tests`, `qa-framework` · Size: `L`

## Status

Owner authorization: 2026-12-21. The QA Framework v1.1/v1.2 stacked work that is
already implemented and independently audited on local branches is **authorized**
under this brief before publication. No earlier brief covered it (`tasks/TASK-001.md`
through `tasks/TASK-027.md` do not). This brief authorizes the scope only: it does
not approve the implementation, does not verify the local audit, and does not call
any gate. The branches stay local until this brief is on `pilot/integration`; then
publish the stacked PRs in order and put `Task: tasks/TASK-028.md` in every PR body.

## Goal

Give Once a QA Framework baseline that reports test evidence honestly, ties every
result to the real Git commit and author, hardens JUnit XML parsing against malformed
or ambiguous input, and protects the CI workflow and tests that enforce those rules.
This removes the risk of untraceable QA output or a weak parser accepting bad
evidence. Nothing user-visible changes in the desktop app.

## Scope (all five parts)

1. **QA Framework baseline** — one documented, repeatable local/CI QA entry point
   and baseline report for the repository.
2. **Evidence integrity** — QA artefacts validate their inputs and fail closed on
   missing, duplicated, contradictory or corrupt records; they never silently repair
   or overclaim a result. `--fake` or synthetic runs are never gate evidence.
3. **Git attribution** — every QA result records the real commit, branch and author
   from Git without rewriting identity, forging an author or hiding an AI
   co-author/co-committer trailer.
4. **JUnit/parser hardening** — JUnit XML and related parser input rejects malformed
   XML, missing required attributes, duplicate cases, unknown keys and oversized or
   unsafe paths with a plain message and a logged failure; it never applies partial
   data.
5. **Protected CI workflow/test changes** — CI workflow and test additions that run
   the QA checks, with owner review required before merge and no change that
   weakens, skips or removes an existing guard or branch protection.

## Files allowed

- The QA Framework files on the preserved local stacked branches. Paste
  `git diff --stat` for each PR and list every file in the PR body.
- `tests/` — new or updated QA Framework tests only; owner code-owner review is
  required.
- `.github/workflows/tests.yml` — protected CI workflow changes only; owner
  code-owner review is required. Do not remove or weaken an existing check.
- `scripts/` — QA Framework scripts only. Do not edit `scripts/verify.ps1` or
  `scripts/check_log_append_only.py`.
- `docs/evidence/` — QA evidence notes only, never real-desktop or gate claims.

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `ui/`
- `docs/STATE.md`, `docs/ai_engineering_log.md`, `docs_recovery/`,
  `docs/RUN_SHEET_G2.md`, `docs/RUN_SHEET_G3.md`, `docs/RUN_SHEET_G4.md`
- `tasks/` (read this brief; do not edit it)
- approval gate, kill switch, cleanup, run history or step schema
- branch protection settings, admin merge, force-push, or any push to a protected ref
- new dependencies without the `dependency-approved` label and a reason in the PR

## Acceptance commands

Run on the published stacked branch and paste the real output tails in each PR:

```bash
.venv\Scripts\python.exe -m pytest -q <the QA Framework test files you changed>
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\ruff.exe check .
.venv\Scripts\ruff.exe format --check .
```

Also paste the exact parser-audit command and its real output. Do not write
"parser audit passing" without the command and output lines. If a test fails, fix
the cause; do not skip, delete or weaken a check to get green.

## Screenshots

`none — no UI change`

## Out of scope

- No gate claim (G2–G5 stay not called) and no release decision.
- No product feature, UI, engine, storage, controller or integration change.
- No real-desktop run, no full-desktop capture and no evidence-level upgrade.
- No rewriting Git history or author identity of the existing branches.
- No change to branch protection or CODEOWNERS.

## Notes

- The owner has not seen the local branches yet. Push the stack only after this
  brief is on `pilot/integration`, then open one PR per logical change with its base
  branch and parent PR named in the body.
- The author of a PR cannot approve or merge it; the owner reviews every PR. The
  protected CI and test changes still need the owner's code-owner approval.
- If a file outside "Files allowed" is needed, stop and ask the owner.
