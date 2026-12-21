# Gate freeze — authoritative code head

Status: current · Last verified: 2026-12-21 (re-freeze after PR #134) · Owner: User 1 (`@medamineessid`)

Authoritative frozen code head: `6585635` (`6585635999b29629dff85a8b0bd9ee455ab2c3c3`)

This head supersedes `e3e6c70`, which superseded `fed15d9`, which superseded `1ef35e1` — all
before any G2/G3/G4 run was made. `6585635` is the code commit of PR #134
(`fix: remove G3 repair-loop runtime blockers on frozen head`), merged into `pilot/integration`
as `414415c`. PR #134 is owner-authored (AI-assisted); it is not independent gate evidence and
the owner cannot run G2–G5 to clear it.

## Rules

1. The freeze applies to code and tests. Check out the frozen commit detached before
   the first action:

   ```bash
   git fetch origin
   git switch --detach 6585635
   git log -1 --oneline
   ```

   Paste that output into the gate record. A run on any other code head is void.

2. Read the active run sheet and task brief from the docs head on
   `origin/pilot/integration`, not from the checked-out frozen tree. Docs corrections
   after the freeze live on the docs head, not inside the frozen commit. For example:

   ```bash
   git show origin/pilot/integration:docs/RUN_SHEET_G2.md
   git show origin/pilot/integration:docs/RUN_SHEET_G3.md
   git show origin/pilot/integration:docs/RUN_SHEET_G4.md
   git show origin/pilot/integration:tasks/TASK-025.md
   git show origin/pilot/integration:tasks/TASK-026.md
   ```

3. A docs correction does not move the frozen head. A new freeze updates this file and
   every active run sheet and task brief together on the docs head, then announces the
   new head on PR #112 before any run.

4. Active gate docs must name only this head for the frozen checkout and must point at
   `origin/pilot/integration` for the docs. `tests/test_gate_freeze_docs.py` checks this
   so a stale sheet cannot return silently.

## Why this freeze changed on 2026-12-21

User 3's G3 dry-run on `e3e6c70` (2026-12-20) reported runtime blockers that stopped a real
three-step repair run before G3 could be answered:

- the visual editor's kind selector dropped the enum value, so a kind change did not apply
  and `FOCUS_WINDOW` was not offered;
- the authorized folder was not forwarded to My automations/editor runs and was not persisted;
- a retry with smart replay at its default-off setting used the old target instead of the
  picked one;
- the process clue returned the window title instead of the process image name;
- an unnamed password field was not refused;
- a failed retry read as repaired in the repair history.

PR #134 (`6585635`) fixes those and adds `scripts/show_run_evidence.py` for read-only run
ids/evidence. The G3 sheet is corrected for the real UI and Explorer property-cell picking.
No gate run has been made; G2–G5 remain **not called** and PR #112 stays unmerged.

## Historical note

Issue #132 (2026-12-21): a runner checked out `e3e6c70` detached and found that the
copies of the active docs inside that commit still named an older head. The docs-head
read rule above was added then. The same rule applies to `6585635`: its copies of the
gate sheets and TASK-025/026 are older than the docs head on `origin/pilot/integration`.
