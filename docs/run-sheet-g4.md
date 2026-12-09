# G4 run sheet — second application, no app-specific engine code

Status: prepared, not run
Last verified: 2026-12-09 · `pilot/integration` `6f71c22`
Owner: the independent reviewer who runs it

This is a run sheet, not a result. G4 remains **not called** until the real
desktop run and independent repeat are recorded. The Calculator harness already
exists at `scripts/accept_second_app.py`; its `--fake` mode is wiring evidence
only.

## What G4 has to answer

Can the same generic UI Automation workflow execute a short task in Calculator
without a Calculator-specific adapter or product branch, and report the
observed result honestly?

## Who may run it

Use a person with a Windows 10/11 x64 desktop. The owner runs the first
acceptance attempt; a second person who did not author the relevant changes
repeats it. Record both identities and the head under test. If the assigned
person authored the code under test, choose another reviewer.

## Preconditions

- Clean checkout at the exact head under test; record `git log -1 --oneline`.
- Use a scratch data directory and the repository's normal Windows test
  environment.
- Close other Calculator windows. Do not use personal files or sensitive data.
- Keep the pointer and keyboard untouched during a live run; use Stop or
  `Ctrl+Alt+Q` if it behaves unexpectedly.

## Run

1. Optional mechanical pre-check:

   ```powershell
   .\.venv\Scripts\python.exe scripts\accept_second_app.py --fake
   ```

   Record the exact output. `acceptance_claim: false` is expected and is not
   G4 evidence.

2. Run the same harness on the real desktop, without `--fake`:

   ```powershell
   .\.venv\Scripts\python.exe scripts\accept_second_app.py
   ```

3. Confirm that Calculator opens, the generic workflow enters `7 + 8`, the
   observed result is `15`, and the workflow closes only the application it
   launched. Record the run status and each step message verbatim.
4. Confirm the product uses the generic UI Automation provider; no
   Calculator-specific engine adapter or code path was added.
5. Have the independent reviewer repeat the run on their own Windows desktop
   from the same head.

If the harness fails, stop and preserve the exact output. Do not change
selectors or add an app-specific path just to obtain a pass. A documented
boundary is a valid G4 outcome only if the owner narrows the product claim and
records the decision.

## Record

```text
Runner / independent reviewer:
Date:
Windows build / display scaling:
Head under test:
Fake pre-check output:
Real run output and run id:
Observed Calculator result:
Per-step messages:
Unexpected windows or leftover process:
App-specific code required (yes/no):
Independent repeat result:
What could not be checked:
```

Attach only app-window captures reviewed by a person; keep captures with
personal data local. The owner records any gate decision in the handoff and
evidence index after reviewing the completed record.
