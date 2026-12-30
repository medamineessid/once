# Once demo kit — record once, change the screen

Status: draft — script only, not yet rehearsed
Last verified: 2026-12-17 · checked against `pilot/integration` `bb2f645`; the
demo itself was not run
Owner: lane C (proof and delivery)

The finish line from `docs/PLAN.md`: **record once; change the screen (more tabs,
the wanted result lower in the list); replay finds the right thing or asks, and
never clicks wrong.**

This kit has two tracks:

- **Track A — the headless scenario lab.** Repeatable in about a minute, no
  desktop risk, evidence level **tests only**. It backs the resolver's claim.
- **Track B — the app demo.** About eight minutes on a real Windows desktop. It
  backs the record → review → approve → run claim and shows the honest failure
  when the screen changes.

Nothing here is **real desktop** evidence until a person runs it and fills in
`docs/evidence/demo_run.md`. This page is a script, not a result.

The older Notepad-only checklist remains at `docs/demo_checklist.md`; this kit
keeps its safety rules and adds the headless track and the evidence file.

## Before you start

- Track A needs the project venv and PySide6. On a headless Linux host set
  `QT_QPA_PLATFORM=offscreen`; on Windows PowerShell use
  `.venv\Scripts\python.exe`.
- Track B needs Windows 10/11, a normal desktop, and the project venv:
  `.venv\Scripts\python.exe app.py`.
- Close every Notepad window that you are not using.
- Do not touch the mouse or keyboard while a run is live. The kill switch is
  **Ctrl+Alt+Q**.
- Smart replay is **default-off**. The Settings page has
  **Enable smart replay**; decide which story you are telling before you start.

## Track A — headless proof (tests only, about 1 minute)

```powershell
.venv\Scripts\python.exe -m pytest -q tests/test_scenarios_lab.py
```

On a headless Linux host:

```bash
QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_scenarios_lab.py
```

The suite prints one `PASS` or `FAIL` line per scenario variant, then a summary
like:

```
pass rate: 100% (N/N variants), prompts: N, WRONG actions: 0
```

What to point at, in order:

1. **The matrix can fail.** `test_the_lab_counts_a_wrong_action_and_fails_the_variant`
   proves a deliberately bad adapter is counted as `WRONG actions: 1`. A green
   matrix is not self-congratulation.
2. **The control moves.** `qt-tab-plus-moves` records the `+` on A and replays
   it while tabs push it right. `qt-chrome-tabs-push-plus` is the Chrome-style
   sibling (a title and close control per tab), present in
   `tests/scenarios/catalog.py` on this base.
3. **The result moves.** `web-row-in-list` records `Invoice 1042` and replays it
   while adverts appear above the list. `web-result-below-ads` puts sponsored
   rows inside the results so the wanted row drops lower; it is present in
   `tests/scenarios/catalog.py` on this base.
4. **Ambiguity asks.** A twin `+` (`qt-tab-plus-moves/D`) and duplicate rows
   (`qt-list-reorders/C`) produce `ASK_USER`, not a guess.
5. **A missing target stops.** `qt-list-reorders/D`, `qt-dialog-sometimes/C`,
   and `web-form-button/D` produce `STOP` with nothing performed.
6. **The same matrix runs twice.** The suite runs it through the bare resolver
   and through the flag-gated `SmartReplay` integration.

Say: "This is tests only. It proves the resolver finds the recorded control by
identity, asks when it is ambiguous, or stops when it is gone. It does not prove
a real desktop run."

On base `bb2f645` the suite prints `8 passed`, including the two new cases. The
count grows as cases land; the line that matters is `WRONG actions: 0`.

## Track B — app demo (real desktop, about 8 minutes)

### 1. Record once

1. **Home → Start with a recording → Start recording.**
2. Open Notepad, type `Hello Once`, wait two seconds, then close it **without
   saving**.
3. Press **Stop recording**.
4. **Expected:** the review screen names the application once and shows
   replayable launch, type, and close steps. Nothing is saved until you approve
   it. Write down the replayable and observation-only counts.

### 2. Review and approve once

1. Point at the step list and the one-time application approval (path and
   SHA-256).
