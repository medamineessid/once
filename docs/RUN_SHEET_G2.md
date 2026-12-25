# G2 run sheet — external application, real desktop

> **Read this sheet and `tasks/TASK-025.md` from the docs head on `origin/pilot/integration`.**
> The frozen code commit `421070b` predates this docs refresh, so the copies of this
> sheet and `tasks/TASK-025.md` inside that commit still name the earlier `6585635`.
> Those copies are historical: do not follow them. Check out the code at `421070b`
> detached, and read this sheet and its brief from `origin/pilot/integration`:
>
> ```bash
> git fetch origin
> git show origin/pilot/integration:docs/RUN_SHEET_G2.md
> git show origin/pilot/integration:tasks/TASK-025.md
> ```
>
> `421070b` is the authoritative G2/G3/G4 head. The freeze applies to code and tests;
> docs corrections live on `pilot/integration`. See `docs_recovery/GATE_FREEZE.md`.
>
> **Head in one answer (2026-12-25).** Use `421070b`. The worktree User 2 prepared at
> `6585635` is superseded and must be discarded, even though `app.py`, `ui/shell.py` and
> `ui/main_window.py` are identical between the two. `6585635` predates PR #139 (QA tooling)
> and PR #140 (editor safety class), and a run there is void. If a sheet, plan or brief
> names another head, `GATE_FREEZE.md` wins and the other text is a bug: report it.

Status: prepared, not run; assigned to User 2 as `tasks/TASK-025.md` (owner may reassign)
Last verified: 2026-12-25 · **frozen code hash `421070b`** (`pilot/integration`; PR #140 head,
code commit `e6879b3`, merged as `1cce42f`; it superseded `6585635`, `e3e6c70`, `fed15d9`,
`1ef35e1` before any gate run). Code landed **after** the freeze on 2026-12-23 — `86c5399`
(launched-window wait, slow-typing merge), `ce86190` (destructive-step confirmation, replay
pacing, failed-step name) and `dc29469` (recording noise filter; `integrations/uia_targeting.py`)
— so this sheet is no longer docs-only against `pilot/integration`. G2 evidence covers
`421070b` only; the owner has not moved the freeze (`docs/STATE.md`: newer code needs a new
owner freeze). On `421070b` the four `accept_*.py --fake` harnesses report `PASS`
with `acceptance_claim: false`, the full suite is `1655 passed, 6 skipped`, the policy-bypass
and consent probes refuse/allow as designed, and the labels in this sheet were checked against
`ui/strings.py`. PR #139 integrated the QA Framework test tooling (no app behaviour change).
PR #140 fixed the G3 editor safety blocker (a kind change now re-derives the step safety
class); the Notepad `Edit` path is unchanged. PR #134/#140 are owner-authored and are not gate
evidence
Owner: the independent reviewer who runs it

**Frozen head:** check out `421070b` detached before the first action —
`git fetch origin && git switch --detach 421070b` — and paste `git log -1 --oneline` into the
record. A run on any other head is void.

This is a run sheet, not a result. **No gate is called by this file.** G2 stays
"Not called" until a person who did not author the click fix runs it on their
own Windows desktop and records what they saw.

## What G2 has to answer

1. Does a recorded automation drive a real external application end to end
   (focus, click, type, close) and report exactly what happened?
