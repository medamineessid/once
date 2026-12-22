# Gate freeze — authoritative code head

Status: current · Last verified: 2026-12-22 (re-freeze after PR #140) · Owner: User 1 (`@medamineessid`)

Authoritative frozen code head: `421070b` (`421070bf7cb5c9de137a3e1b91ca2b639a6118e0`)

This head supersedes `6585635`, which superseded `e3e6c70`, which superseded `fed15d9`, which
superseded `1ef35e1` — all before any G2/G3/G4 run was made. `421070b` is the head of PR #140
(`fix(editor): derive a step's safety class again when its kind changes`), merged into
`pilot/integration` as `1cce42f`. The code change is `e6879b3`; the PR also adds
`tasks/TASK-030.md` and the engineering-log entry. PR #140 is owner-authored (AI-assisted); it
is not independent gate evidence and the owner cannot run G2–G5 to clear it.

## Rules

1. The freeze applies to code and tests. Check out the frozen commit detached before
   the first action:

   ```bash
   git fetch origin
   git switch --detach 421070b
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

## Why this freeze changed on 2026-12-22

1. User 2's QA Framework stack (#136/#137/#138) was integrated by the owner in PR #139
   (`6fa983a`): `qa/`, CI QA profiles, the fail-closed hardening stack and publication-prep
   corrections. The owner also fixed the SonarCloud failures in `c8678fc`: the S5863
   reliability bug on #136 and the duplicated QA test fixture moved to `tests/qa_helpers.py`
   for #137. This is test tooling; it does not change app behaviour.
2. User 3's G3 attempt on `6585635` (PR #112, 2026-12-21) found one remaining blocker: an
   editor-built `CLICK_UI_ELEMENT` step kept the old kind's `READ_ONLY` safety class, so the
   runner refused the click before the provider ran. PR #140 (`421070b`, code commit
   `e6879b3`, brief `tasks/TASK-030.md`) re-derives `safety` with `classify_safety` when the
   editor changes a step kind. User 3 did not author this fix and may rerun G3 on this head.

A G3 run record was posted on PR #112 on 2026-12-22 (12:45 UTC, corrected 13:31 UTC) on this frozen
head and awaits the owner read; **no gate is called** (G2, G3, G4 and G5 stay **not called**).
G4 is withdrawn (no eligible independent runner); PR #112 stays unmerged.

## Historical note

Issue #132 (2026-12-21): a runner checked out `e3e6c70` detached and found that the
copies of the active docs inside that commit still named an older head. The docs-head
read rule above was added then. The same rule applies to `421070b`: its copies of the
gate sheets and TASK-025/026 are older than the docs head on `origin/pilot/integration`.
