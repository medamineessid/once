# Recording walkthrough — click-only test on a real desktop

Status: current (owner practice, not gate evidence)
Last verified: 2026-12-23 · `pilot/integration` (recording-noise fix `dc29469`, merged as `538f211`; second-recording fix and launcher on branch `fix/recording-restart-launcher-2026-12-23`)
Owner: owner

This page is the click-only test of the real Once app: record a small Notepad
task, review it, approve it and run it. It also records what the owner saw on
2026-12-22/23 and the small problems we hit.

**This is not G2 evidence.** The owner cannot run G2, G2 stays **not called**,
and the gate-frozen code head is still `421070b`. The recording-noise fix is
tests only and has not been replayed on a real desktop yet.

## Before you start

- Start Once the easy way: double-click **`Once.cmd`** in the Once folder, or
  the **Once** shortcut on the Desktop (2026-12-23). The window opens on
  **Home**. The terminal form `.venv\Scripts\python.exe app.py` still works.
- Restart Once after pulling the fix so the new code is loaded.
- In **My automations**, delete any automation made before 2026-12-23. Old
  saved workflows are not rewritten and still contain the `SearchHost` noise
  step. Re-record after the restart.
- Close old Notepad windows or tabs if you want a blank page.

## The click path

1. On **Home**, click the lemon **Record** circle. The page title becomes
   **Record a task**.
2. Click **Start recording**. The button becomes disabled, a red
   **Stop recording** button appears next to it, and a banner says recording is
   active. This is how you know it started.
3. Open Notepad:
   - Press the **Windows key**, type `Notepad` (English Windows) or
     `Bloc-notes` (French Windows), then press **Enter** or click the result.
   - Windows 11 Notepad may restore the previous tab (for example
     `car stunt.txt`). This is Notepad session restore, not Once.
   - For a blank page, press **Ctrl+N** in Notepad for a new tab.
4. Type `hello`. Wait one or two seconds. The title gets a `*` marker, for
   example `*car does stunt.txt – Bloc-notes` (unsaved changes).
5. Close Notepad by clicking its **X**. If Notepad asks to save, click
   **Don't save**. On this PC Notepad closed without a save prompt; that is
   okay for this test because the close is still recorded.
6. Click **Stop recording** in Once.
7. If a cloud provider is configured, the dialog **Send this recording for
   analysis?** appears. It has two choices: **Keep it local** and **Send this
   recording for analysis.** It lists what is sent (the action list, including
   typed text, application paths, process names and window titles) and what is
   not sent (screenshots, clipboard contents and password fields). For this
   test choose **Keep it local**.
8. The **Review recorded draft** page opens. With the fix, the draft has three
   replayable steps: open Notepad, type `hello`, close Notepad. Read the steps
   and the counts.
9. Click **Approve to open it with Once (one-time)** (if asked for the
   application), then **Approve draft and edit**.
10. In the editor click **Run**, then **Approve** for the desktop action gate.
    Watch Notepad open, receive `hello` and close. On **Activity** the run
    should show **Succeeded**; open its details to read each step.

## The 13 checks and the owner's answers

| Check | What to check | Owner answer (2026-12-22/23) |
| --- | --- | --- |
| 1 | Once opens on Home; left rail, lemon **Record**, **Build** are visible; no text overlap | **PASS** — it opens, both buttons are visible, no text overlaps |
| 2 | The cloud consent dialog appears after Stop recording when a provider is configured, with both choices | **PASS** — dialog asks "Keep it local" or "Send this recording for analysis." |
| 3 | Record, open Notepad, type, close, stop, review, approve and run | **FAILED before the fix** — see below; **not re-run after the fix yet** |
| 4 | Review draft has launch, type and close steps only | Not answered yet; re-record after restart |
| 5 | The old automation is gone from My automations before the new run | Not answered yet |
| 6 | Run succeeds and Activity shows Succeeded | Not answered yet |
| 7 | Notepad opens, shows `hello`, then closes | Not answered yet |
| 8 | Activity row and details show the run id and step messages | Not answered yet |
| 9 | My automations has Run, Open and Delete | Not answered yet |
| 10 | After closing and reopening Once the automation is still listed | Not answered yet |
| 11 | Kill switch: start a run and press `Ctrl+Alt+Q`; Activity shows Cancelled | Not answered yet |
| 12 | `%LOCALAPPDATA%\Once\logs\once.log` has no traceback | Not answered yet |
| 13 | Desktop scaling 150%: no clipped labels and the run still succeeds | Not answered yet |

## What failed on 2026-12-22/23 and why

- The owner recorded on French Windows 11: Windows key, searched `blocnote`,
  opened Notepad, typed `hello`, closed Notepad.
