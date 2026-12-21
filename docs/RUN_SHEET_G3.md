# G3 run sheet — repair a failed step on a real desktop

> **Read this sheet from the docs head on `origin/pilot/integration`.** The frozen
> code commit `e3e6c70` predates the docs refresh, so its copy of this sheet and
> `tasks/TASK-026.md` still name the superseded `fed15d9`. Those copies are
> historical; do not follow them. Check out `e3e6c70` detached for the run and read
> the current sheet and brief from `origin/pilot/integration`:
> `git show origin/pilot/integration:docs/RUN_SHEET_G3.md` and
> `:tasks/TASK-026.md`. See `docs_recovery/GATE_FREEZE.md`.

Status: prepared, not run; assigned to User 3 as `tasks/TASK-026.md` (owner may reassign)
Last verified: 2026-12-17 · **frozen code hash `e3e6c70`** (`pilot/integration`; it superseded
`fed15d9`, which superseded `1ef35e1`, before any gate run. Every commit after `e3e6c70` is
docs/dev-probe only — `git diff --name-only e3e6c70..HEAD` shows nothing under `engine/`,
`controller/`, `ui/`, `storage/`, `integrations/`, `recorder/` or `tests/`). On `e3e6c70`
`accept_repair.py --fake` reports `PASS` with `acceptance_claim: false`, the full suite is
`1412 passed, 6 skipped`, the real-Windows UI audit is `total: 0`, and every panel label in this
sheet was checked against `ui/strings.py`
Owner: the independent reviewer who runs it

**Frozen head:** check out `e3e6c70` detached before the first action —
`git fetch origin && git switch --detach e3e6c70` — and paste `git log -1 --oneline` into the
record. A run on any other head is void.

This is a run sheet, not a result. **No gate is called by this file.** The
repair panel exists now (`ui/pages/repair.py`), so the G3 loop can be driven by
a person; nothing in this file has been run on a real desktop yet.

## What G3 has to answer

1. When a saved automation fails at one step because its control changed, can
   the person point at the new control, save it for that step only, approve the
   updated target, and retry from that step?
2. Does the retry report the earlier steps as **not repeated** instead of
   claiming they ran?
3. Is every repair linked in history, and is a stale target refused after the
   workflow changes?

## The pieces this exercises (all real, none simulated)

| Piece | Home |
| --- | --- |
| Read-only pick mode, `Ctrl+Alt+P` | `integrations/pick_mode.py` |
| Panel-scoped pick service | `controller/pick.py` |
| Repair panel | `ui/pages/repair.py` |
| Saved target + fingerprint | `storage/overrides.py`, `engine/workflow.py` |
| Retry from the failed step, fresh approval | `controller/service.py` (`retry_from_step`) |
| Repair link in history | `storage/overrides.py` (`RepairStore`) |

## Mechanical pre-check

```bash
.venv\Scripts\python.exe scripts\accept_repair.py --fake
```

Expected: `status: PASS`, `acceptance_claim: false`, and a `run.repair` block
with `first_run_status: FAILED`, `prior_step_status: SKIPPED`,
`repairs_recorded: 1`, `real_pick: false`, `real_click: false`.

That proves the backend contract with inert adapters. It proves **nothing**
about a real pick, a real control, or a real click. It is not G3 evidence.

## Preconditions

- A clean checkout at the head under test; record `git log -1 --oneline`.
- An authorized folder chosen in **Settings → Choose folder** (the path check needs it).
- In that folder, a file named `once-g3-target.txt`.
- A saved automation with three steps, in this order:
  1. focus the File Explorer window,
  2. click `once-g3-target.txt` in that window,
  3. verify that the file exists.
- No other File Explorer window open. Do not touch the mouse or keyboard while
  a run is live; press `Ctrl+Alt+Q` to stop.

## Steps

### 1. Baseline

Run the saved automation. **Expected:** **Succeeded**, the click step opens the
file, and the verify step reports the file exists. Record the run id.

