# Defect analysis: why our defects happened, and how to find the next ones

Status: current
Last verified: 2026-12-26 · `pilot/integration` `ad54891`
Owner: owner

This page reads the whole engineering log and answers three questions: why the
documented defects happened, what check stops each cause, and how to search for
the mistakes we have not found yet. It is a review of the record, not a gate
record. No gate moves because of this page.

Source: `docs/ai_engineering_log.md` (append-only), `docs/gaps-and-risks.md`,
`docs/known_limits.md`.

## What the record shows

Counted on 2026-12-24 with a local script over
`docs/ai_engineering_log.md`:

| Measure | Value |
| --- | --- |
| Log entries | 217 |
| Entries whose defect line says "no defect found" | 20 |
| Entries whose defect was in our own first attempt | 73 |
| Entries that mention Windows, Linux, POSIX or a path | 86 |
| Entries that mention docs, a brief, a run sheet or a status file | 66 |
| Entries that mention CI, SonarCloud or a pull request | 40 |

The remaining grouping below is a reading of the text, not a machine count.
Examples cite log entries by their title, because the log is append-only and
entries keep their text.

## The eight causes

### 1. We trusted a fact about the environment that was not true

A test expected a POSIX byte size on Windows. Focus capture passed on Linux and
failed on the Windows runner. `python` is not on PATH on Windows. The venv
`python.exe` is a launcher, so its pid is not the window's process. The package
shipped no fonts, so every glyph was a box.

Why: one machine, one shell and one OS were treated as the truth.

### 2. The code called something that did not exist

`proposal.steps`, `build_workflow_from_task`, `set_workflow`,
`Sidebar.is_on`. Some of these stayed latent for weeks.

Why: the call was written against an imagined API, and no tool checks a call
site. The project has no static type check.

### 3. Two sources of truth for one rule

The review preview and the approval gate disagreed about one workflow. Two
validator sets existed. A second safety classifier appeared. Four copies of
`main()` existed in the harness scripts.

Why: a rule was copied instead of shared.

### 4. A status word claimed more than the evidence

A `REPORT` step returned `SUCCEEDED`. A close reported success with
`windows_closed=0`. A capture was called "rewritten" when it was byte-identical.

Why: the default rule was "it did not fail, therefore it worked".

### 5. Qt objects and threads had no owner

The worker was deleted twice. A modal dialog in a test hung the event loop. A
thread kept acting after `close()`. The kill switch was not armed during a run.

Why: no single pattern for worker life, cancellation and dialogs.

### 6. A safety rule read the label, not the payload

Every click was classified `REVERSIBLE`. The runner never read `step.safety`. A
step kind change kept the old safety class. An approval could be constructed by
hand.

Why: the rule was written for the common case, and the bad case was not written
first.

### 7. The record and the code moved apart

A run sheet named a frozen head that had been replaced. The append-only check
compared with the wrong base branch. Documents denied features that had shipped.

Why: the hash lived in the prose, not in the command.

### 8. The harness itself was wrong

An acceptance workflow could never have run. A probe checked a module that never
existed. The UI audit measured hidden widgets.

Why: no harness was ever tested against a known-bad input.

## Cases found after the first pass

### 2026-12-25 — an active plan told a runner to use a superseded head

User 2 prepared a clean worktree at `6585635` for the G2 acceptance and then saw that the G2
sheet names `421070b`. User 2 stopped and asked which revision to use. The question was right:
`docs_recovery/GATE_FREEZE.md`, `docs/RUN_SHEET_G2.md` and `tasks/TASK-025.md` all said
`421070b`, but `docs_recovery/NEXT_WINDOW_PLAN.md` (rule 2 and the D1 row) and
`docs_recovery/ACCELERATION_PLAN_2026-12-21.md` (lanes A/B/E and one checkpoint) still told a
runner to check out `6585635`.

This is cause 3 (two sources of truth for one rule) on top of cause 7 (the record and the code
moved apart). The guard existed and did not cover the whole set: `tests/test_gate_freeze_docs.py`
checked the run sheets and briefs, not the plans that tell a person what to do first.

Cost: one prepared worktree thrown away, and a working day lost on a question that no page
should have raised.

Fix: both plans now name `421070b` and mark `6585635` as superseded; `GATE_FREEZE.md` records
the answer and the reason; `tests/test_gate_freeze_docs.py` now fails if a plan tells a runner
to check out another head. The negative check was run: the same rule reports `6585635` on the
text from `51a0371` and nothing on the corrected text.

Lesson for the search above: guard the **instruction**, not only the record. A page that says
"use this hash" is a second source of truth the moment the hash moves.

### 2026-12-26 — a freeze kept a head that could not finish its own run sheet

The 2026-12-25 answer kept the G2 freeze on `421070b` and said the later code was "outside
G2's scope". That was wrong. Three facts show it:

