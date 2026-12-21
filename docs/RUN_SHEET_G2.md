# G2 run sheet — external application, real desktop

> **Read this sheet and `tasks/TASK-025.md` from the docs head on `origin/pilot/integration`.**
> The frozen code commit `6585635` predates this docs refresh, so the copies of this
> sheet and `tasks/TASK-025.md` inside that commit still name the earlier `e3e6c70`.
> Those copies are historical: do not follow them. Check out the code at `6585635`
> detached, and read this sheet and its brief from `origin/pilot/integration`:
>
> ```bash
> git fetch origin
> git show origin/pilot/integration:docs/RUN_SHEET_G2.md
> git show origin/pilot/integration:tasks/TASK-025.md
> ```
>
> `6585635` is the authoritative G2/G3/G4 head. The freeze applies to code and tests;
> docs corrections live on `pilot/integration`. See `docs_recovery/GATE_FREEZE.md`.

Status: prepared, not run; assigned to User 2 as `tasks/TASK-025.md` (owner may reassign)
Last verified: 2026-12-21 · **frozen code hash `6585635`** (`pilot/integration`; PR #134 code
commit, merged as `414415c`; it superseded `e3e6c70`, `fed15d9`, which superseded `1ef35e1`,
before any gate run. Every commit after `6585635` is docs/dev-probe only — `git diff --name-only
6585635..HEAD` shows nothing under `engine/`, `controller/`, `ui/`, `storage/`, `integrations/`,
`recorder/` or `tests/`). On `6585635` the four `accept_*.py --fake` harnesses report `PASS`
with `acceptance_claim: false`, the full suite is `1436 passed, 6 skipped`, the policy-bypass
and consent probes refuse/allow as designed, and the labels in this sheet were checked against
`ui/strings.py`. PR #134 fixed G3 runtime blockers (editor kind selector, allowed-folder
forwarding/persistence, repair retry with smart replay off, process clue, unnamed password
fields, failed-retry label); the Notepad `Edit` path is unchanged. PR #134 is owner-authored
and is not gate evidence
Owner: the independent reviewer who runs it

**Frozen head:** check out `6585635` detached before the first action —
`git fetch origin && git switch --detach 6585635` — and paste `git log -1 --oneline` into the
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

A person who is not the author of PR #102/#103/#104/#106 or the owner-side PR #134. The
author of a fix cannot be its independent reviewer. The run happens on that person's own
machine, signed in as themselves, on English Windows 10/11 x64 with a normal desktop.
The owner cannot run G2 as evidence.

## Preconditions

- Clean checkout at the head under test; record `git log -1 --oneline`.
- `python -m venv .venv` then `.venv\Scripts\pip install -r requirements.txt`
  and `-r requirements-dev.txt`.
- Close every Notepad window and every File Explorer window you are not using.
- Display scaling 100% for the first pass, 150% for the second.
- Leave the pointer alone while a run is live. If it goes wrong, press
  `Ctrl+Alt+Q` (kill switch) and write down exactly what you saw; that is a
  result, not a failure.
- Do not kill another person's open application to make a title match.

## Mechanical pre-check (optional, before the manual run)

On the frozen head `6585635` the baseline is:

```bash
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_notepad.py --fake
.venv\Scripts\python.exe scripts\accept_second_app.py --fake
.venv\Scripts\python.exe scripts\accept_f1.py --fake
```

Expected: full suite `1436 passed, 6 skipped` (exit 0), and each fake report must
say `"status": "PASS"` and `"acceptance_claim": false`. (`accept_repair.py --fake`
also passes on `6585635`; it belongs to the G3 baseline.) Fake output is wiring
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