### 2. Break the target

In File Explorer, rename `once-g3-target.txt` to `once-g3-target-renamed.txt`.
Do not edit the saved automation.

Run it again. **Expected:** the click step **fails** with a plain "control not
found" style message; the verify step is skipped; Activity shows the run as
failed. Record the run id and the exact failure message.

### 3. Open the repair panel

**Activity → Repair** on that failed run.

- **Expected:** the panel names the automation, the failed step (the click step
  you saved — in this setup, the step that clicks `once-g3-target.txt`), the
  failure reason, and the old target if one was saved.
- **Expected:** the button reads `Point at the control (Ctrl+Alt+P)`, and
  nothing is clicked or typed by opening the panel.
- Write down the heading text you actually see.

### 4. Point at the new control

Hover the pointer over `once-g3-target-renamed.txt` and press `Ctrl+Alt+P`.

- **Expected:** the panel shows a readable target line (`Name: …`, `Role: …`)
  and enables **Save this target for this step**.
- **Expected:** the file was **not** opened and nothing was clicked.
- Then point at Once's own window and press the combination again.
  **Expected:** a plain refusal, and no target is saved.
- Then point at a password field and press it. **Expected:** a plain refusal
  that the field is protected.

### 5. Save, approve, retry

1. Click **Save this target for this step**.
2. Click **Approve and retry this step**.
3. Watch the run. If it goes wrong, press the footer **Stop** or `Ctrl+Alt+Q` and
   record what you saw: a cancelled retry is reported **Cancelled**, nothing after
   the current step runs, and the repair is still linked in history.

- **Expected:** the click lands on the renamed file, then the verify step
  passes.
- **Expected:** the result list shows step 1 with the **Skipped** chip and the message
  **Not repeated: completed in an earlier run.** (`engine/workflow.py:244`) — it is
  never reported as succeeded.
- **Expected:** the banner reports the retry's real status, and the history
  line at the bottom names the step and the date.
- Record the retry run id from **Activity**.

### 6. History and persistence

- In **Activity**, the failed run and the retry run are both present.
- Restart Once, open the same failed run's repair panel. **Expected:** the
  panel says **Saved target restored**, shows the target line you picked, and
  keeps the earlier repair line (both live in SQLite).
- Edit the saved automation (rename any step), save it, then open the repair
  panel for the old failed run. **Expected:** the panel says **The saved target
  is out of date**, the retry stays disabled, and nothing runs.

### 7. Evidence of the override

Open the retry run's details in **Activity**.

- **Expected:** the repaired step carries `override_applied=<step id>` in its
  evidence.
- **Expected:** no earlier step claims to have run again.

## Record this (copy into a comment on PR #112)

Post the completed block verbatim as a comment on PR #112 and tag `@medamineessid`.

```
Reviewer:
Date:
Machine / Windows build:
Display scaling:
Head under test (git log -1 --oneline):
accept_repair.py --fake result:
Baseline run id / status:
Failed run id / exact failure message:
Old target shown (yes/no):
Picked target line shown (verbatim):
Own-window refusal (verbatim):
Password-field refusal (verbatim):
Retry run id / status:
Stopped a retry (yes/no, status):
Step 1 status and message in the retry:
override_applied present (yes/no):
History link visible (yes/no):
Survived restart (yes/no):
Stale target refused after the edit (yes/no, verbatim):
What I could not check:
```

App-window captures only, each under 300 KB. A capture with personal data stays
local and is described in words.

## How this becomes G3

The owner reads the completed record, confirms the reviewer is not the author
of the repair panel or the retry backend, and only then moves G3 in
`docs_recovery/HANDOFF.md`. The reviewer does not edit the gate table.

## What this does not prove

- It does not prove G2's external-application tour: step 1–2 use File Explorer,
  and the point of G3 is the repair loop, not the tour.
- It does not prove that every kind of control can be picked (only the one you
  pointed at).
- It does not prove replay of arbitrary input: pick mode reads, it never acts.
