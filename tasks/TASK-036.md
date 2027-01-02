# TASK-036 — Compare the append-only engineering log with the pull-request base

Lane: `engine` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/engine` · Size: `S`

## Goal

`scripts/verify.ps1` compared `docs/ai_engineering_log.md` with `origin/main`
for every run. After PR #151 added a main-only README entry, `origin/main` is no
longer a byte prefix of the integration log, so any PR to `pilot/integration`
fails the append-only check even when it only appends entries. Pick the real
comparison base without weakening the prefix rule:

1. For a pull request, use the merge base with `origin/$GITHUB_BASE_REF`.
2. For a push, use the previous head from the event payload.
3. For a local run, use the newest merge base with `origin/main` or
   `origin/pilot/integration`.

The prefix mode stays strict; no exception mode is restored.

## Files allowed

- `scripts/verify.ps1`
- `tests/test_ci.py`
- `docs/ai_engineering_log.md`, `docs_recovery/DAILY_LOG.md`
- `tasks/TASK-036.md`

## Files forbidden

- `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`
- `docs/STATE.md`

## Acceptance commands

Run on the fix PR and paste real output tails:

```bash
.venv/Scripts/python.exe -m pytest -q tests/test_ci.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1
ruff check .
ruff format --check .
```

## Screenshots

None — no UI change.

## Out of scope

- No change to the append-only rule, the log contents, or any gate state.
- No change to `docs/ai_engineering_log.md` earlier entries.

## Notes

- Found by PR #152 CI run `51564409503`: `FAIL: docs/ai_engineering_log.md
  changed earlier content since origin/main (byte 205769)` although
  `check_log_append_only.py origin/pilot/integration ... --mode prefix` passed.
- Owner-authored (AI-assisted). Tests only; no real-desktop impact.
- Checks: `pytest -q tests/test_ci.py` -> `9 passed in 0.11s`; `ruff check .`
  -> `All checks passed!`; `ruff format --check .` -> `452 files already
  formatted`; `powershell.exe -NoProfile -ExecutionPolicy Bypass -File
  scripts/verify.ps1` -> `pytest -q` `1675 passed, 6 skipped in 273.28s` and
  `ALL CHECKS PASSED` (exit 0).
- Merged to `pilot/integration` via PR #152 as `2978378` (2026-12-24); PR CI
  run `51566957515` passed in 13m9s with SonarCloud and pr-guards.
