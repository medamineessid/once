# Demo checklist

Status: current
Last verified: 2026-12-17 · `pilot/integration` `bb2f645` (wiring checked in
code; the demo itself was not run)
Owner: lane C (proof and delivery)

The finish line from `docs/PLAN.md`: **record once; change the screen (more tabs,
the wanted result lower in the list); replay finds the right thing or asks, and
never clicks wrong.** Smart replay is implemented and the controller routes it
behind the default-off **Enable smart replay** switch in Settings. The full
external-application changed-screen tour is still open, and no pick-one dialog
is wired into the app path yet.

## Before you start

```powershell
.\.venv\Scripts\python.exe app.py
```

Close every Notepad window you are not using. Have a second Notepad window ready
for the "change the screen" beat. Decide whether **Settings → Enable smart
replay** is on or off, and say which one you are demonstrating. Do not touch the
mouse or keyboard while a run is going; if it goes wrong, press `Ctrl+Alt+Q`.

## The five-beat demo (about 6 minutes)

1. **Record once.** Home → **Start with a recording** → **Start recording** →
   open Notepad, type `Hello Once`, open a menu, close *without saving* →
   **Stop recording**.
   *Say:* "Once captured the window, the control it typed into and the close, not
   screen coordinates."

2. **Review.** Point at the step list: replayable steps, observation-only steps,
   and the one-time application approval (path + SHA-256).
   *Say:* "Nothing runs until I approve this application and these actions."

3. **Change the screen.** Open a second Notepad window, or move and resize the
   first, so the target is no longer where it was recorded.

4. **Replay.** **Run** → approve the gate.
   *Say, with smart replay on:* "It re-resolves a descriptor-bearing target
   instead of replaying a position." With smart replay off, the step uses its
   recorded target and may fail after the screen changed. Watch for the honest
   outcome in Activity: `Succeeded`, `Partly performed`, or a failure whose
   first line is a plain reason.

5. **Never a wrong click.** If the target moved somewhere ambiguous, show that
   Once stops rather than clicking the nearest thing — read the reason aloud
   from Activity. The resolver's ask-instead-of-guess behavior is proven in the
   scenario lab (`tests/test_scenarios_lab.py`); the app path has no pick-one
   dialog wired yet, so do not claim that it asked.

Then show **Stop** and `Ctrl+Alt+Q` on a second run, and the persisted row in
Activity after a restart.

## Fallback script — changed-screen replay does not resolve

If step 4 does not re-resolve, do not fake it. Say what is true and show the
parts that do work:

1. Record and approve as in beats 1–2.
2. Run it with the window in place: **Succeeded**, evidence shows the control it
   typed into.
3. Then prove the honesty half: close the target window first, run again, and
   show the failed step. Quote its exact first line from Activity —
   Once should report a miss instead of clicking something else.
4. Close with: "The resolver that turns a changed screen into a found control,
   a question, or a safe stop is implemented and tested behind the default-off
   smart replay switch. The full external-application tour is not verified yet."

Never claim the changed-screen beat as demonstrated if it did not happen. The
remaining external-application tour is G2 (`docs/RUN_SHEET_G2.md`).

## What to have open

- Home, then My automations, then Activity.
- `docs/STATE.md` for the evidence levels, and `docs/UI_DEFECTS.md` if a UI
  defect is visible: name it as a known defect instead of apologising for it.

## After the demo

Copy `docs/evidence/TEMPLATE.md` to `docs/evidence/run-YYYY-MM-DD-<slug>.md`
and fill the copy — run identity, preconditions, one row per step with its
observed result, exact commands and output, captures, gaps, and the signed
attestation. Do not write a run into the template itself. Link the completed
copy from `docs_recovery/EVIDENCE.md` and tell the owner which claims are now
**real desktop** instead of **tests only**.

Before committing any capture, evidence record or demo note, walk
`docs/evidence/PRIVACY_CHECKLIST.md`. Record `Redaction checked: yes` for each
image (or `no` with a reason, which keeps the lower evidence level) and write
any `Removed:` note in the evidence copy.
