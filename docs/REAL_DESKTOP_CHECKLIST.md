# Real desktop checklist — a person runs this, never the AI

Status: current
Last verified: 2026-12-15 · `6f71c22` (`pilot/integration`) — still never run; this is the checklist, not a result
Owner: lane C (proof and delivery)

Nothing on this page has a `real desktop` evidence level until a person has run
it and written the result down. An AI agent may prepare this file and read the
code behind each step; it may not tick a box.

## Before you start

- Use your own Windows 11 PC, signed in as yourself, with a normal desktop.
- Build the app from an up-to-date `main`: `python app.py` in the project venv.
- Close every Notepad window, and leave no other app in front of Once.
- **Do not touch the mouse or keyboard while a run is going.** If a run goes
  wrong, press `Ctrl+Alt+Q` (the kill switch, `integrations/kill_switch.py:28`)
  and write down what you saw. That is a result, not a failure.
- Copy `docs/evidence/TEMPLATE.md` to `docs/evidence/run-YYYY-MM-DD-<slug>.md`
  and record every step there: date, machine, Windows build, display scaling,
  what you did, what happened, and the run id shown in **Activity**.

## 1. Record a task once — pattern path

1. **Home → Start with a recording → Start recording.**
2. Open Notepad (press the Windows key, type `Notepad` or `Bloc-notes`, press
   Enter). If Notepad restores an old tab, press **Ctrl+N** for a blank one.
   Type `Hello Once`, leave the window open two seconds, then close it
   *without saving*, and press **Stop recording**. If Notepad closes without
   asking to save, that is fine; the close is still recorded.
3. **Expected:** the review screen names the application once and shows
   replayable launch, type and close steps; nothing is saved until you approve
   it. Write the count of replayable and observation-only steps.

## 2. Approve once, then run

1. Click **Approve to open it with Once (one-time)**, then **Approve draft and
   edit**.
2. In the editor press **Run** and approve the desktop action gate.
3. **Expected:** Notepad opens, the text appears, the window closes; Activity
   shows the run as **Succeeded** with per-step evidence. A save prompt is
   declined, never answered with a file write.

## 3. Forced mouse-centre fallback

Use a control that exposes no UI Automation `Invoke` pattern (a Windows 11
Settings toggle is the usual example), or record a click on a control whose
pattern is missing. Once then re-resolves the element, checks it is still there,
and clicks its bounding-box centre through `mouse_click`
(`integrations/windows_desktop.py:826`).

- **Expected:** the click lands on the control you recorded, not on a stale
  screen coordinate. If the element moved or vanished, the step fails with a
  plain message instead of clicking something else.
- **Also expected:** the click never goes to a different window that happens to
  be under that point.

## 4. Alt-Tab focus guard

Start a run that types into Notepad, then press **Alt-Tab** to another app while
it runs.

- **Expected:** Once refuses to type into a window that is not in front and
  reports a plain failure for that step; it does not type into the other app.
- This is a behaviour to confirm, not a promised one: the guard's exact wording
  comes from the run, so quote it verbatim in the evidence file.

## 5. 150% display scaling

Set **Settings → System → Display → Scale = 150%**, sign out and back in, and
repeat steps 1–3.

- **Expected:** icons stay sharp (the icon loader uses the device pixel ratio,
  `ui/components/phosphor_icons/__init__.py:5`), no label is clipped, the click
  still lands on the intended control, and the run still reports **Succeeded**.

## 6. Kill switch

Start a run and press `Ctrl+Alt+Q` without touching the Once window.

- **Expected:** the run stops with **Cancelled** in Activity, the footer **Stop**
  control disappears, and nothing is left half-done without a message.
- Then run it once more and let it finish: the hotkey must not fire when no run
  is live.

## 7. Nothing left behind

- **Expected:** no Notepad window is left open by Once, no file was written by a
  run that only typed, and `%LOCALAPPDATA%\Once\logs\once.log` exists with no
  traceback.

## Where the result goes

Fill the copied `docs/evidence/run-YYYY-MM-DD-<slug>.md` during the run, then
record the result in `docs_recovery/EVIDENCE.md` (one section per run: date,
machine, Windows build, what you did, what happened, the run id, and a link to
the filled template). One sentence per step, plus the path of any capture. For
the G2 tour use `docs/RUN_SHEET_G2.md`; for the repair loop use
`docs/RUN_SHEET_G3.md`. Then set the capability's evidence level in
`docs/STATE.md` to `real desktop` — only if every step above was actually run;
that page is the owner's to change, so ask for it.

## What this does not prove

- It does not prove the Chrome/browser path (A5) or the coding-agent loop.
- This manual Notepad recording flow does not prove smart replay. The separate
  opt-in acceptance test
  `tests/test_smart_replay_real_desktop.py::test_saved_approved_workflow_resolves_after_the_target_moves`
  exercises a saved workflow against a controlled local Qt window. Run it from
  an interactive Windows session with
  `$env:ONCE_REAL_DESKTOP = "1"; py -3.12 -m pytest tests/test_smart_replay_real_desktop.py -q`.

### Recorded smart-replay result (2026-12-04)

On Windows 11 build 10.0.26300.10075 the opt-in test passed:

```
> set ONCE_REAL_DESKTOP=1&& .venv\Scripts\python.exe -m pytest -q tests\test_smart_replay_real_desktop.py
1 passed in 11.71s
```

The test created a controlled local Qt window, saved a descriptor-bearing
workflow, approved it, reloaded it, reordered the target control so its
position changed, re-resolved it by identity, clicked through UI Automation,
reran, and checked persisted history.
That is A3 evidence for the approval → rerun loop against a controlled window.
It is **not** G2 or F1: no external application was driven and the five F1
provider methods are still missing. Re-run this test after any change to the
resolver, the UIA adapter or the approval path, and record the new output here.
