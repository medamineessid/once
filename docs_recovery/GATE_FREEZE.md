# Gate freeze — authoritative code head

Status: current · Last verified: 2026-12-29 (G3 re-run record on `ad54891` read and called Passed; frozen head unchanged) · Owner: User 1 (`@medamineessid`)

Authoritative frozen code head: `ad54891` (`ad548918de213dd283a82813158cd58f937bcb20`)

This head supersedes `421070b`, which superseded `6585635`, which superseded `e3e6c70`, which
superseded `fed15d9`, which superseded `1ef35e1`. The frozen head includes PR #152 (replay:
destructive-step confirmation, pacing, failed-step name), PR #153 (modal dialogs) and the
status-comparison fix in `c87bdf4`. The last merged code commit before it is `9c62d49` (merged
as `943812a`); the last non-docs commit before the frozen head is `c87bdf4`
(`fix(ui): read run and step statuses through the engine enums`). The frozen head is on
`pilot/integration`. It is owner-authored (AI-assisted); it is not independent gate evidence
and the owner cannot run G2–G5 to clear it.

## Re-freeze for G2 — 2026-12-26

**Decision: move the frozen head from `421070b` to `ad54891` before any G2 run.**

The 2026-12-25 answer kept `421070b`. On that head the G2 sheet cannot complete its own
steps, for reasons already fixed after that head:

1. `CLOSE_APPLICATION` is `SafetyClass.DESTRUCTIVE`. On `421070b` the runner always refuses a
   destructive step (the per-run confirmation was added in `ce86190`). G2 step 1 records a
   Notepad task that closes Notepad and replays it end to end, so the run would stop at the
   close step for a known, fixed reason.
2. On `421070b` `RecordingService.stop()` leaves its stopping flag set, so a second
   **Start recording** is refused until Once restarts (`e85e5da`). G2 needs at least four
   recordings (steps 1, 2 and 4).
3. `421070b` lacks the launched-window wait and slow-typing merge (`86c5399`) and the
   recording-noise filter (`dc29469`). The owner's 2026-12-23 Notepad practice showed that
   these are needed for a recorded Notepad replay to work.

The `#96` `Edit`/`Document` click path is not changed by those commits. The new head also
includes the `QMessageBox` cleanup (`9c62d49`) and the status-enum comparison fix (`c87bdf4`).
G2 is not called and no run was in flight, so no run is voided by this move.

**Cost, written down:** G3 was passed on `421070b` on 2026-12-22 (the repair loop). G3 stays
**Passed 2026-12-22** for `421070b`; on `ad54891` the repair panel and approval flow changed
(destructive-step checkboxes in `ui/pages/repair.py`, `ce86190`), so the G3 evidence does not
cover this head. Before any release that includes code after `421070b`, the owner must decide
whether a G3 re-run on this head is needed. This is a known gap, not a silent pass.

**Answer for User 2:** use `ad54891`. Discard any worktree at `6585635` or `421070b`; a run on
either is void. The 2026-12-25 "use `421070b`" answer is superseded. The new head was
announced on PR #112 before any run.

**Code after the freeze.** No product code. The last product-code commit before the freeze is
`c87bdf4`; commits after the frozen head were docs-only until 2026-12-29, when TASK-045
changed `scripts/check_pr_guards.py` and `tests/test_check_pr_guards.py` (the engineering log
is no longer an owner-only path for a routine append). That does not change app behaviour or
this frozen head; gate runners still check out `ad54891`.

**Baseline on `ad54891`** (owner checks, not gate evidence): full suite `1686 passed, 6 skipped`; four
`accept_*.py --fake` reports `PASS` with `acceptance_claim: false`; Ruff clean; policy probe
`REFUSED`; consent probe `0 network calls / 1 network call`; `g1_review.py` exit 0. No
real-desktop run has been made on this head.

## G3 re-run decision — 2026-12-26

**Decision: a G3 re-run on `ad54891` is required before a release from this head; assigned to
User 3 (`tasks/TASK-041.md`, `docs_recovery/BALANCE_PLAN_2026-12-26.md`).**

