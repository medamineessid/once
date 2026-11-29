# Capability matrix — what Once detects, what it does, what it does not

Status: 2026-11-29. Read-only analysis; no tracked file was changed. Evidence lines refer to commit
`adb385c438307a725b7072cbbbf95a32e7b21847`.

This document answers three questions separately: **what the recorder captures**, **what the replay
engine can perform**, and **what the product should eventually support**. They are not the same list.

## 1. Detection — what the recorder captures today

| Input | Captured? | Detail | Evidence |
| --- | --- | --- | --- |
| Mouse clicks | Yes | Any button press; the button identity is ignored, so a right-click and a left-click are recorded the same way | `integrations/recorder.py:268-293` |
| Click target | Yes | UI Automation metadata: automation id, control type, name, class name, password flag; coordinates | `recorder/models.py:21-30` |
| Key presses | Yes, when keyboard capture is enabled | `ctrl+s/a/c/v/x/z/y`, `enter`, `escape`, `tab`; printable characters buffered into text | `integrations/recorder.py:299-371`, `:46-52` |
| Text input | Yes | Buffered printable text, max 500 characters, flushed after 0.7 s idle or at stop | `integrations/recorder.py:388-408` |
| Window events | Yes | Open, close, title change, focus; process name, executable path, SHA-256, signer | `integrations/recorder.py:410-470` |
| Screenshots | No | `MSSScreenshotProvider` exists but nothing calls it | `integrations/recorder.py:476-486` |
| Scroll | No | No mouse-scroll listener | no `on_scroll` in `integrations/recorder.py` |
| Drag | No | Only a press is recorded; no move/release path | `integrations/recorder.py:268-293` |
| Right-click meaning | No | The button argument is ignored, so the replay cannot know it was a right-click | `integrations/recorder.py:268` |
| Double-click meaning | No | Two clicks are recorded as two clicks; no double-click event | `integrations/recorder.py:268-293` |
| Clipboard content | No | No clipboard module anywhere in the repository | grep for `clipboard` finds nothing |
| Key combinations beyond the small set | No | Arrows, Delete, Home/End, Page Up/Down, F-keys, Alt/Win combinations are not captured as steps | `integrations/recorder.py:46-52` |
| IME composition, touch, pen | No | Not modelled | no event kind |

## 2. Action — what the replay engine can do today

| Action | Supported? | Detail | Evidence |
| --- | --- | --- | --- |
| Launch an application | Yes | Approved executable, SHA-256 checked, bounded arguments | `integrations/windows_desktop.py:241+` |
| Wait for a window | Yes | Bounded wait | `integrations/windows_desktop.py` |
| Click an element | Yes, partially | `invoke`, `toggle`, `select` by UI Automation pattern; left-click at the element centre as a fallback | `integrations/windows_desktop.py:761-850` |
| Type text | Yes | Value pattern or keyboard, with readback confirmation | `integrations/windows_desktop.py:900+` |
| Press a shortcut | Yes, small allowlist | `ctrl+s/a/c/v/x/z/y`, `enter`, `escape`, `tab` | `integrations/windows_desktop.py:992-1020`, `engine/workflow.py:318-330` |
| Close an application | Yes | Only applications this run launched, PID/window-scoped | `integrations/windows_desktop.py` |
| Inspect a window or element | Yes, read-only | `INSPECT_WINDOW`, `INSPECT_UI_ELEMENT` | `engine/workflow.py` |
| Check a path or file text | Yes, read-only | `INSPECT_PATH`, `VERIFY_PATH_EXISTS`, `VERIFY_FILE_TEXT` | `engine/workflow.py` |
| Right-click | No | No right-click action; the click step is invoke/toggle/select or left-centre | `integrations/windows_desktop.py:761-850` |
| Double-click | No | No double-click action | same |
| Scroll | No | No wheel action | same |
| Drag and drop | No | No drag action | same |
| Arbitrary key combinations | No | The allowlist is deliberately small | `engine/workflow.py:318-330` |
| Clipboard paste content | No | The shortcut is sent; the clipboard is not read or restored | `integrations/windows_desktop.py:992-1020` |
| Menu navigation | Partial | Menu items exposed by UI Automation can be clicked; no dedicated menu step | `integrations/windows_desktop.py:761-850` |
| File dialogs | Partial | Standard dialogs expose UI Automation; the workflow can click and type, but there is no dedicated file-dialog step | `integrations/windows_desktop.py` |
| Browser actions | Partial | CDP code exists, fake-tested, no live Chrome proof | `integrations/chrome_devtools.py` |

