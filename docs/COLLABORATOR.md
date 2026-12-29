# Collaborator guide

Status: current
Last verified: 2026-12-18 · 5-day handover window rules added; plan in
`docs_recovery/NEXT_WINDOW_PLAN.md`
Owner: owner


For the two collaborators and their coding agents. The rules that already live in
`AGENTS.md` and `docs/WORKING_AGREEMENT.md` still apply; this page is the
short version plus the lane split.

## Getting running

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python app.py            # the app
.\.venv\Scripts\python -m pytest -q      # tests (use --basetemp under %TEMP%)
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
python scripts/ui_audit.py               # once TASK-007 lands; helps verify, not a blocker
```

## Folders, one line each

| folder | what lives there | who owns it |
| --- | --- | --- |
| `engine/` | the deterministic core, workflows, validators, executor | owner |
| `storage/` | SQLite schema, migrations, workflow JSON | owner |
| `recorder/` | event capture and redaction | owner |
| `controller/` | Qt-free services the UI calls | owner |
| `integrations/` | desktop, browser, coding-agent boundaries | owner |
| `ui/` | PySide6 widgets and pages only | lanes may work here |
| `tests/` | every test, mirrors the package layout | lanes may work here |
| `docs/` | decisions, specs, the append-only engineering log | owner for the log |
| `scripts/` | verify gate, fixtures, audit tools | owner for the gate |
| `tasks/` | one brief per task | owner writes, lanes read |

Read `docs/PLAN.md` for the three-lane order, task sizes and evidence levels.

## Lane permissions

- **Lane A — replay core (owner only):** `engine/`, `integrations/`,
  `recorder/`, `storage/`, `controller/`, the step schema,
  `docs/ai_engineering_log.md` and `docs/STATE.md`. Lanes B and C never edit
  these paths, even for a one-line fix.
- **Lane B — app experience:** may edit `ui/`, including
  `ui/styles/__init__.py`, **only when the brief lists the path**. May also
  edit UI test files listed in the brief and capture app-window screenshots.
- **Lane C — proof and delivery:** may edit `tests/`, packaging scripts named
  in the brief (`once.spec`, `scripts/packaging_spike.py`), `docs/DEMO.md` and
  `docs/evidence/`. No other `scripts/` or `docs/` path.

`.github/CODEOWNERS` records the owner review for each of these areas. It is a
review map, not permission to edit an owner-only path.

## 5-day handover window (2026-12-18 → 2026-12-22)

Users 2 and 3 take the remaining work: G2, G3, G4, G5 sessions and PR #112 upkeep.
Follow `docs_recovery/NEXT_WINDOW_PLAN.md`. The 2026-12-14 → 2026-12-17 sprint is
closed and its plan (`docs_recovery/GATE_SPRINT_PLAN.md`) is historical.

- You may run a gate sheet only if you did not author the code under test. The
owner's AI-assisted commits count as the owner's, so the owner cannot run a gate.
- If you author a fix for a failed gate, the other collaborator (or another
non-author) re-runs that gate. You cannot run or review your own fix.
- Paste `git log -1 --oneline` into the record before the first action, and do
not push the tested branch while a run is in flight.
- Read the active run sheet and task brief from the docs head on
`origin/pilot/integration`, not from the checked-out `e3e6c70` tree; the freeze applies to
code and tests (`docs_recovery/GATE_FREEZE.md`).
- Paste the sheet's record template verbatim with real values on PR #112. `--fake`
output is never evidence.
- Only the owner moves a gate row and edits `docs/STATE.md`,
`docs_recovery/EVIDENCE.md`, `HANDOFF.md`, `RESUME.md` and the engineering log.
- Post one line per day D1–D5 (done / next / blocker) on PR #112 by 18:00.
- Work from the pinned head `e3e6c70` (`git fetch origin && git switch --detach
e3e6c70`), not from `main`. One fix round per gate, on the next day.
- Hard stop: 18:00 on Tue 2026-12-22. No gate is skipped to hit the date.

## How your work reaches main

1. Cut a branch named `feat/<lane>-<task>` from up-to-date `main`.
2. Open a pull request that starts with `Task: tasks/TASK-0NN.md`.
3. Wait for the required `CI` check to pass.
4. The owner reviews, approves and merges with a merge commit.
5. GitHub deletes the merged branch automatically.

## Hard rules

1. **Session rule:** re-read repo state before acting — check `git.exe branch
   --show-current`, `git.exe status --short`, fetch and `gh.exe` state. Your
   branch is `feat/<lane>-<task>`, created from up-to-date `main`. Never commit
   or merge into `main` yourself; the owner merges.
2. Never force-push, never rewrite published history, never delete a branch.
3. Change only the files your task brief lists under "Files allowed".
4. These paths are owner-only, whatever the brief says: `engine/`, `storage/`,
   `recorder/`, `controller/`, `integrations/`, anything about approvals or
   safety, the step schema and migrations, `docs/ai_engineering_log.md`,
   `docs/STATE.md`, `scripts/verify.ps1`, `scripts/check_log_append_only.py`,
   `.github/`. `ui/styles/__init__.py` is allowed only for lane B when the brief
   names it. From 2026-12-29 (TASK-045) routine work — task briefs, `qa/`, `tests/`,
   routine docs and an append to the log — needs no owner step: close it on a cross-review
   verdict and green CI; see the major vs routine rule in
   `docs_recovery/REVIEW_QUEUE_2026-12-26.md`.
5. Never delete, skip or weaken a test. If a test must skip, add a comment on
   the same line: `# allowed-skip: <reason>`.
