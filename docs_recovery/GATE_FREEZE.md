# Gate freeze — authoritative code head

Status: current · Last verified: 2026-12-25 (head re-confirmed for G2 after a collaborator question;
no re-freeze) · Owner: User 1 (`@medamineessid`)

Authoritative frozen code head: `421070b` (`421070bf7cb5c9de137a3e1b91ca2b639a6118e0`)

This head supersedes `6585635`, which superseded `e3e6c70`, which superseded `fed15d9`, which
superseded `1ef35e1` — all before any G2/G3/G4 run was made. `421070b` is the head of PR #140
(`fix(editor): derive a step's safety class again when its kind changes`), merged into
`pilot/integration` as `1cce42f`. The code change is `e6879b3`; the PR also adds
`tasks/TASK-030.md` and the engineering-log entry. PR #140 is owner-authored (AI-assisted); it
is not independent gate evidence and the owner cannot run G2–G5 to clear it.

## Head confirmed for G2 — 2026-12-25

User 2 asked which revision to use for the G2 acceptance. User 2 had a prepared, clean worktree at
`6585635`, and two plan pages on the docs head (`docs_recovery/NEXT_WINDOW_PLAN.md` rule 2 and its
D1 row, and `docs_recovery/ACCELERATION_PLAN_2026-12-21.md` lanes A/B/E) still told a runner to
check out `6585635`. That is a documentation defect: the freeze and the G2 sheet said `421070b`,
the plans said `6585635`, and the plans were wrong.

**Answer: use `421070b`. Discard the `6585635` worktree.** A run on `6585635` is void, because that
head predates PR #139 (QA tooling) and PR #140 (`engine`/editor safety re-derivation). `app.py`,
`ui/shell.py` and `ui/main_window.py` are identical between the two heads, so the launch symptom in
issue #143 is not a reason to prefer the older head. The plans are corrected, and
`tests/test_gate_freeze_docs.py` now fails if an active plan tells a runner to check out another
head.

**Code after the freeze.** Three code commits landed on `pilot/integration` after `421070b`:
`86c5399` (launched-window wait, slow-typing merge), `ce86190` (destructive-step confirmation,
replay pacing, failed-step name) and `dc29469` (recording noise filter, `integrations/uia_targeting.py`).
They are outside G2's scope. The owner did not move the freeze, because a new freeze would split
G3's passed evidence (run on `421070b`) from G2's. A future G2 on newer code needs a new owner
freeze through the procedure in rule 3.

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

G3 was called **PASS on 2026-12-22** from the record posted on PR #112 on this frozen head (12:45
UTC, corrected 13:31 UTC). G2 is not called, G4 is withdrawn, G5 is DEFER; PR #112 stays unmerged.

## Historical note

Issue #132 (2026-12-21): a runner checked out `e3e6c70` detached and found that the
copies of the active docs inside that commit still named an older head. The docs-head
read rule above was added then. The same rule applies to `421070b`: its copies of the
gate sheets and TASK-025/026 are older than the docs head on `origin/pilot/integration`.
