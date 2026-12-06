# Resume here (for any coding agent)

Status: current
Last verified: 2026-12-05 · `pilot/integration` head `b4331ed`
Owner: owner


Read this first when taking over with zero context.

## Read order

1. `docs_recovery/HANDOFF.md` — **live state**: current head, blockers, who does what next.
2. `docs_recovery/EVIDENCE.md` — what is actually proven (L0-L3) and what is not.
3. `docs/STATE.md` — owner summary of capabilities/defects.
4. `docs/PLAN.md` — short plan/status table.
5. `AGENTS.md` — rules and safety invariants.

## Resume commands

```bash
git fetch origin
git switch pilot/integration
git pull --ff-only
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe scripts/probe_policy_bypass.py
./.venv/Scripts/python.exe scripts/probe_consent.py
```

## Current state (2026-12-05)

- Branch/head: `pilot/integration` @ `b4331ed` (PR #76 merged).
- G1: **not called**. #74 is open. User 2 pushed PR #77 (`fix/g1-desktop-approval-provenance`, `20c1921`); owner reviewed it (no engine code written): code fix looks good, targeted tests `29 passed`, #74 repro refused, probes green, full suite `1186 passed, 6 skipped`. PR #77 is blocked by `pr-guards` (needs `Task:` line / owner-only path guard) and needs rebase on `b4331ed`.
- P0-03: Partial (blocked by #74/G1). P0-05: Partial (independent rerun pending). P0-13: Passed (L1+L2).
- Do not call gates, do not claim real-desktop evidence, do not commit to `main`.

## Local-worktree caveats (may exist; do not commit)

- modified `ui/pages/home.py`
- untracked `tasks/TASK-005.md`, `tasks/TASK-006.md`, `tmp/`
- `shots/tmp/` is ignored local-only evidence

## Update protocol (required after every meaningful PR/session)

Update these files in the same PR as the work:

- `docs_recovery/HANDOFF.md` — change "Last verified", head, gate/blocker status, and "Who does what next".
- `docs_recovery/EVIDENCE.md` — add/adjust only when there is real evidence; never mark gate acceptance without the gate.
- `docs/STATE.md` — update when capabilities/defects change.
- `docs/PLAN.md` — keep short (<=120 lines) and factual.
- `docs_recovery/DAILY_LOG.md` and `docs/ai_engineering_log.md` — append-only records.
- This file (`docs_recovery/RESUME.md`) — update the "Current state" block and head.

If you are unsure, record uncertainty as "not verified" / "Partial" rather than guessing.
