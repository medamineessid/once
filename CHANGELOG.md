# Changelog

Status: current
Last verified: 2026-12-14 · `feat/ui-audit-harness`
Owner: owner


All notable changes to Once. Dates are the day the work landed on this branch.

## 2026-12-14

### Personal-data neutralisation and README truth pass

- Removed the real author mailbox from `docs/archive/8266c03.diff` and replaced
  `C:\Users\<user>\...` machine paths with placeholders across the archive, the
  living docs, the evidence captures and the dev probe scripts. Six older
  entries in the append-only engineering log keep machine paths; editing them
  would break the append-only rule, so they are recorded as a known gap.
- README status now matches `docs/STATE.md`: smart replay is wired behind the
  default-off Settings switch, the repair loop is listed as tests-only, and the
  UI audit is PR #111, not draft PR #12.
- Repaired `tasks/TASK-005.md` (it held Python test code instead of a brief) and
  `tasks/TASK-006.md` (it named a path that does not exist and ran ruff on
  Markdown).
- Verification: `ruff check .` -> `All checks passed!`; `ruff format --check .`
  -> `399 files already formatted`; `pytest -q` -> `1395 passed, 6 skipped in
  182.18s`. Docs, evidence redaction and dev probes only; no gate was called.

## 2026-12-09

### Repair loop landed

- The repair loop is on `pilot/integration` and merged through PR #109 (`31d5b75`): migration 2 with
  saved targets, `workflow_fingerprint`, retry from the failed step, linked repairs, the panel in
  `ui/pages/repair.py`, close/navigation ownership of a live retry, and saved-target restore with a
  stale-target warning. Evidence is **tests only**; G3 is not called.
- The 14 repair commits that existed only locally were published as a fast-forward `5008f39` ->
  `43c0a40`; the record and its pre-flight checks are in `docs/integration-publish-plan.md`.

### CI and pull requests

- CI now runs on pushes to `pilot/integration`, not only `main` and pull requests
  (`.github/workflows/tests.yml`, pinned by `tests/test_ci.py`). The merge commit's own push run
  passed.
- PR #109's page kept a stale base (`5008f39`, 45 files) through three pushes; closing and reopening
  it recomputed the diff (5 commits, 16 files, `+366/-68`).

### Corrected claims

- `AGENTS.md` said the repair UI was not built; `docs/known_limits.md` denied permanent deletion that
  `delete_automation` performs; `docs_recovery/EVIDENCE.md` marked P0-06/07/10/11 "Not started"; the
  Settings acceptance-checker card did not say it runs a command the person configures. Each was
  corrected with the tests or app-window captures cited alongside it.
- This entry deliberately covers only what was verified on 2026-12-09. Earlier December changes are
  recorded per-change in `docs/ai_engineering_log.md` and `docs_recovery/DAILY_LOG.md` rather than
  reconstructed here.

## 2026-11-26

### Documentation — one living set, one archive

- Moved the agent prompts, the blocked/parked/questions notes, the autonomous
  decisions, the UX and button audits, the superseded progress files, the lane B
  notes and `ui_migration_plan.md` into `docs/archive/`, each with a historical
  note at the top; the collaborator's document became
  `docs/ai-assisted-development.md`.
- Added `docs/README.md`: an index of every living document with a status, a
  last-verified date and hash, and an owner, plus the naming rule for new docs.
- Rewrote the README, the vision, the acceptance and demo checklists, the MVP
  table and the limits page for the current product, each with an explicit
  tests-only / real-desktop / not-verified split.
- Corrected `docs/desktop_automation.md`, which said no mouse fallback existed;
  it does, at `integrations/windows_desktop.py:826`, after the element is
  re-resolved and re-verified.
- `docs/STATE.md` and `docs/PLAN.md` now record the real status of every task
  (`docs/PLAN.md` has a status table with PRs and issues).

### Verification added

- `tests/test_docs_index.py` — indexed docs exist and keep their header, README
  links resolve, archive files are marked historical, the naming rule is present.
- `tests/test_governance_docs.py` — the governance pages exist, stay within their
  line limits, and the README links them.

## 2026-11-22

### Repository — `main` is now the real line

- **PR #1 merged the lane line into `main`** with a merge commit, after CI and
  SonarCloud both passed. The lane work (workflow foundation, GUI vertical
  slice, acceptance verification, recorder and replay) is now history on
  `main`, and `lane-a-merged` remains as a review branch.
- **PR #2 archived the `8266c03` patch** in `docs/archive/8266c03.diff` before
  local `main` was reset to `origin/main`. Local `main` carried three commits
  (8266c03, 2db1087, 027894b — the A2a editor work) that `origin/main` already
  contained under other hashes.
- Tagged `main-aligned-2026-11` at the resynced tip.

### CI — the engineering-log gate is a real append-only check

- The old rule counted deleted lines with `git diff --numstat` and failed
  whenever the base copy of the log ended without a trailing newline, which
  `main`'s copy did. `scripts/check_log_append_only.py` now compares the two
  copies directly: HEAD must start with the base content byte for byte after
  CRLF normalisation. It also catches a rewrite that keeps the line count.
