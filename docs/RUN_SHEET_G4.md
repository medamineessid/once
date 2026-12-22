# G4 run sheet — a second UIA application, no app-specific code

> **Read this sheet from the docs head on `origin/pilot/integration`.** The frozen
> code commit `421070b` predates this docs refresh, so its copy of this sheet still
> names the earlier `6585635`. That copy is historical; do not follow it. Check
> out `421070b` detached for the run and read the current sheet from
> `origin/pilot/integration`: `git show origin/pilot/integration:docs/RUN_SHEET_G4.md`.
> See `docs_recovery/GATE_FREEZE.md`.

Status: withdrawn 2026-12-21 (no eligible independent runner); not run; G4 stays not called

> **Owner decision 2026-12-21 (recorded in docs 2026-12-22): G4 is withdrawn for this window.**
> No eligible independent runner exists: all three team members authored files on the tested
> launch/click/inspect/close path, and the owner cannot self-clear. The Calculator harness also
> has a Windows 10 `CalculatorResults` mismatch recorded as a harness defect. Do not run this
> sheet; G4 stays **not called**.
Last verified: 2026-12-22 · **frozen code hash `421070b`** (`pilot/integration`; PR #140 head,
code commit `e6879b3`, merged as `1cce42f`; it superseded `6585635`, `e3e6c70`, `fed15d9`,
`1ef35e1`, before any gate run. Every commit after `421070b` is docs-only — `git diff
--name-only 421070b..HEAD` shows nothing under `engine/`, `controller/`, `ui/`, `storage/`,
`integrations/`, `recorder/` or `tests/`). On `421070b` `accept_second_app.py --fake` reports
`PASS` with `acceptance_claim: false`, the full suite is `1655 passed, 6 skipped`, and the
`Calculator` grep below returns no product-code hits. PR #139 integrated the QA Framework test
tooling (no app behaviour change); PR #140 fixed the G3 editor safety blocker

**Frozen head:** check out `421070b` detached before the first action —
`git fetch origin && git switch --detach 421070b` — and paste `git log -1 --oneline` into the
record. A run on any other head is void.

This is a run sheet, not a result. **No gate is called by this file.** G4 is
called only after a person who did not author the replay code runs this on a
real Windows desktop and the owner reads the record.

## What G4 has to answer

1. Does Once drive a second, different UIA-capable application with **no
   app-specific code** in the product — only declarative steps and targets?
2. Does it report exactly what happened, and does closing the application
   leave nothing behind?

The application is **Calculator** (`C:\Windows\System32\calc.exe`), the same one
the P0-05 test proved UIA-capable on Windows 11. The harness
(`scripts/accept_second_app.py`, real mode) launches it, presses `7`, `+`, `8`,
`=`, reads the result and closes it. Notepad was app 1 (G2); this is app 2.

## Who may run it

Anyone who did not author the click/inspect/launch/close replay path exercised here (the code
in `integrations/windows_desktop.py`, `integrations/uia_adapter.py` and the resolver that runs
these four kinds). The owner cannot: the owner's AI-assisted commits count as the owner's
authorship, and PR #134 touched `windows_desktop.py`. Default runners User 2 or User 3: their
commits in those files cover other paths (User 2: smart-replay window target matching in
`uia_adapter.py`; User 3: the other F1 kinds in `windows_desktop.py`), not the deterministic
launch/click/inspect/close path this harness runs. State that basis in the record; if you or
the owner judge that your commits touch the tested path, hand the sheet to another independent
person. The owner confirms the independence basis before moving G4.

## Preconditions

- Clean checkout at the head under test; record `git log -1 --oneline`.
- Windows 10/11 x64, **English UI** (the targets use element names `Seven`,
  `Plus`, `Eight`, `Equals`). On another display language, stop and record the
  failure; do not edit the harness to make it pass. The owner PC is French
  (`fr-FR`): running there stops at `seven` because the title is `Calculatrice`;
  use an English Windows PC.
- No Calculator window open before the run.
- Display scaling 100% for the first pass, 150% for the second.

