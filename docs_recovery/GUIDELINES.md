# Working guidelines — Once pilot

Status: proposed, 2026-11-29. Applies to User 1 (`@medamineessid`), User 2 (`@AzerNaouai`), and
User 3 (`@Hedi-Choukeni`) for the two-week pilot. Mapping agreed 2026-11-30.
These rules exist because the repository already contains a gap between what the docs claim and
what the code proves. The pilot closes that gap by making evidence a deliverable.

## 1. The five rules

1. **Prove the smallest promise first.** One task, one machine, one person. Widen only after the
   gate passes.
2. **Safety before features.** The approval gate, the policy, and the consent gate are not
   negotiable. If they are red, feature work stops.
3. **Fail closed.** A missing target, an ambiguous match, an unknown action, or an unreadable
   control stops the run. It never guesses.
4. **Evidence or it did not happen.** A claim names the command, the result, the level, the date,
   and the commit.
5. **Cut scope, not the promise.** If time runs out, remove an app or a P1 feature. Never remove a
   safety test or an approval step.

## 2. The task brief

Every task starts as a short brief. If it cannot be written in this shape, it is not ready.

```markdown
# TASK-XXX — <one line>

Lane: engine | recorder | ui | docs | test
Owner: U1 | U2 | U3
Depends on: TASK-YYY or none
Estimate: 0.5 | 1 day

## Goal
One or two sentences. What a person can do after this that they could not do before.

## Files allowed
- path/to/file.py
- tests/test_file.py

## Files forbidden
- everything else

## Acceptance
- [ ] named test or script passes
- [ ] refusal/failure path tested
- [ ] evidence pasted in the PR

## Out of scope
What this task deliberately does not do.
```

A task that touches more than five production files is probably two tasks.

## 3. Tests first, or tests with the code

- Write the failing test before the implementation, or in the same commit. A PR with no test for a
  new behaviour is not reviewable.
- Every new action kind needs at least:
  - a success test;
  - a refusal test (unknown target, unsupported key, ambiguous window);
  - a policy test (the kind is allowed only through the approved path);
  - a plain-language message test (no enum names or stack traces).
- Every bug fix needs a test that fails on the old code and passes on the new code.
- Do not weaken, delete, or skip a failing test to get green. If a test is wrong, explain why in the
  PR and fix the test in a separate, clearly described commit.
- Use `tmp_path` for every file. Never touch the real home, Desktop, Documents, or Downloads.
- Use fakes for the OS, the clock, the keyboard, and the network. A test that needs a real desktop
  is marked `windows_only` and is reported as skipped elsewhere.

## 4. Commands

Use the project virtual environment. On this machine the Windows interpreter is:

```text
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe -m ruff check .
./.venv/Scripts/python.exe -m ruff format .
```

The full suite baseline is:

```text
1012 passed, 4 skipped in 192.73s
```

The four skips are two real-desktop tests and two symlink tests. They are skipped on this machine,
not passed. Say so when you report the suite.

Coverage, when asked:

```text
./.venv/Scripts/python.exe -m pytest --cov=engine --cov=storage --cov=controller --cov-report=term-missing
```

Report the real number. Never estimate it.

Real-desktop proofs:

```text
./.venv/Scripts/python.exe scripts/prove_notepad_flow.py
./.venv/Scripts/python.exe scripts/prove_core_flow.py
```

Screenshots:

```text
./.venv/Scripts/python.exe app.py --screenshot shots/<topic>/<page>.png --page <name>
QT_SCALE_FACTOR=1.5 ./.venv/Scripts/python.exe app.py --screenshot shots/<topic>/<page>-150.png --page <name>
./.venv/Scripts/python.exe app.py --diagnose
```

Build:

```text
./.venv/Scripts/pyinstaller.exe once.spec --noconfirm
dist/Once/Once.exe --smoke-test --data-dir <temp>
```

## 5. Evidence levels