The 2026-12-22 G3 pass was made on `421070b`. After it, the frozen head changed the repair
approval path (`ce86190`/`61ad55f`: destructive-step confirmation in `ui/pages/repair.py`,
`ui/components/approval_panel.py`, `ui/pages/editor.py`, step pacing, failed-step name), the
modal dialogs (`9c62d49`) and the UI status comparisons (`c87bdf4`). G3's central step is
"save, approve, retry" through the repair panel, so the `421070b` record does not cover the
changed panel and approval flow. All those changes are owner-authored; User 3 did not author
the repair panel or the retry backend, so the independence basis of the 2026-12-22 record still
holds. G3 stays **Passed 2026-12-22 on `421070b` only**; the re-run record on `ad54891` is read
by the owner and recorded in `EVIDENCE.md` like any other record. The row moves only after that
read.

**Update 2026-12-29:** User 3 posted the re-run record on `ad54891` on 2026-12-26 (PR #112
comment `8094645958`). The owner read it and called **G3 Passed 2026-12-29 on `ad54891`**; the
earlier `421070b` pass stays history. The frozen code head stays `ad54891`; no code merge was
made.

## Head confirmed for G2 — 2026-12-25 (superseded 2026-12-26)

User 2 asked which revision to use for the G2 acceptance. User 2 had a prepared, clean worktree at
`6585635`, and two plan pages on the docs head (`docs_recovery/NEXT_WINDOW_PLAN.md` rule 2 and its
D1 row, and `docs_recovery/ACCELERATION_PLAN_2026-12-21.md` lanes A/B/E) still told a runner to
check out `6585635`. That is a documentation defect: the freeze and the G2 sheet said `421070b`,
the plans said `6585635`, and the plans were wrong.

**Answer at that time: use `421070b`.** The answer is now superseded by the 2026-12-26 re-freeze
above. A run on `6585635` is still void, because that head predates PR #139 (QA tooling) and
PR #140 (`engine`/editor safety re-derivation). `app.py`, `ui/shell.py` and `ui/main_window.py`
are identical between `6585635` and `421070b`, so the launch symptom in issue #143 is not a
reason to prefer the older head. The plans are corrected, and `tests/test_gate_freeze_docs.py`
fails if an active plan tells a runner to check out another head.

## Rules

1. The freeze applies to code and tests. Check out the frozen commit detached before
   the first action:

   ```bash
   git fetch origin
   git switch --detach ad54891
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

## Why the freeze changed on 2026-12-22

1. User 2's QA Framework stack (#136/#137/#138) was integrated by the owner in PR #139
   (`6fa983a`): `qa/`, CI QA profiles, the fail-closed hardening stack and publication-prep
   corrections. The owner also fixed the SonarCloud failures in `c8678fc`: the S5863
   reliability bug on #136 and the duplicated QA test fixture moved to `tests/qa_helpers.py`
   for #137. This is test tooling; it does not change app behaviour.
2. User 3's G3 attempt on `6585635` (PR #112, 2026-12-21) found one remaining blocker: an
   editor-built `CLICK_UI_ELEMENT` step kept the old kind's `READ_ONLY` safety class, so the
   runner refused the click before the provider ran. PR #140 (`421070b`, code commit
   `e6879b3`, brief `tasks/TASK-030.md`) re-derives `safety` with `classify_safety` when the
   editor changes a step kind. User 3 did not author this fix and may rerun G3 on that head.

G3 was called **PASS on 2026-12-22** from the record posted on PR #112 on `421070b` (12:45
UTC, corrected 13:31 UTC). G2 is not called, G4 is withdrawn, G5 is DEFER; PR #112 stays
unmerged.

## Historical note

Issue #132 (2026-12-21): a runner checked out `e3e6c70` detached and found that the
copies of the active docs inside that commit still named an older head. The docs-head
read rule above was added then. The same rule applies to every frozen head: its copies of the
gate sheets and TASK-025/026 are older than the docs head on `origin/pilot/integration`.