## Mechanical pre-check (required, then discard)

```bash
.venv\Scripts\python.exe scripts\accept_second_app.py --fake --scratch-root tmp\acc_g4
```

Expected: `"status": "PASS"`, `"acceptance_claim": false`. This proves wiring
only and is **never** G4 evidence.

## Method

Two routes are allowed; state which one you used in the record.

- **Harness (default).** `scripts/accept_second_app.py` in real mode builds the declarative
  workflow, calls the same `approve_desktop_workflow` gate the app calls, and runs it through
  `WorkflowService.run_desktop_approved` — the one execution path. The approval object is
  created in-process by the person who typed the command; the app never approves anything on
  its own, and no product path is bypassed. This is the reviewed gate instrument for G4.
- **App GUI.** Record Calculator's keys in the app, add the launch/close steps in the editor,
  approve the draft and the desktop gate, and run. Slower, but the whole path is manual.

Either way, step 2 below checks that the run is in the app's history for the same data
folder, which is what the product persisted.

## Steps

### 1. The real run (100%)

Use a fresh data folder so the run is isolated:

```bash
.venv\Scripts\python.exe scripts\accept_second_app.py --data-dir tmp\g4-data
```

- **Expected:** `"status": "PASS"`, `"mode": "real"`, `"gate": "G4"`, and a
  `run` block whose `status` is `SUCCEEDED`.
- **Expected:** each step reports what it did, in order: Calculator opened,
  `7` entered, `+` entered, `8` entered, `=` pressed, the result read, and
  Calculator closed.
- **Expected:** Calculator is gone afterwards and no other window was touched.
- Record the whole JSON block verbatim (it is short).

### 2. The same run in the app

```bash
.venv\Scripts\python.exe app.py --data-dir tmp\g4-data
```

- **Expected:** **Activity** lists the run; opening it shows the seven steps with
  the same messages.
- **Expected:** the app names no Calculator-specific behaviour; it is an ordinary
  workflow with ordinary steps.
- Capture the Activity window (app window only, under 300 KB).

### 3. No app-specific code

```bash
grep -rn "Calculator" --include=*.py engine\ integrations\ controller\ storage\ recorder\
```

- **Expected:** no matches. Hits are allowed only in `scripts/`, `tests/` and
  `docs/`.
- Paste the command and its (empty) output.

### 4. 150% display scaling

Set **Settings → System → Display → Scale = 150%**, sign out and back in, and
repeat steps 1–2 in a **new** data folder.

- **Expected:** the same `PASS` / `SUCCEEDED` result; the clicks still land on
  the intended keys, not on scaled-away points; no clipped label in Activity.

### 5. Nothing left behind

- No Calculator window the run opened is still open.
- `tmp\g4-data\logs\once.log` contains no traceback (or, if you used the default
  folder, `%LOCALAPPDATA%\Once\logs\once.log`).
- No file was written outside the data folder and `tmp\`.

## Record this (copy into a comment on PR #112)

Post the completed block verbatim as a comment on PR #112 and tag `@medamineessid`.

```
Reviewer:
Date:
Machine / Windows build:
Display scaling:
Head under test (git log -1 --oneline):
Run route (harness / app GUI):
accept_second_app.py --fake result:
Real run JSON (100%):
Real run JSON (150%):
Activity run status and step messages (100%, verbatim):
Grep for "Calculator" outside scripts/tests/docs:
Calculator closed afterwards (yes/no):
Log traceback (yes/no):
Capture path:
What I could not check:
```

## How this becomes G4

The owner reads the completed record, checks and records that the runner is not the
author of the replay code under test, and only then moves G4 in
`docs_recovery/HANDOFF.md`. The reviewer does not edit the gate table.

## What this does not prove

- Not G2 (the external-application tour and the `Edit` click) or G3 (the repair
  loop).
- Not G5 (the go/no-go decision with real users).
- Not that every UIA application works: one more app without app-specific code
  is the claim, nothing wider.
