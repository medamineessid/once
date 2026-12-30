# Known limits

Status: current
Last verified: 2026-12-30 · `feat/a5-chrome-tabs` over `pilot/integration 9db2ccd`
Owner: lane A (replay core)

Once only claims what a step can prove. This page lists what it cannot do today;
`docs/STATE.md` records what it can, with an evidence level.

## Platform

- **Windows 10/11 x64 only.** The desktop adapter is Windows UI Automation
  (`integrations/uia_adapter.py`, `integrations/windows_desktop.py`); nothing
  else exists.
- **Local run invocation.** Launch Windows Python from a native Windows shell
  (PowerShell). Starting it through `cmd.exe /c` from WSL hangs or exits 9
  (`0xC0000409`) at Qt initialisation; the same suite/commands work via
  PowerShell (2026-12-07: full suite `1196 passed, 6 skipped in 178.23s`,
  exit 0; `--smoke-test`, `--diagnose` and `--screenshot` exit 0). Full-suite
  gate evidence is still taken from CI (Windows runner).
- **The kill switch only works while a run is live.** `Ctrl+Alt+Q` is armed
  during a run (`integrations/kill_switch.py:28`) and does nothing otherwise.

## Typing and clicking

- **Typing becomes `TYPE_TEXT` only when the step names a window and a
  non-password text control.** Anything else — a password field, a control with
  no usable text pattern, free-form keystrokes — stays an observation in a
  recorded draft and is reported, never performed.
- **Clicks need one unique, enabled element.** Ambiguous matches are refused.
  When the control exposes no UI Automation pattern, the adapter re-resolves the
  element, re-checks it is still there, and clicks its bounding-box centre
  (`integrations/windows_desktop.py:826`); if it moved or vanished, the step
  fails instead of clicking the old coordinates. A coordinate-only click, with
  no element to verify, is not implemented.
- **Password fields are not automatable**, and neither is anything on the secure
  desktop (UAC prompts).
- **Destructive steps need a per-run confirmation.** Steps classified
  `DESTRUCTIVE` (for example `CLOSE_APPLICATION`) are refused unless the approval
  names that step as confirmed. Visible desktop steps are paced 0.6 s apart.
  Confirmation and pacing are **tests only** until the saved Notepad task is
  re-run on a real desktop.

## Fragile surfaces

- **The Start menu and the taskbar are fragile.** Their windows belong to shell
  processes, their identity changes between sessions, and a recorded click can
  resolve to the wrong surface. Recording them is possible; replaying them is not
  reliable, and a failed step is the expected outcome.
- **Applications with poor accessibility information** (custom-drawn controls,
  DirectUI panels, some Electron apps) expose no stable element identity. Once
  refuses those steps rather than falling back to raw coordinates.
- **Windows 11 Store / single-instance apps** may hand a window to a broker
  process and exit the launcher, so `CLOSE_APPLICATION` can only close a window
  it can prove it owns; otherwise it leaves it open and says so.

## Smart replay

- The resolver, its policy layer and the UI Automation adapter are implemented
  and tested. Descriptor-based replay is available through the controller and
  the Settings switch. The approval → rerun and moved-target path passed on a
  real desktop against a controlled local Qt window (2026-12-04); recordings
  replay as recorded when smart replay is off.
- Changed-screen ask-or-stop behaviour in an external application has not been
  recorded yet; `docs/REAL_DESKTOP_CHECKLIST.md` is the checklist that would
  produce it (G2).

## Browser

- Isolated Chrome via DevTools only: Once launches its own profile and drives
  its active tab. A new tab opened through the DevTools tab API becomes the
  active tab; when no active tab is recorded and more than one page is open,
  steps are refused rather than guessing. Your ordinary browser session is
  never attached to.
- No downloads, uploads, alerts or dialogs, and no free-form JavaScript. The
  A5 new-tab and site-based result-selection path is implemented in the web
  descriptor adapter (`INTERACT_PAGE_ELEMENT`) as **tests only**; no real
  Chrome run is recorded, and there is no browser-event recorder that captures
  `Surface.WEB` descriptors automatically yet.

## Files and history

- Deleting a saved automation removes its JSON file; choosing to delete its runs
  removes those rows and their step results. Both happen only after the
  confirmation dialog, a running automation refuses deletion, and nothing is
  deleted automatically.
- Run history and approvals live in `%LOCALAPPDATA%\Once`; deleting that folder
  loses them, and nothing is synced.

## Evidence

- Real-desktop proof in the repository: the Notepad launch/close flow and the
  kill switch (`shots/after/*.json`), and the G3 repair-loop record on PR #112
  (2026-12-22), which includes read-only pick mode (`Ctrl+Alt+P`) and a retry
  from the failed step. The G2 external-application smart-replay tour is **not
  called**. Everything else is **tests only** or **not verified**.

## Personal data in old records

- The 2026-12-14 pass removed the author mailbox from the historical diff and the owner's
  account name from current docs, captures and probe scripts. Six older
  `docs/ai_engineering_log.md` entries still contain machine paths (the log is append-only),
  and the mailbox remains in commit-author metadata. No history rewrite has been done; treat
  records older than 2026-12-14 as potentially containing the account name.
