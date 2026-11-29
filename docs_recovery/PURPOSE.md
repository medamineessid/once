# Purpose — Once

Status: proposed, 2026-11-29. Read-only recovery folder; no tracked file was changed.

## The one sentence

**Once records what you do on your desktop and repeats it faithfully — and when the screen has
changed, it stops and asks instead of guessing.**

## The user

A person with a repetitive desktop task that has no API and no trustworthy macro: copying data
between old applications, exporting a weekly report, filling the same form, filing downloads.

This is a product for a public user eventually, but the two-week pilot is used by the owner and two
known people on one Windows machine. Public distribution is a later phase; it needs an installer,
code signing, a license, and support, none of which exist today.

## The job

1. Show Once the task once.
2. Review the steps in plain language.
3. Approve the exact workflow.
4. Run it again whenever the task is needed.
5. When something has moved, point at the right control once. Once remembers it and retries.

## The promise

- **Faithful.** It repeats the actions the user performed, in the order they were performed.
- **Safe.** It never clicks or types into a window it did not identify.
- **Honest.** When it cannot identify a target, it stops and asks. It does not guess.
- **Local.** No account, no telemetry, no network by default.

## The non-goals

- Not a demo with a fixed script.
- Not a finite list of supported apps. The boundary is "apps that expose usable UI Automation,"
  not "these three apps." The conformance set is a test sample, not the product boundary.
- Not an LLM that decides actions at runtime. An LLM may draft or rank; the deterministic engine
  executes, and a human approves.
- Not file management, a phone app, a public installer, or a plugin marketplace in this phase.

## What "working app" means

A working app is not a scripted demo. It is a program a real person can use for a real task, with a
known boundary:

- It works for tasks composed of the actions it supports.
- It stops with a plain message on an action it does not support.
- It never silently skips a step or clicks the wrong thing.
- It records evidence of what it did.

The two-week pilot proves the general mechanism — record, resolve, ask, repair, retry, history — on
the most common desktop actions. Full fidelity is the destination, not a two-week claim. The
fidelity tiers and the roadmap are in `CAPABILITY_MATRIX.md`.

## The reality check

"Everything the user does" is a large surface: left click, double click, right click, scroll, drag,
copy and paste, menus, file dialogs, window switching, keyboard combinations, text selection. Today
the engine supports a subset. Adding the rest is not a matter of wiring; each action needs a
recorder event, a workflow step, an executor implementation, a policy entry, and tests.

If a plan claims full fidelity in two weeks, it is repeating the overpromising that caused the
current mismatch between the product story and the code. This plan does not claim that. It claims a
working general mechanism plus the first fidelity tier, with a written roadmap for the rest.

## Evidence

- The engine's step kinds and the replay adapter are in `engine/workflow.py:28-49` and
  `integrations/windows_desktop.py`.
- The recorder's event kinds are in `recorder/models.py:9-18`; the capture code is in
  `integrations/recorder.py:268-408`.
- The current limits are in `docs/known_limits.md` and `docs_recovery/CAPABILITY_MATRIX.md`.
- The full suite result is in `docs_recovery/pytest_full.log`: `1012 passed, 4 skipped`.