- `CLOSE_APPLICATION` is `DESTRUCTIVE`. On `421070b` the runner always refuses a destructive
  step; per-run confirmation arrived in `ce86190`. G2 step 1 records a Notepad task that closes
  Notepad and replays it end to end, so it would stop at the close step for a known reason.
- On `421070b` `RecordingService.stop()` leaves its stopping flag set (`e85e5da`), so a second
  **Start recording** is refused until Once restarts. G2 needs at least four recordings.
- `421070b` lacks the launched-window wait and slow-typing merge (`86c5399`) and the recording
  noise filter (`dc29469`), which the owner's 2026-12-23 Notepad practice showed are needed.

This is cause 7 again (the record and the code moved apart): the freeze doc listed the later
commits but judged them "outside G2's scope" without checking the sheet against each one.

Decision: re-freeze at `ad54891` (last code commit `c87bdf4`) on 2026-12-26, discard worktrees
at `6585635` and `421070b`, and announce the head on PR #112 before any run. Cost, written in
`GATE_FREEZE.md`: G3's passed record is on `421070b`; the repair panels changed after it, so a
release with newer code needs an owner decision on a G3 re-run.

Lesson: before freezing a head, read the active sheet and check each post-freeze code commit
against its steps. A freeze that cannot finish its own sheet is not a freeze.

## Triage of the pattern-scan hits — 2026-12-26

The first run on 2026-12-24 had 9 hits. Decision for each, and why:

| Hit | Decision | Why |
| --- | --- | --- |
| 7 `status-string-compare` in `ui/pages/activity.py`, `home.py`, `my_automations.py`, `ui/shell.py` | Fixed in `c87bdf4` | The statuses are `WorkflowStatus` and `StepStatus` enums. The comparisons now read the enum values, so a renamed status cannot drift silently. |
| `ui/components/formatting.py:188` `except _TARGET_PARSE_ERRORS: pass` | Accepted | Display-only title fallback. A bad target JSON keeps the step message and action label; the target is validated and refused elsewhere. A log line here would add noise without changing behaviour. |
| `integrations/windows_desktop.py:1131` `except ExecutionError: pass` | Accepted | The value pattern failed, so the code falls through to focused keyboard input and returns a failed result if that fails too. The comment says why; no error is hidden. |

After `c87bdf4`: `patterns scanned: 7 hits: 2` (both accepted). `--strict` still exits 1 on
the 2 accepted hits; that is intended, because the tool is a review list, not a gate.

## What stops each cause

Ordered by value for the effort. The first two are missing today.

| # | Check | Stops cause | Evidence today |
| --- | --- | --- | --- |
| 1 | Static type check in CI (`mypy` with PySide6 stubs, or `pyright`) | 2 | Missing |
| 2 | A journey test per page that presses every control and fails on any exception | 2, 5 | Partial (`tests/test_shell.py`) |
| 3 | One owner function per rule, plus a test that both callers agree | 3 | Partial (policy object, `docs/ai_engineering_log.md` 2026-11-04) |
| 4 | A status is set only with a named proof field; a doc claim names a command or a hash | 4, 7 | Partial (evidence levels in `AGENTS.md`) |
| 5 | Write the bad case first for every safety class | 6 | Yes (classifier and gate tests) |
| 6 | Test each harness against a known-bad sample | 8 | Missing |
| 7 | Print `git log -1 --oneline` in the same command that uses the head | 7 | Yes (gate run rules) |
| 9 | A test that every active page's head instruction equals the freeze | 3, 7 | Yes since 2026-12-25 (`tests/test_gate_freeze_docs.py`) |
| 8 | Put a cause label in every log entry, then count per cause | all | Missing |

## How to search for mistakes we have not found

Cheap and high yield first.

1. **Scan the tree for the pattern of each known cause.**
   `scripts/scan_defect_patterns.py` does the mechanical part: bare
   `except: pass`, a modal message box outside startup, hardcoded user paths,
   byte-size assertions, `time.sleep` in product code, a status string compared
   by hand, and `is` against a string literal.

   First run on 2026-12-24 found 9 hits: 2 in `bare-except-pass`
   (`ui/components/formatting.py:188`, `integrations/windows_desktop.py:1131`)
   and 7 in `status-string-compare` across `ui/pages/` and `ui/shell.py`.
   Each one is a place to look, not a proven defect. Two cases were quiet on
   purpose: `app.py` startup-failure boxes, and the label map in
   `ui/components/formatting.py`, which is the single place that turns a status
   into words. Six `time.sleep` references stayed quiet because each one is an
   injected `sleep` parameter, not a fixed delay.
2. **Check the calls, not only the tests.** Run a type checker over
   `engine/`, `controller/`, `storage/` and `ui/`. A name that does not exist
   is a defect that no runtime test will find until that button is pressed.
3. **Break the invariant on purpose.** Delete the gate check, the fingerprint
   comparison and the kill-switch arm in a scratch branch, then run the suite.
   If it stays green, the test that should exist does not exist. This is the
   only method here that finds unknown unknowns.
