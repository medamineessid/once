# Gate freeze — authoritative code head

Status: current · Last verified: 2026-12-21 · Owner: User 1 (`@medamineessid`)

Authoritative frozen code head: `e3e6c70` (`e3e6c70bccd34f72c0322d690fbaa8317dcaecb9`)

## Rules

1. The freeze applies to code and tests. Check out the frozen commit detached before
   the first action:

   ```bash
   git fetch origin
   git switch --detach e3e6c70
   git log -1 --oneline
   ```

   Paste that output into the gate record. A run on any other code head is void.

2. Read the active run sheet and task brief from the docs head on
   `origin/pilot/integration`, not from the checked-out frozen tree. Docs corrections
   after the freeze live on the docs head, not inside the frozen commit. For example:

   ```bash
   git show origin/pilot/integration:docs/RUN_SHEET_G2.md
   git show origin/pilot/integration:tasks/TASK-025.md
   ```

3. A docs correction does not move the frozen head. A new freeze updates this file and
   every active run sheet and task brief together on the docs head, then announces the
   new head on PR #112 before any run.

4. Active gate docs must name only this head for the frozen checkout and must point at
   `origin/pilot/integration` for the docs. `tests/test_gate_freeze_docs.py` checks this
   so a stale sheet cannot return silently.

## Why this exists

Issue #132 (2026-12-21): a runner checked out `e3e6c70` detached and found that the
copies of `docs/RUN_SHEET_G2.md` and `tasks/TASK-025.md` inside that commit still named
the superseded `fed15d9` and said any other head voids the run. PR #130 had corrected the
docs on `pilot/integration` after `e3e6c70` was cut. The code head was always `e3e6c70`;
the stale text was an older docs copy inside the frozen commit.

Historical note: `e3e6c70` superseded `fed15d9`, which superseded `1ef35e1`, before any
gate run.
