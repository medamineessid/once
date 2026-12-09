# Once product vision

Status: current
Last verified: 2026-12-09 · `pilot/integration` `6f71c22`
Owner: owner (all lanes)

Once records a supported Windows desktop task, shows it as plain steps, and
replays it only after approval and only when its targets can be identified.
When a target is missing or ambiguous, Once stops or asks rather than guessing.
A model never decides what to click.

## The loop

1. **Record** a supported task, or build it step by step.
2. **Review** every step in plain language and see which ones are replayable.
3. **Approve** the application and the exact workflow.
4. **Replay** through the bounded policy, with an honest run and step outcome.
5. **Read what happened** in Activity, including the first failure reason and
   persisted evidence.
6. **Repair** a failed target when supported: point at the replacement, save it
   for that step, approve the updated workflow, and retry from the failed step.

## Smart replay and repair

The resolver and its policy are implemented and wired into the approved desktop
path (`engine/smart_replay.py`, `controller/service.py`,
`integrations/uia_adapter.py`). The smart-replay setting remains default-off
for new external applications. Approval-to-rerun and moved-target resolution
passed against a controlled local Qt window; narrow Calculator and Character
Map runs are recorded separately.

The independent G2 external-application changed-screen tour and G3 real-desktop
repair/retry acceptance remain uncalled. A5 Chrome tab/result identity is not
built. Do not describe the resolver as unwired or any uncalled gate as passed.

## Local-first

Runs happen on your machine. Recordings, workflows, approvals and history live
under `%LOCALAPPDATA%\Once`. Cloud analysis is disabled by default and requires
per-use consent when configured.

## Non-goals

- **No AI at replay time.** A model may help draft a recording; it never
  decides what to click and never emits executable code.
- **Windows only.** Windows 10/11 x64 and the Windows UI Automation API.
- **Not an agent that decides by itself.** No autonomous merges, pushes, shell
  commands or unapproved desktop actions.
- **No permanent deletion or silent overwrite** of user files.
- **No universal app coverage.** Apps without usable accessibility information
  are reported as unsupported rather than clicked by guesswork.

## Legacy line

The earlier supervised test-and-fix orchestrator remains in the repository as
legacy code; it is not part of the current record-review-replay product path.