2. Click **Approve draft and edit**.
3. **Expected:** the draft opens as a saved automation. It is not running.

Say: "Nothing runs until I approve this application and these actions."

### 3. Run it in place

1. Open **My automations**, select the saved automation, press **Run**.
2. Approve the desktop action gate with **Approve for this run**.
3. **Expected:** Notepad opens, the text appears, the window closes without a
   save prompt answered. **Activity** shows the run as `Succeeded` with per-step
   evidence.

### 4. Change the screen

Repeat the run after one of these:

- move and resize the Notepad window, or
- open a second Notepad window so the old position is no longer unique.

### 5. Show the honest outcome

- **Smart replay off (default):** the run is expected to stop with a plain
  failure that names the step and says the control could not be found. It must
  not click the nearest thing. Read the exact first line from Activity and quote
  it in the evidence file.
- **Smart replay on (Settings → Enable smart replay):** a descriptor-bearing
  step may re-resolve the control by its recorded clues, or it may stop with a
  plain reason. The replay path does **not** open a pick-one dialog on this
  base: the dialog is sample-fed only (`tests/test_run_report.py`) and nothing
  calls it from a run. Do not claim it asked unless you saw a question on
  screen.
- **Either way:** nothing outside the recorded target may be touched. A failure
  that reports the miss is the honest outcome, not a demo failure.

### 6. Stop and persistence

1. Start another run and press **Stop** or **Ctrl+Alt+Q**.
2. **Expected:** **Cancelled** in Activity, the footer Stop control disappears,
   and no Notepad window is left behind by Once.
3. Restart Once and confirm the run rows are still in Activity.

## Which fixture backs which claim

| Claim | Backing |
| --- | --- |
| Tabs push the `+` and replay still finds it | `tests/scenarios/catalog.py` `qt-tab-plus-moves`; Chrome-style sibling `qt-chrome-tabs-push-plus` |
| Adverts push the wanted result lower | `tests/scenarios/catalog.py` `web-row-in-list`; lower-row sibling `web-result-below-ads` |
| A twin target asks instead of guessing | `qt-tab-plus-moves/D`, `qt-list-reorders/C`, `qt-destructive-delete/B` and `/C` |
| A missing target stops with nothing performed | `qt-list-reorders/D`, `qt-dialog-sometimes/C`, `web-form-button/D`, `web-result-below-ads/D` |
| The metric can fail | `tests/test_scenarios_lab.py::test_the_lab_counts_a_wrong_action_and_fails_the_variant` |
| Both the bare resolver and smart replay are exercised | `tests/scenarios/lab.py` `run_matrix` and `run_matrix_through_smart_replay` |

The surfaces themselves are local fixtures: an offscreen Qt widget tree
(`tests/scenarios/qt_window.py`) and a stdlib HTTP server on `127.0.0.1`
(`tests/scenarios/web_app.py`). No browser is launched and no real desktop
input is sent by the lab.

## Where the evidence goes

- Fill in `docs/evidence/demo_run.md` for every rehearsal or demo run.
- `docs/evidence/TEMPLATE.md` is on this base (TASK-015); use its fields and
  rules too, and follow `docs/evidence/PRIVACY_CHECKLIST.md` before committing
  any capture or note.
- App-window captures only, one sentence per image, paths under `shots/demo/`.
  Never commit a full-desktop image.
- Use neutral machine paths in the evidence: `<user>`, `<machine>`, and
  `%LOCALAPPDATA%\Once\...`, never a real account name.

## What not to claim

- Not G2, G3, G4, or G5.
- Not a real Chrome/DevTools run; A5's new-tab and site-based result path is
  tests only.
- Not the repair loop; G3 is not called.
- Not a pick-one dialog during replay; B6's dialog and run report are
  sample-fed and not wired into a run.
- Not **real desktop** until a person has run every beat and recorded it.

## If the app demo cannot run

Say so and use Track A only. The fallback close is:

> "The resolver that turns a changed screen into a found control, a question, or
> a safe stop is implemented and tested, and it is behind the default-off smart
> replay switch. The app path is not claimed as a real-desktop result today."

Do not tick a box from memory. An unrun step is **not verified**.