6. No bare `except:`, no `except Exception: pass`.
7. No new dependencies without a reason in the PR and the
   `dependency-approved` label from the owner.
8. Never touch the real data folder (`%LOCALAPPDATA%/Once`) from a test or a
   script; use pytest `tmp_path` or `scripts/build_ui_fixtures.py`.
9. UI pull requests carry app-window screenshots and compare them with
   `docs/UI_SPEC.md`, one sentence per image.
10. Never claim something is done without pasted `pytest` and `ruff` output.
11. **Docs-versus-code rule:** if `docs/STATE.md`, a brief or an old doc
    disagrees with code and pasted test output, the repo state wins. Report the
    mismatch to the owner; do not edit `docs/STATE.md` or upgrade an evidence
    level.
12. Ask the owner when unsure. A question costs minutes; a bad merge costs days.

## What "done" looks like in a PR

- `git diff --stat` pasted.
- `pytest` summary line pasted, and `ruff check .` / `ruff format --check .`.
- Screenshots for UI work, each described in one sentence.
- A line saying what was **not** verified and which evidence level from
  `docs/PLAN.md` the claim uses.
- `Task: tasks/TASK-0NN.md` in the body, so `pr-guards` can check the scope.
- The reviewer uses `docs/REVIEW_PROMPT.md` and answers APPROVE, REQUEST
  CHANGES or ESCALATE.

## Paste this at the start of every AI session

```text
Repository: once. You are one of three contributors.
Rules: docs/COLLABORATOR.md and AGENTS.md govern this session.
- Re-read repo state before acting (git.exe status --short, branch, gh.exe state).
- Work only on branch feat/<lane>-<task> from up-to-date main.
- Run gates from the frozen head in docs_recovery/GATE_FREEZE.md; read the active
  run sheet and task brief from origin/pilot/integration and do not push the tested branch.
- Touch only files under "Files allowed" in the task brief I name.
- Never edit engine/, storage/, recorder/, controller/, integrations/, .github/,
  ui/styles/__init__.py, docs/ai_engineering_log.md, scripts/verify.ps1.
- Never delete, skip or weaken tests; never add a bare except.
- Never touch the real %LOCALAPPDATA%/Once data folder.
- Run pytest and ruff yourself; paste the real output, never estimate.
- If a change seems to need anything outside the brief, stop and ask me.
Task brief: tasks/TASK-0NN.md
```