2. Does the `Edit`/`Document` text-surface click fallback (#96, merged as PR
   #102) land on the intended control on a real Notepad window, and still
   refuse a stale, ambiguous, or wrong-window target?

The Character Map F1 tour ran green (`status: PASS`, run `SUCCEEDED`) on
2026-12-08, but that is harness evidence and it did not call G2. #102 is
Codebuff-generated and owner-committed, so it still needs a run by someone
else.

## Who may run it

A person who is not the author of PR #102/#103/#104/#106 or the owner-side PR #134/#139/#140. The
author of a fix cannot be its independent reviewer. The run happens on that person's own
machine, signed in as themselves, on English Windows 10/11 x64 with a normal desktop.
The owner cannot run G2 as evidence.

## Preconditions

- Clean checkout at the head under test; record `git log -1 --oneline`.
- Create the virtual environment with `py -3.14 -m venv .venv` (or
  `py -3.12 -m venv .venv`) and install with
  `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`
  (`requirements-dev.txt` includes `-r requirements.txt`). Windows often does
  not put `python` on PATH: call `.venv\Scripts\python.exe` explicitly, never
  `python app.py`.
- **Start check, before step 1.** In a normal PowerShell window on the
  interactive desktop, from the repository root:

  ```powershell
  .\.venv\Scripts\python.exe app.py --smoke-test; echo "exit=$LASTEXITCODE"
  .\.venv\Scripts\python.exe app.py
  ```

  `--smoke-test` must exit 0 without leaving a window. `app.py` must open the
  Once window on Home and stay open until you close it. If `app.py` returns to
  the prompt with no window (issue #143):
  1. Paste the exit code and the last 10 lines of
     `%LOCALAPPDATA%\Once\logs\once.log`.
  2. Check `echo $env:QT_QPA_PLATFORM`; if it is set (tests use `offscreen`),
     clear it with `Remove-Item Env:QT_QPA_PLATFORM` and retry.
  3. Run it yourself in an interactive desktop session, not from a remote
     agent, SSH or service session.
  4. Try a fresh environment from `421070b`: `py -3.12 -m venv .venv-g2`,
     install `requirements-dev.txt` with `.venv-g2\Scripts\python.exe`, then
     repeat the two commands.
  5. If `app.py` exits with a crash code (for example `-1073741819`), record
     the code and your Windows build; do not edit product code to pass the
     gate.
- Close every Notepad window and every File Explorer window you are not using.
- Display scaling 100% for the first pass, 150% for the second.
- Leave the pointer alone while a run is live. If it goes wrong, press
  `Ctrl+Alt+Q` (kill switch) and write down exactly what you saw; that is a
  result, not a failure.
- Do not kill another person's open application to make a title match.

## Mechanical pre-check (optional, before the manual run)

On the frozen head `421070b` the baseline is:

```bash
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_notepad.py --fake
.venv\Scripts\python.exe scripts\accept_second_app.py --fake
.venv\Scripts\python.exe scripts\accept_f1.py --fake
```

Expected: full suite `1655 passed, 6 skipped` (exit 0), and each fake report must
say `"status": "PASS"` and `"acceptance_claim": false`. (`accept_repair.py --fake`
also passes on `421070b`; it belongs to the G3 baseline.) Fake output is wiring
only and is never recorded as G2 evidence.

## Steps

### 1. Record and approve a Notepad task

1. **Home → Start with a recording → Start recording.**
2. Open Notepad, type `Once G2`, wait two seconds, and close it **without
   saving**. Stop the recording.
3. Review the draft: note how many steps are replayable and how many are notes
   only.
4. Approve the application once, then **Approve draft and edit**, then **Run**
   and approve the desktop action gate.

Record: the run id from **Activity**, the status, and each step's message
verbatim.

### 2. The `Edit` click (#96)

Repeat with a recorded step that clicks Notepad's **Edit** menu (the text
surface, not an invokable control).

- **Expected:** the Edit menu opens on the intended Notepad window.
- **Expected on a broken target:** a plain refusal or failure; the click never
  lands on another window that happens to sit under the same point.
- If the menu does not open, write down the exact step message and the Notepad
  window title. Do not retry more than three times.

### 3. Wrong-window and stale-target checks

- Move the target control (resize the window, or open a second Notepad) and run
  again. **Expected:** the step re-resolves the element by its recorded
  identity, or fails closed with a plain reason. It must not click a coordinate
  that now belongs to another control.
- Close Notepad before the run. **Expected:** the step fails with a plain
  reason; nothing else is clicked.
- Put another window over the centre of the recorded `Edit` surface (a dialog or
  an Explorer window), then run. **Expected:** the step is refused with a plain
  "another window is in front at (x, y)" style message, and nothing is clicked.
  The centre-click fallback re-resolves the element, reads the window under the
  computed point, and only clicks when it is the same window; if that point
  cannot be read it refuses instead. This is new since the #102 merge, so
  confirm it on a real screen — and confirm the ordinary case in step 2 still
  clicks instead of being refused, since a false refusal would be a regression.
- Open a second Notepad with an identical title and run. **Expected:** the step
  refuses because the window is ambiguous; nothing is clicked.

### 4. 150% display scaling

Set **Settings → System → Display → Scale = 150%**, sign out and back in, and
repeat steps 1–2.

- **Expected:** no clipped labels, sharp icons, and the same click result. The
  click must still land on the intended control, not on a scaled-away point.

### 5. Kill switch

Start a run, then press `Ctrl+Alt+Q` without touching Once.

- **Expected:** the run stops as **Cancelled** in Activity, the footer **Stop**
  control disappears, and no step is left half-done without a message.

### 6. Nothing left behind

- No Notepad window opened by the run is still open.
- No file was written by a run that only typed.
- `%LOCALAPPDATA%\Once\logs\once.log` exists and contains no traceback.

## Record this (copy into a comment on PR #112)

Post the completed block verbatim as a comment on PR #112 and tag `@medamineessid`.

```
Reviewer:
Date:
Machine / Windows build:
Display scaling:
Head under test (git log -1 --oneline):
Docs head commit (sheet/brief read from):
Full suite result:
accept_*.py --fake results:
Run id (100%):
Run status (100%):
Step messages (100%, verbatim):
Edit-menu click result (100%):
Wrong-window / stale-target result:
Run id (150%) and result:
Kill switch result:
Log traceback (yes/no):
What I could not check:
```

App-window captures only (never a full-desktop screenshot). Keep each under
300 KB; a capture that shows personal data stays local and is described in
words.

## How this becomes G2

The owner reads the completed record, checks it was run by someone other than
the author of the fix or PR #134, and only then moves G2 in `docs_recovery/HANDOFF.md`.
The reviewer does not edit the gate table.

## What this does not prove

- It does not prove the repair loop (G3) or linked history.
- It does not prove a second application written without app-specific code
  (G4) or the go/no-go decision (G5).
- A green fake harness run proves wiring only.