- `--mode boundary` is a temporary, documented exception for PR #1, whose
  branch inserted whole entries near the top of the log instead of appending.
  It requires every base line to survive in order and every inserted block to
  land at an entry boundary. `--mode prefix` remains the default, and a
  follow-up PR switches `verify.ps1` back to it with a test that a middle
  insertion fails.

### Security — SonarCloud findings fixed on the PR

- `storage/database.py` opens SQLite through a percent-encoded `file:` URI, so a
  folder name containing `?`, `#`, `%`, or a space cannot be read as a URI query
  or fragment.
- `scripts/capture_ui_shots.py` refuses any output folder outside `shots/` or
  the temp folder.
- `scripts/check_log_append_only.py` sends its git object spec on standard
  input to `git cat-file --batch`; the ref and path are still validated.
- `storage/history.py` and `storage/app_registry.py` read `sqlite3.Row` fields
  through an explicit `dict(row)` mapping (the 15 `__index__` reports were false
  positives, and the mapping makes the by-name read explicit).
- `integrations/recorder.py` no longer carries a signer branch that could never
  run: `_file_signer_windows()` is a stub returning `None`.

### Reliability — a test that was not waiting

- Three `qtbot.waitSignal()` calls in `tests/test_review_ui.py` were bare
  statements, and pytest-qt's `waitSignal` does not block unless it is used as a
  context manager. The test could therefore poll `repo/extractor.py` while
  `git merge --ff-only` was replacing it, which produced an intermittent
  `FileNotFoundError`. Each wait now wraps the action it waits for.

## 2026-11-18

### Design — one system on every screen

- Navy sidebar with the lemon Anton wordmark, a lemon active pill, and Phosphor
  24px icons at a 14px gap.
- Every page opens with a colour band: a real-count micro label, an Anton 72px
  title cropped by the band edge, and one guiding line.
- Home: clipped uppercase hero, a 128px lemon Record circle, an outlined Build
  button, three stat blocks with real numbers, and the real recent-runs list.
- My automations: each row owns Run / Open / Delete, shows a saved date and last
  status pill; unnamed drafts get a title derived from their first meaningful
  step; "Clear unnamed drafts" confirms first.
- Activity: compact band, one empty state with a 48px icon, and rows that carry
  duration and the first failure reason.
- Settings: section cards instead of group boxes.
- One button system (lemon fill, navy fill, outlined secondary, outlined red
  destructive); motion is 260ms per page transition and 220ms per dialog, and
  instant when Windows animations are off.
- Fixed while verifying: painted buttons repainted themselves inside
  `paintEvent` (Qt printed recursive-repaint errors), a band clipped its own
  guiding line, the sidebar focus ring looked like a second selected item, and
  clearing the automations list reported a stale "workflow not found".

### Reliability — the things that actually blocked a first run

- **Ctrl+Alt+Q now fires.** pynput's hotkey parser only matched keys it could
  name as characters, so on a layout without a `q` character it never triggered
  and a live probe recorded `triggered: false`. The switch tracks ctrl, alt and
  the Q virtual key itself.
- **A visible Stop button** in the footer while a run is live, cancelling
  whichever run is active (editor, home demo, or an automation row).
- **Close works on Windows 11 Notepad.** Notepad is a single-instance packaged
  app: the window belongs to a process the run did not start, and typing through
  the value pattern cannot be undone, so the close hit the app's own save prompt
  and timed out with the window still open. Close now owns a window by "new since
  launch + same image file name", answers a save prompt with "don't save" (never
  writing a file), and treats a window that vanished mid-close as closed.
- **Readable click failures:** "Could not find the 'Save' button in Notepad."
  instead of naming an internal element, and a retried step now waits 0.4s
  between attempts instead of repeating the same miss.
- **Run history** shows duration and the first failure reason, and each run can
  be repeated ("Run again") through the same approval gate as a normal run.
- **Run-time values:** `{name}` in a step is asked for at Run and substituted
  before approval; never saved.
- **Recorded drafts read as tasks:** window title changes no longer become
  steps, and launch/close steps are named "Open Notepad" / "Close Notepad".
- **Python 3.12 stays supported:** the formatter was targeting 3.14 and rewrote
  `except (A, B):` into 3.14-only syntax. Ruff now targets 3.12 and every
  affected clause is parenthesised again.

### Verification added

- `tests/test_design_v4.py` — 22 design-contract tests.
- `tests/test_run_controls.py` — Stop button and Run again routing.
- `tests/test_parameters.py` — `{name}` substitution and the asking dialog.
- `tests/test_app_starts.py` — the app opens and every page can be shown, plus
  an opt-in real-desktop Notepad test (`ONCE_REAL_DESKTOP=1`).
- `scripts/prove_notepad_flow.py` — real desktop: record → approve → run the
  Notepad task twice, with `Get-Process`-style evidence and leftover-window
  counts written to `shots/after/notepad-flow.json`.
- `scripts/shot_activity_runs.py` — Activity with real seeded runs.