- Both saved drafts (local and cloud choice) began with
  `FOCUS_WINDOW` **Focus Rechercher** for `SearchHost.exe`. The Windows key is
  never recorded or replayed (the log says "Windows key was pressed; Once does
  not record or replay it."), so replay cannot find that window.
- Both runs failed at step `observation-1` with:
  "The identified window was not found within 5 seconds, so focus was not
  changed." The remaining steps were skipped. Run ids:
  `892713e0-284e-4700-a548-5b2c1af2e4e6` (local) and
  `8881bc2c-ff6d-4ff9-9102-ca2d340622ac`.
- The cloud choice looked like it was ignored because the old code replaced a
  clean cloud draft with the local draft whenever the local draft had more
  non-REPORT steps. The fix removes that gate and filters the cloud prompt too.
- The recording also holds `WINDOW_CLOSE` followed by a click on **Fermer**
  (French Close). Clicks after a real close are now dropped.

## The little problems we hit

- **"Start recording only animates and nothing happens."** Seen once. The saved
  recording `recording-1797979992928957600` has only two `WindowsTerminal`
  title events and no key or mouse events, and the log has no Windows-key
  warning. We did not reproduce it and do not know the cause. After clicking
  **Start recording**, check for the red **Stop recording** button and the
  banner. If they do not appear, click **Back** and try again, or close Once
  and start it again.
- **"The second recording does nothing until I restart Once."** Found and
  fixed on 2026-12-23. `RecordingService.stop()` left its internal `_stopping`
  flag set after a successful stop, so the next `start()` was refused with
  `A recording is already active.` The flag is now cleared in `finally`. A
  regression test starts, stops, starts and stops again through the real
  service and shell button; the owner still needs to confirm it on the real
  desktop. After a recording, click **Home** then **Record** and **Start
  recording** again; the red **Stop recording** button must appear.
- **"Notepad opened but the text was not written."** Seen on 2026-12-23
  (runs `8b770aae-cd34-44f1-85bb-e2735fb0528d` and
  `35414570-6b62-4865-8d99-5c2d4037fc37`). The recording was analyzed with smart
  replay on (`smart-replay.json` had `enabled: true`). `Open Notepad` launched,
  then the first `Type in Éditeur de texte` failed with `could not be found in
  the current view`: the launch step returns at once and smart replay looked
  for the window before it appeared. Slow typing also split `hello im alive`
  into four type steps (`he`, `llo`, ` `, `im alive`) with changing titles, and
  each step replaced the field. Fixed on branch
  `fix/notepad-typing-2026-12-23` (after PR #148): smart replay
  steps wait up to 5 seconds for the target, and adjacent typing chunks become
  one step with the first window title and joined text. Old saved automations
  still contain the four split steps: delete `Recorded task draft` and record
  again. Tests only; the re-run on the real desktop is still pending.
- **"Notepad opened with text already in it."** Windows 11 Notepad restores
  the last session's tab. Press **Ctrl+N** for a new blank tab, or close the
  old tabs first.
- **"Notepad closed without asking to save."** On this PC the dirty
  `*car does stunt.txt – Bloc-notes` window closed without a prompt; the
  recording still captured the close. If a prompt does appear, Once answers
  **Don't save** because a type-only task must never write a file. To save on
  purpose, add a save step (Ctrl+S) before closing.
- **`Close Notepad` failed after the text appeared (2026-12-23, runs `ec5b328b`
  and `af8a2a2c`).** `CLOSE_APPLICATION` is `DESTRUCTIVE`; the engine refused it
  without a per-run confirmation. The editor, My automations and repair panels
  now show a checkbox naming the step, and Approve stays off until you tick it.
  The failure banner also names the failed step and plain reason. Evidence:
  tests only plus own screen captures; the real re-run is not verified yet.
  Existing workflows are not rewritten. To check it:
  1. Close the old Once process, then start Once again (`Once.cmd`, the Desktop
     shortcut, or `.venv\Scripts\python.exe app.py`) so the new code loads.
  2. Open the saved automation and press **Run**.
  3. Tick `I confirm: step "Close Notepad" may delete or change data.`
  4. Press **Approve and run**.
  Branch `fix/confirm-destructive-step-2026-12-23`, commit `ce86190`; merged to
  `pilot/integration` via PR #152 as `2978378` on 2026-12-24. Real desktop
  re-run remains not verified. Brief `tasks/TASK-035.md`.
- **"The run says Automation could not finish."** That is the editor banner
  for a failed run. On these two runs the cause was the recorded
  `Rechercher`/`SearchHost` first step. Delete the old test automations and
  re-record with the fixed code; the old files are not repaired.
- **"Both local and cloud choices failed."** Before the fix both drafts kept
  the same noise steps. The fix filters shell noise from both paths and keeps
  a clean cloud draft.
- **"The search window adds extra steps."** The Windows-key search UI
  (`SearchHost.exe`, `TextInputHost.exe`, `ShellExperienceHost.exe`), redundant
  focus on the launched app, shell title changes and clicks after close are
  dropped from the draft and the cloud prompt. Named shell control clicks that
  an older test depends on are kept.
- **French window titles.** `*car does stunt.txt – Bloc-notes` uses an en dash.
  Relaxed title matching now splits en dash, em dash and minus sign suffixes
  as well as the plain hyphen.

## Fallback: if the Once window never opens

These checks only diagnose a launch problem (issue #143). They are not G2
evidence.

1. In PowerShell, from the repo folder, run
   `.\.venv\Scripts\python.exe app.py --smoke-test; echo "exit=$LASTEXITCODE"`.
   Exit 0 means the app can start and exit without a window.
2. Run `.\.venv\Scripts\python.exe app.py` and note the exit code.
3. Read the last lines of `%LOCALAPPDATA%\Once\logs\once.log`. A launch line
   says `Once started (smoke_test=False, shell=False)`.

## Where the result goes

The owner's own practice results are not gate evidence. If an independent
runner later runs G2, they follow `docs/RUN_SHEET_G2.md` on a re-frozen head
and post the record template on PR #112. G2 stays **not called**; G3 stays
**Passed 2026-12-22**; G4 is withdrawn; G5 and release stay **DEFER**.
