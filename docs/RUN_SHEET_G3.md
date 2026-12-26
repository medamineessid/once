# G3 run sheet — repair a failed step on a real desktop

> **Read this sheet and `tasks/TASK-026.md` from the docs head on
> `origin/pilot/integration`.** The frozen code commit `ad54891` predates this docs
> refresh, so its copy of this sheet and `tasks/TASK-026.md` still name earlier heads.
> Those copies are historical; do not follow them. Check out `ad54891`
> detached for a re-run and read the current sheet and brief from the docs head:
> `git show origin/pilot/integration:docs/RUN_SHEET_G3.md` and
> `:tasks/TASK-026.md`. See `docs_recovery/GATE_FREEZE.md`.

Status: **G3 PASSED 2026-12-22** on `421070b` — record posted on PR #112 by User 3 on 2026-12-22 and read by the owner; assigned to User 3 as `tasks/TASK-026.md`. The freeze moved to `ad54891` on 2026-12-26; G3 has **no** real-desktop record on `ad54891`, and the repair panels changed after `421070b` (destructive-step checkbox, `ce86190`). **Decision 2026-12-26: a re-run on `ad54891` is required before a release from this head; it uses this sheet and belongs to User 3** (`tasks/TASK-041.md`, `docs_recovery/BALANCE_PLAN_2026-12-26.md`).
Last verified: 2026-12-26 · **frozen code hash `ad54891`** (`pilot/integration`;
`ad548918de213dd283a82813158cd58f937bcb20`; last code commit `c87bdf4`; it superseded
`421070b`, `6585635`, `e3e6c70`, `fed15d9` and `1ef35e1` before any gate run;
`docs_recovery/GATE_FREEZE.md`). No code commit follows the frozen head. On `ad54891`
`accept_repair.py --fake` reports `PASS` with `acceptance_claim: false`, the full suite is
`1686 passed, 6 skipped`, and the panel labels in this sheet were checked against `ui/strings.py` and
the owner's 100% app captures (owner checks only, not gate evidence; the last check was on
`421070b` on 2026-12-21)
Owner: the independent reviewer who runs it

**Frozen head:** check out `ad54891` detached before the first action —
`git fetch origin && git switch --detach ad54891` — and paste `git log -1 --oneline` into
the record. A run on any other head is void.