Every claim states its level:

| Level | What it means | What it does not prove |
| --- | --- | --- |
| **L0** | Unit test with fakes | Real desktop, real app, real timing |
| **L1** | Integration with real files or processes | Real UI interaction |
| **L2** | Real desktop, scripted | A person can use it through the GUI |
| **L3** | Real desktop, GUI-driven by a person | Another machine, another Windows build |
| **L4** | Human checklist, signed and dated | Automation; it is a human judgement |

Rules:

- "Inspected" is not "verified." Say which one you did.
- "The test passed" means you ran it in this session and pasted the summary line.
- "It should work" is not evidence. Write `NOT VERIFIED` and say how a human can check.
- A screenshot proves rendering, not behaviour. A script exit 0 proves the script, not the GUI.
- A fake surface proves the adapter logic, not the desktop. Say so.

## 6. Real-desktop safety rules

1. Use a scratch folder under `tmp/` or `%TEMP%`. Never use a real document, photo, or work file.
2. Record only the apps you launched for the test. Close only windows your run launched.
3. Do not use `Alt+F4`, `Alt+Tab`, or `Ctrl+Alt+Delete` in a test. The pilot excludes them.
4. Keep `Ctrl+Alt+Q` ready. If a run goes wrong, press it, then close the scratch app manually.
5. A right-click test opens a context menu and presses Escape. It does not choose a menu item that
   deletes or moves anything.
6. A double-click test opens a scratch folder or selects a word. It does not open a real file.
7. A rename test uses a scratch file, not a real one. The file is created by the test.
8. If a test leaves a process behind, close it, note it in the daily log, and fix the cleanup before
   the next run.
9. Never run a destructive step (delete, overwrite, discard) in an acceptance test. The pilot's
   safety class stops it; do not "just try it."

## 7. Screenshot rules

- Capture only the app window with `window.grab`, never the full desktop. A full-desktop screenshot
  can contain personal data and must not be committed.
- Check every affected page at 100% and `QT_SCALE_FACTOR=1.5`.
- Look at the image with an image viewer. If you cannot view it, say so explicitly; do not write
  "looks good."
- Check: clipped text, overlapping text, wrong font family (`QFontInfo`), blurry icons, contrast
  below 4.5:1, misalignment, large empty gaps, wrong sidebar highlight, leaked internal IDs or enum
  names, mixed languages, horizontal scrollbars at 960 px and 1600 px.
- Commit only checked app-window captures under 300 KB each. Keep the rest in `shots/tmp/`, which is
  ignored.
- In the PR, list the pages captured, whether they were viewed, what was seen, and what could not be
  checked.

## 8. Commit and pull-request rules

### Commits

- Conventional Commits: `feat(engine): ...`, `fix(recorder): ...`, `test: ...`, `docs: ...`.
- One logical change per commit. A commit that adds an action kind and a UI page is two commits.
- The message says what changed and why, not "update files."
- Never commit `.venv`, `__pycache__`, `*.db`, build output, `dist/`, `build/`, `shots/tmp/`, or any
  real user data.
- Never commit a secret, a key, a token, or a real email address.

### Pull requests

Use this template:

```markdown
## What
One paragraph.

## Why
The task ID and the user-visible behaviour.

## Evidence
- Command:
- Result:
- Level: L0 / L1 / L2 / L3
- Artifact: path or screenshot

## Risk
What can break, and how to roll back.

## Not verified
What you did not run, and how a human can check it.
```

A PR with a red suite is not reviewable. A PR that changes the interface contract without updating
`PILOT_PLAN.md` §5 is not reviewable.

## 9. Documentation rules

- `docs_recovery/` is the pilot's working set. Tracked `docs/` is updated only by User 1, and only
  with evidence.
- The daily log is append-only: `docs_recovery/DAILY_LOG.md`.
- A decision is dated and has four fields: question, choice, reason, owner. Put it in
  `docs_recovery/DECISIONS_PILOT.md`.