4. **Feed bad input.** Property-based tests that generate corrupt JSON, unknown
   step kinds, duplicate targets and forged approvals. Every one must be
   refused with a plain message.
5. **Inject faults.** Kill the app during a write, corrupt `once.db`, remove a
   folder's write permission, fill the disk.
6. **Change the machine.** A clean Windows account, no repository, no
   development Python, and the packaged build. Then a Linux run of the
   engine and storage tests.
7. **Prove the negative, one line per feature.** For every step kind, page and
   Settings switch, write one line: what would be wrong here, and what shows it
   is not. A blank line is a hole.
8. **Read real run logs.** The owner's own runs in December found causes 1, 5
   and 6 that no test found. A failed run id and a `once.log` tail are the best
   source of unknown problems.
9. **Use a person who did not write the code.** The gate sheets already require
   this.

## Tools checked for the professional fix

Checked 2026-12-24. Versions are what the sources state; none is installed.

| Need | Pick | Why | Source |
| --- | --- | --- | --- |
| Type check | `mypy` 2.5.0 with `types-PySide6` 6.10.3.0 (mypy plugin for signals) | Ships a CPython 3.14 wheel; the Qt project documents this setup; the stub package has a plugin for signal types | <https://pypi.org/project/mypy>, <https://pypi.org/project/types-PySide6>, <https://doc.qt.io/qtforpython-6/developer/fix_type_hints.html> |
| Mutation test | `mutmut` 3.10.0, scoped to changed files, nightly for the full run | Works with pytest; scoping keeps a pull request cheap | <https://pypi.org/project/mutmut>, <https://www.valentinog.com/blog/mutation-testing-python> |
| Pattern scan | `scripts/scan_defect_patterns.py` (stdlib, no network) | No new dependency; the rules are the eight causes above | this repository |

Notes from the sources: `mutmut` 3 needs `fork()`, so it cannot run on Windows
natively; WSL or the Linux CI job is the place for it. `mypy` needs a version
that targets 3.12 syntax, which the formatter already targets.

### Decision 2026-12-26 — mypy and mutmut are deferred

Not adopted now. Reasons: (1) no gate or release decision is blocked by them; (2) adding a
type checker to CI needs a clean baseline or the check is always red, and triaging existing
errors is a separate task; (3) `mutmut` needs `fork()` and cannot run natively on Windows, so
it is CI-only work; (4) a new dependency needs owner review. Trigger to start: before the next
release decision, run mypy with `types-PySide6` in a scratch branch on `engine/`, `controller/`,
`storage/` and `ui/`, record the error count, and write a brief if the count is small enough
to fix. The pattern scan and the test suite stay the active checks.

### Decision 2026-12-26 — PR #112 stays open and DEFER

PR #112 (`pilot/integration` -> `main`) is open with a merge conflict (`DIRTY`). It stays
unmerged: G2 is not called, G5 has 0 participants, and the release conditions in
`docs_recovery/D4_RELEASE_DECISION.md` are unmet. Rebuilding the release head now would give
a green CI run without gate evidence, so no rebase or merge is made. The owner revisits it
after a read G2 record and a G5 decision.

### Case 2026-12-26 — a work split equal in count but uneven in difficulty

**What happened.** The remaining window plan gave each collaborator one lane and two G5
sessions. Counted that way the split was even. In difficulty it was not: User 2 held the only
open gate (G2) and the only open blocker (issue #143 on User 2's own PC), while G3 was already
passed on `421070b` and User 3's only open work was PR #154 and a G3 re-run that no decision
required. A count-only split let one person carry the critical path alone.

**Why it happened.** The plan counted tasks, not open weight. The re-freeze at `ad54891` also
opened a real G3 question (the repair approval path changed after the 2026-12-22 pass), and that
decision was left open instead of being assigned.

**Fix (2026-12-26, `docs_recovery/BALANCE_PLAN_2026-12-26.md`, `tasks/TASK-041.md`):**
1. Decide the G3 re-run now: required before a release from `ad54891`, assigned to User 3 (the
   only eligible independent runner for the repair loop). Each lane now has one real-desktop
   gate run.
2. Give User 3 the #143 start-path cross-check on a clean PC from `ad54891`, so the blocker is
   separated into "User 2's machine" or "the head" instead of sitting with one person.
3. Cross peer reviews: User 2 reviews PR #154 (history grouping; User 2 owns history data
   shapes), User 3 reviews `c87bdf4` (status enums in the UI; User 3 owns the UI). One verdict
   each per `docs/REVIEW_PROMPT.md`. A peer review is not a gate record.
4. Keep G2 with User 2 (only eligible runner), keep G4 withdrawn, keep PR #112 open and DEFER.

**Check that stops it.** Compare lanes by open items and by weight (gate runs, blockers, open
PRs, review work) before posting a plan. Each lane has one gate run, one #143 item, one peer
review and two G5 rows.

## Limits of this page

The classification is a reading of the log text. The counts in the table come
from a local script and are reproducible. No tool in the table was installed or
run for this page.
