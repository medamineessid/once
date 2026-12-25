# Defect analysis: why our defects happened, and how to find the next ones

Status: current
Last verified: 2026-12-25 · `pilot/integration` `51a0371`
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

## Limits of this page

The classification is a reading of the log text. The counts in the table come
from a local script and are reproducible. No tool in the table was installed or
run for this page.