## 3. Copy and paste, specifically

**The shortcut is recorded; the clipboard content is not.**

- `Ctrl+C` and `Ctrl+V` are captured as `KEY_PRESS` events with `key="ctrl+c"` and `key="ctrl+v"`
  (`integrations/recorder.py:344-355`; `_CTRL_LETTERS` includes `c` and `v`).
- The clipboard is never read, stored, or restored. There is no clipboard module in the repository.
- At replay, Once sends the same shortcut to the identified window
  (`integrations/windows_desktop.py:992-1020`).
- The paste therefore uses **whatever is on the clipboard at replay time**. If the source selection
  is identical and the application copies the same data, it works. If the clipboard changed, or the
  selection changed, the pasted result differs. The workflow does not contain the copied data.
- Password fields are skipped, so copy/paste there is never recorded
  (`integrations/recorder.py:312-315`).

This is a deliberate safety choice: clipboard contents can hold secrets, and storing them would
create a new sensitive data store. The pilot documents the limitation and keeps shortcut fidelity.
Capturing clipboard content is a later decision that requires redaction, consent, and a storage
design.

## 4. Fidelity tiers

The tiers are the roadmap. They separate "what the pilot must do" from "what the product should
eventually do." No tier is claimed unless it has evidence at the stated level.

| Tier | Actions | Status today | Target |
| --- | --- | --- | --- |
| **F0** | Launch, wait, click (invoke/toggle/select/left-centre), type, small shortcut set, close, inspect, path checks | Implemented and tested; two real-desktop proofs | Keep |
| **F1** | Left click, double click, right click, scroll, expanded shortcut set, window focus, copy/paste shortcut fidelity | Partly implemented: left click and copy/paste shortcuts exist; double click, right click, scroll, expanded keys, and focus do not | **Pilot must** |
| **F2** | Drag and drop, menu navigation, file dialogs, clipboard content with consent, multi-monitor coordinates | Not implemented | Pilot should / next |
| **F3** | Canvas and custom-drawn apps, elevated apps, vision fallback, IME, touch/pen | Not implemented | Later |

## 5. The boundary

The product boundary is **not** a list of apps. It is:

- Windows 10/11 x64.
- One signed-in user, one machine.
- Applications that expose usable UI Automation metadata.
- Actions in the supported fidelity tier.
- A human present for the first run and for repairs.

Outside the boundary, Once must stop with a plain message. It must not guess, and it must not claim
to have performed an action it did not perform.

## 6. What "no defined order nor actions" means

The recorder captures an arbitrary sequence. The workflow is a linear tuple of steps in the order
the user performed them (`engine/workflow.py`). There is no fixed script, no fixed app list, and no
fixed action order. The engine executes the recorded sequence deterministically. The resolver
handles a changed screen; the repair loop handles an unknown target.

The limit is the **action vocabulary**, not the order. A task that uses only supported actions can
be recorded in any order. A task that uses an unsupported action stops at that step and says so.

## 7. What is missing for "everything"

| Missing piece | Why it is not a wiring change |
| --- | --- |
| Button identity | The recorder ignores the mouse button; the event model has no button field |
| Double-click | No event kind and no replay action |
| Scroll | No listener and no wheel action; needs a bounded scroll step |
| Drag | Needs press, move path, release, and a safety policy for drag targets |
| Expanded keys | The allowlist is a safety boundary; every new combination needs review and tests |
| Clipboard content | Needs redaction, consent, storage, and a decision about secrets |
| Menus and file dialogs | UI Automation exposes them, but the resolver must handle transient popups |
| Canvas/custom apps | No UI Automation metadata; needs vision or app-specific adapters |

Each row is a small project, not a one-line change. That is why the pilot has tiers.

## 8. Evidence summary

- Suite: `1012 passed, 4 skipped in 192.73s`, exit 0 (`docs_recovery/pytest_full.log`).
- Real desktop: Notepad and Character Map scripts passed
  (`docs_recovery/notepad_proof.log`, `docs_recovery/shots/after/core-flow.json`).
- Approval refusal: bare, forged, and unapproved objects refused; positive control ran
  (`docs_recovery/approval_refusal.log`).
- Run-path probe: `run_workflow` returns `INCONCLUSIVE` for desktop steps without adapters;
  `run_replay` refuses `TYPE_TEXT` (`docs_recovery/run_path_probe.log`).
- Copy/paste: shortcut recorded, clipboard not stored (code inspection above).