- A claim in a doc names its proof level. "Works" alone is not allowed.
- When a document becomes false, fix it or mark it historical. Do not leave two contradictory
  claims.
- The AI engineering log entry format from `AGENTS.md` still applies to tracked code changes.

## 10. Interface change rules

The contract in `PILOT_PLAN.md` §5 is frozen at G0.

To change it:

1. Write the proposed change in the daily log with the reason.
2. Get both owners (U2 for engine, U3 for recorder/UI) to agree.
3. Update §5 in the same PR as the first code change.
4. Add or update the acceptance test.
5. Tell User 1 so the acceptance script and docs stay correct.

A silent shape change is the most expensive bug in a three-person project. Do not make one.

## 11. Honesty rules

- Never claim a test passed, a build worked, or a metric improved unless you ran it in this session.
- Paste the exact command and the relevant output lines.
- "Inspected" is not "verified."
- Never fabricate a metric, a benchmark, a version number, a citation, or a user quote.
- If you could not check something, write `NOT VERIFIED` and say how the human can verify.
- Do not tick the Definition of Done yourself. List the evidence and let the owner tick it.
- A skipped test is not a passed test. Report the count and the reason.

## 12. Security and privacy rules

- Credentials live in Windows Credential Manager. Environment variables are a development fallback
  only. Never write a key to a config file, a log, a workflow, or the repository.
- Never log file contents, keystrokes, clipboard contents, or screenshots.
- Password fields are skipped by the recorder and refused by the picker. There is no override.
- Clipboard content is not stored. `Ctrl+C`/`Ctrl+V` replay the shortcut and use the live clipboard.
- No `Win` key combinations. No arbitrary shell. No AI-generated executable code.
- No network call without explicit, per-use consent. The local provider is the default.
- Evidence bundles contain bounded tails and redacted data. They never contain raw process output or
  secrets.

## 13. Review checklist

Before approving a PR, the reviewer asks:

- [ ] Does the change fail closed on a missing, ambiguous, or unsupported target?
- [ ] Is there a test for the refusal path, not only the happy path?
- [ ] Does the UI text say what happened and what to do, with no internal IDs or enum names?
- [ ] Does the change touch a policy, approval, or consent path? If so, is there a probe?
- [ ] Does the change add an action kind? Are all six pieces present (event, step, policy, executor,
      safety class, review sentence)?
- [ ] Does the change alter the interface contract? Is §5 updated?
- [ ] Does the change write to user files? Only `engine/executor.py` and `engine/recovery.py` may.
- [ ] Is the evidence at the claimed level, and was it run in this session?
- [ ] Are screenshots viewed, under 300 KB, and app-window only?
- [ ] Is the suite green, including the new tests?

## 14. Daily rhythm and escalation

### Rhythm

- 09:00 stand-up: yesterday, today, blocker. Fifteen minutes, no status essays.
- 17:00 owner review: run the acceptance, look at the evidence, merge or reject.
- 17:30 daily log: what was verified, what was not, what is next.

### Escalate immediately when

- A safety invariant is at risk.
- The interface contract must change.
- A real-desktop test could touch a real document.
- A test is flaky and the cause is unknown.
- The task is more than half a day behind and the cut list does not cover it.
- You are about to write code that is not in your task list.

Ask the owner for a scope decision, not for permission to skip a safety step.

## 15. Definition of done for a task

A task is done when:

- [ ] The behaviour works in the smallest real scenario.
- [ ] The success and refusal tests pass.
- [ ] `ruff check` and `ruff format --check` pass.
- [ ] The full suite is green.
- [ ] The evidence is in the PR at the stated level.
- [ ] The docs or the daily log are updated.
- [ ] A second person reviewed it.
- [ ] Nothing outside the task's file list changed.

A task is not done because the code compiles, the demo looks fine, or the author is tired.