**Sheet correction 2026-12-22 (before the first run):** User 3's G3 attempt on `6585635`
(PR #112, 2026-12-21) found one remaining blocker: an editor-built `CLICK_UI_ELEMENT` step kept
the old kind's `READ_ONLY` safety class, so the runner refused the click before the provider
ran. PR #140 (`421070b`, code commit `e6879b3`, brief `tasks/TASK-030.md`) re-derives a step's
safety class when the editor changes its kind. User 3 did not author this fix and may rerun
this sheet. The frozen code head was re-cut to `421070b` and announced on PR #112 before any run.

**Sheet correction 2026-12-21 (before the first run):** User 3's 2026-12-20 dry-runs on
`e3e6c70` found runtime blockers. PR #134 (`6585635`) fixes them: the editor kind selector
now applies changes, offers `FOCUS_WINDOW`, and uses an absolute default path target; the
authorized folder is forwarded and persists across restart; the repair retry works with
smart replay at its default-off setting; the process clue uses the real image name
(`explorer.exe`); unnamed password fields are refused through the UIA password property;
and a failed retry is shown as Failed, not as repaired. This sheet now describes the real
editor path, the Explorer row-picking detail and how to read run ids and
`override_applied` evidence without changing the UI. The frozen code head was re-cut to
`6585635` and announced on PR #112 before any run.

**Earlier sheet correction 2026-12-20 (historical):** the verified file is a second,
untouched file (`once-g3-verify.txt`); Explorer's window title is the folder name and its
file-row UIA name may omit `.txt` when extensions are hidden. Those facts still apply.

This is a run sheet, not a result. **No gate is called by this file.** The repair panel
exists (`ui/pages/repair.py`). User 3 ran this sheet on 2026-12-22 on frozen `421070b` and
posted the record on PR #112 (12:45 UTC, corrected 13:31 UTC). The owner read the record and
called **G3 PASS on 2026-12-22**; result in `docs_recovery/EVIDENCE.md`.

## What G3 has to answer

1. When a saved automation fails at one step because its control changed, can the person
   point at the new control, save it for that step only, approve the updated target, and
   retry from that step?
2. Does the retry report the earlier steps as **not repeated** instead of claiming they
   ran?
3. Is every repair linked in history, and is a stale target refused after the workflow
   changes?

## The pieces this exercises (all real, none simulated)

| Piece | Home |
| --- | --- |
| Read-only pick mode, `Ctrl+Alt+P` | `integrations/pick_mode.py` |
| Panel-scoped pick service | `controller/pick.py` |
| Repair panel | `ui/pages/repair.py` |
| Saved target + fingerprint | `storage/overrides.py`, `engine/workflow.py` |
| Retry from the failed step, fresh approval | `controller/service.py` (`retry_from_step`) |
| Repair link in history | `storage/overrides.py` (`RepairStore`) |
| Read-only run ids/evidence | `scripts/show_run_evidence.py` |

## Mechanical pre-check

```bash
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe scripts\accept_repair.py --fake
```

Expected: full suite `1686 passed, 6 skipped` (exit 0); repair report
`status: PASS`, `acceptance_claim: false`, with `run.repair` block
`first_run_status: FAILED`, `prior_step_status: SKIPPED`,
`repairs_recorded: 1`, `real_pick: false`, `real_click: false`.

That proves the backend contract with inert adapters only. It proves **nothing**
about a real pick, a real control, or a real click. It is not G3 evidence.

## Preconditions

- A clean checkout at the head under test; record `git log -1 --oneline`.
- An authorized folder chosen in **Settings → Choose folder**. On `421070b` (where the G3
  record was made) the chosen
  folder is forwarded to runs and persists across a restart; confirm it is still shown
  after restart at step 6.
- In that folder, two files:
  - `once-g3-target.txt` — the file the click step opens; step 2 renames it; and
  - `once-g3-verify.txt` — an untouched file the verify step checks after the retry.
- A **new** saved automation (not one left from a dry-run) with three steps, in this order:
  1. focus the File Explorer window,
  2. click `once-g3-target.txt` in that window,
  3. verify that `once-g3-verify.txt` exists.
- One File Explorer window open on that folder; close other Explorer windows. Do not touch
  the mouse or keyboard while a run is live; press `Ctrl+Alt+Q` to stop.
- Close any sign-in/password window you opened only for the password-refusal check.

### How to create the three-step automation

The visual editor now offers `FOCUS_WINDOW` for a new step; no recording is needed.

1. In File Explorer, open the authorized folder and note the window title. In Explorer the
   title is the **folder name** (for `...\g3-run` it is `g3-run`, not `File Explorer`).
2. In Once, create a new automation (**Home → Build it yourself**, or **My automations →
   New automation**). Add steps with **Add step**; select a step on the canvas, edit the
   inspector on the right, and click **Apply changes** after each step. Scroll the
   inspector if needed to see the Kind, Target and other fields.
   - **Step 1 — `FOCUS_WINDOW`:** choose `FOCUS_WINDOW` as Kind. Set Target to:
     ```json
     {"title":"<Explorer window title>","process_name":"explorer.exe"}
     ```
     For example `{"title":"g3-run","process_name":"explorer.exe"}`. Apply changes.
   - **Step 2 — `CLICK_UI_ELEMENT`:** add a step, choose `CLICK_UI_ELEMENT`, and set Target
     to:
     ```json
     {"window":{"title":"<same Explorer window title>"},"element":{"name":"<actual UIA name>","control_type":"ListItem"},"interaction":"invoke"}
     ```
     For `once-g3-target.txt`, the actual UIA name is `once-g3-target` when Explorer hides
     known file extensions (Windows' default `HideFileExt=1`); it is
     `once-g3-target.txt` when extensions are shown. Window title and element name must
     both match exactly. Apply changes.
   - **Step 3 — `VERIFY_PATH_EXISTS`:** add a step, choose `VERIFY_PATH_EXISTS`, and set
     Target to the absolute path of `once-g3-verify.txt`, for example
     `C:\Users\<you>\Desktop\g3-run\once-g3-verify.txt`. Apply changes.
3. Save the automation. The three steps appear in order 1–3.

## Steps

### 1. Baseline

Run the saved automation. **Expected:** **Succeeded**, the click step opens the
target file, and the verify step reports that `once-g3-verify.txt` exists. Record the run id
(from **Activity** or the evidence helper in step 7).

### 2. Break the target

In File Explorer, rename `once-g3-target.txt` to `once-g3-target-renamed.txt`.
Leave `once-g3-verify.txt` untouched. Do not edit the saved automation.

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

Hover the pointer over the renamed file row and press `Ctrl+Alt+P`.

- **Explorer row detail:** point at the **left edge/icon area** of the
  `once-g3-target-renamed.txt` row so the panel shows the row as `ListItem`
  (`Name: once-g3-target-renamed`), not a child property cell such as
  `Edit "Name"` or `Date modified`. If the panel shows a property cell, move the
  pointer slightly left/onto the icon or blank part of the row and press again.
- **Expected:** the panel shows a readable target line (`Name: …`, `Role: …`)
  and enables **Save this target for this step**.
- **Expected:** the file was **not** opened and nothing was clicked.
- Then point at Once's own window and press the combination again.
  **Expected:** a plain refusal, and no target is saved.
- Then point at a password field (for example a local sign-in page you open only
  for this check) and press it. **Expected:** a plain refusal that the field is
  protected, and no target is saved. Close that window afterwards.

### 5. Save, approve, retry

1. Click **Save this target for this step**.
2. Click **Approve and retry this step**.
3. Watch the run. If it goes wrong, press the footer **Stop** or `Ctrl+Alt+Q` and
   record what you saw: a cancelled retry is reported **Cancelled**, nothing after
   the current step runs, and the repair is still linked in history.

Smart replay stays off by default for this run. The retry uses the saved target directly;
you do not need to enable smart replay.

- **Expected:** the click lands on the renamed file, then the verify step passes
  for the untouched `once-g3-verify.txt`.
- **Expected:** the result list shows step 1 with the **Skipped** chip and the message
  **Not repeated: completed in an earlier run.** — it is never reported as succeeded.
- **Expected:** the banner reports the retry's real status, and a failed retry reads
  `Step "<name>" retry today at HH:MM: Failed.` (or `Succeeded.` when it passed) in
  the history line at the bottom. A failed retry must never say the step was repaired.
- Record the retry run id using the evidence helper in step 7.

### 6. History and persistence

- In **Activity**, the failed run and the retry run are both present.
- Restart Once, confirm **Settings** still shows the authorized folder, open the same
  failed run's repair panel. **Expected:** the panel says **Saved target restored**, shows
  the target line you picked, and keeps the earlier repair line (both live in SQLite).
- Edit the saved automation (open it in the editor, select any step, change **Name**, click
  **Apply changes**, then **Save automation**), then open the repair panel for the old
  failed run. **Expected:** the panel says **The saved target is out of date**, the retry
  stays disabled, and nothing runs.

### 7. Evidence of the override

**Activity** shows step statuses and messages but not run ids or the internal
`override_applied` evidence. Use the read-only helper from the repository root on the
frozen head (no database writes):

```bash
.venv\Scripts\python.exe scripts\show_run_evidence.py --runs 10
```

If you ran Once with a custom data folder, add `--data-dir <folder>`. The helper reads
`%LOCALAPPDATA%\Once\once.db` by default and prints JSON.

- **Expected:** the retry run (the newest run after step 5) shows step 1 as `SKIPPED` with
  message `Not repeated: completed in an earlier run.`, the repaired click step as
  `SUCCEEDED`, and its `evidence` list contains `override_applied=<step id>` (the step id
  is shown in the inspector summary as `(<id>)`).
- **Expected:** from the output, record the baseline run id, failed run id and retry run
  id, and confirm no earlier step claims to have run again.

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
History link visible (yes/no, verbatim history line):
Survived restart (yes/no, authorized folder still shown yes/no):
Stale target refused after the edit (yes/no, verbatim):
Sheet correction made (what/why):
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
