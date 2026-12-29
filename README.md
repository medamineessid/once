<p align="center">
  <img src="assets/readme/banner.svg" alt="Once: record once, replay safely" width="100%">
</p>

<p align="center">
  <a href="https://github.com/medamineessid/once/actions/workflows/tests.yml"><img src="https://github.com/medamineessid/once/actions/workflows/tests.yml/badge.svg?branch=pilot%2Fintegration" alt="CI status"></a>
  <img src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-2472B0?style=flat-square" alt="Platform: Windows 10 and 11">
  <img src="https://img.shields.io/badge/python-3.14-2472B0?style=flat-square" alt="Python 3.14">
  <img src="https://img.shields.io/badge/local--first-no%20telemetry-0B1F33?style=flat-square" alt="Local-first, no telemetry">
</p>

Status: current · Last verified: 2026-12-23 · base `pilot/integration` `92f016c` · Owner: owner

> The refreshed README is now on `main`. The verified feature rows and screenshots
> were checked on `pilot/integration` (`6ba87f4`); `main` itself still carries the
> earlier G1 release code (`c0561d3`) until release PR #112 is merged.

## Demo

<p align="center">
  <img src="assets/readme/demo-placeholder.svg" alt="Placeholder for the Once demo GIF (not recorded yet)" width="880">
</p>

The demo GIF is not recorded yet. A person must record it on a real Windows desktop. No
automation was driven to make this placeholder. The exact steps are in
[`docs/RECORD_DEMO.md`](docs/RECORD_DEMO.md).

### Screenshots

Real Once app-window captures at 1280×820 with synthetic sample data. The window shows the
same navy, glacier-blue and lemon design you get on launch.

| Home | Automation details |
| --- | --- |
| <img src="docs/screenshots/readme/home.png" alt="Once Home page with the Record and Build buttons" width="100%"> | <img src="docs/screenshots/readme/details.png" alt="Automation details with three plain-English steps and a flow diagram" width="100%"> |
| **My automations** | **Activity** |
| <img src="docs/screenshots/readme/automations.png" alt="Saved automations with Run, Open and Delete buttons" width="100%"> | <img src="docs/screenshots/readme/activity.png" alt="Activity page showing succeeded and failed runs with a plain failure reason" width="100%"> |

## The problem

Windows desktops are full of small repeated tasks: open a window, type the same text, close
it, rename files, fill the same form. People do them by hand, or use automation that runs
arbitrary code, clicks by screen position, or keeps going when the screen changes. A wrong
click or a silent edit is worse than a stopped task.

Once takes a stricter path. Record the task once, read every step in plain English, approve
the exact application and actions, then replay step by step. When a target is missing,
changed, or unclear, Once stops at that step and says why. It never guesses. It is
local-first: no telemetry, no auto-update, no cloud account, and no network use unless you
configure an integration.

## Proven features

| Capability | Evidence level | What was actually checked |
| --- | --- | --- |
| Record → review → approve → run a desktop task | **Real desktop** (Notepad launch and close) | Recorded the Notepad flow, approved the application once, ran it twice. Both runs ended `SUCCEEDED` with no window left behind (`shots/after/notepad-flow.json`). |
| Repair loop: fail, point at the moved control, approve a new target, retry | **Real desktop** (G3, 2026-12-22) | A failed run, a picked target, a fresh approval, and a retry that succeeded. The step already done earlier stayed `SKIPPED` (`Not repeated: completed in an earlier run.`); linked history, restart and stale-target refusal were verified. |
| Kill switch `Ctrl+Alt+Q` | **Real desktop** | Stopped a live run (`shots/after/kill-switch.json`). |
| Read-only pick mode `Ctrl+Alt+P` | **Real desktop** (used in the G3 run) + tests | Picking returns a descriptor without clicking. Own-window and password refusals are covered by tests. |
| Smart replay: find a recorded control again when the screen changes | **Default off**. Resolver is tested; moved-control path proven on a controlled local Qt window. | The resolver, policy and UI Automation adapter are tested. The changed-screen tour in a third-party application is **not verified** (G2 not called). |
| Recording UI, step kinds, validation, JSON workflow files, SQLite run/approval/repair history, editor, pick and repair surfaces | **Tests only** | Green pytest suite with fake providers. No real-desktop claim in this row. |
| Replaying typing and clicks from UI Automation descriptors | **Tests only** | The Notepad real-desktop record covers launch and close. Typing and clicks replay only when the step carries a valid target; password fields and coordinate-only steps are refused. |
| One-folder Windows build | Build + viewed captures | `dist\Once\Once.exe --smoke-test` exited 0 and the packaged one-folder build opened. No public distribution decision yet. |

Details and evidence links live in [`docs/STATE.md`](docs/STATE.md) and
[`docs/known_limits.md`](docs/known_limits.md).

## Quick start

Requirements: Windows 10 or 11 (x64) and Python 3.14 (the version CI runs). Run these
commands in PowerShell from the Once folder:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe app.py
```

Once opens on **Home** with two entry points: **Record** (perform the task once) and
**Build** (place the steps yourself). On `pilot/integration`, `Once.cmd` starts the app
without a terminal window when the `.venv` folder already exists. The older diagnostic
window is still reachable with `--classic`.

**Run the checks** (the test suite is offscreen and uses fake providers; tests never touch a
real desktop):

```powershell
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pytest -q
```

The real-desktop test is opt-in with `ONCE_REAL_DESKTOP=1` and is skipped otherwise. The
person-run pass is [`docs/REAL_DESKTOP_CHECKLIST.md`](docs/REAL_DESKTOP_CHECKLIST.md), and
[`docs/first_run.md`](docs/first_run.md) walks through the first use.

## How it works

```mermaid
flowchart LR
    R["Record a task or build the steps"] --> V["Review every step in plain English"]
    V --> A{"Approve this run?"}
    A -- "No" --> X["Nothing runs"]
    A -- "Yes" --> S["Check the next step: approved app, allowlisted action, one clear target"]
    S --> P["Perform the step and log the result"]
    P --> S
    S -- "Target missing, changed or ambiguous" --> F["Stop at that step; nothing is guessed"]
    F --> Q["Point at the moved control; approve the new target"]
    Q --> S
```

Every mutating run goes through one approval gate. A step is performed only when the
application is approved, the action kind is allowlisted, and exactly one target matches.
Runs, decisions, approvals and repairs are saved in local SQLite history under
`%LOCALAPPDATA%\Once`.

## Limitations and roadmap

**Limits today**

- **Windows only.** Windows 10/11 x64 with Windows UI Automation. Apps without usable
  accessibility metadata, custom-drawn controls, and some Electron apps are refused
  instead of clicked by coordinates.
- **No password or secure-desktop automation.** Password fields and UAC prompts are out of
  scope.
- **Fragile surfaces.** The Start menu, taskbar, and some Windows 11 single-instance apps
  can change identity or hand off to a broker process. Once may stop because it cannot
  prove the target.
- **No arbitrary code or shell steps.** Replay performs only the built-in allowlisted
  step kinds. No model decides what to click at replay time.
- **Smart replay is default-off.** The resolver is tested and proven on a controlled local
  window; the changed-screen tour in an external application (G2) is not recorded.
- **Gates and release.** G1 (approval and policy safety) and G3 (real-desktop repair loop)
  passed. G2 is not called, G4 was withdrawn, G5 (user sessions) is deferred, and public
  release is not decided.
- **Packaging.** Only the one-folder build is verified. There is no installer or public
  download yet.
- **License.** No license file exists yet. Treat the repository as all rights reserved
  until the owner adds one.

**Roadmap**

- Record G2: smart replay against a real external application with a changed screen.
- Run G5 user sessions and make a public release decision.
- Extend reliable app coverage where UI Automation metadata exists; never fall back to
  blind coordinates.
- Record the real demo GIF ([`docs/RECORD_DEMO.md`](docs/RECORD_DEMO.md)).

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first. Small, tested changes are welcome. Use the
issue templates to report a bug or ask for a feature, and follow the pull request template.
Never weaken or skip a test, never add secrets, and never make a test depend on a real
desktop. The approval gate, kill switch, history and policy boundaries in
[`AGENTS.md`](AGENTS.md) are non-negotiable. The owner reviews and merges pull requests.

## Start here

- [`docs/STATE.md`](docs/STATE.md) — what works now, with an evidence level per capability.
- [`docs/PLAN.md`](docs/PLAN.md) — lanes, tasks and status.
- [`docs/CONTEXT.md`](docs/CONTEXT.md) — one page on what Once is and its folder map.
- [`docs/decisions.md`](docs/decisions.md) — decisions that are not re-litigated.
- [`AGENTS.md`](AGENTS.md) — boundaries and the non-negotiable rules.
- [`docs/WORKFLOW.md`](docs/WORKFLOW.md) — branch, pull request and append-only log rules.
- [`docs/COLLABORATOR.md`](docs/COLLABORATOR.md) — how work reaches `main`.
- [`docs/README.md`](docs/README.md) — the index of every living document.
- [`docs/first_run.md`](docs/first_run.md) — the first-run walkthrough and common snags.
- [`docs/known_limits.md`](docs/known_limits.md) — what Once cannot do yet.
- [`docs/DEMO.md`](docs/DEMO.md) — demo kit (draft script, not yet rehearsed).
- [`docs/REAL_DESKTOP_CHECKLIST.md`](docs/REAL_DESKTOP_CHECKLIST.md) — the person-run checklist.
- [`docs/RECORD_DEMO.md`](docs/RECORD_DEMO.md) — how to record the README demo GIF.
- [`CHANGELOG.md`](CHANGELOG.md) — what changed, including defects found while verifying it.
- [`docs/ai_engineering_log.md`](docs/ai_engineering_log.md) — append-only engineering log.

## License

No license file exists yet. Until the owner adds one, treat the repository as all rights
reserved and ask the owner before reusing it.

## Legacy code

Before record → review → replay, Once was a supervised test-and-fix orchestrator with
invoice verification, redacted evidence bundles and coding-agent proposals. That code still
exists (`engine/verifier.py`, `engine/acceptance.py`, `engine/agent_change.py`,
`integrations/coding_agent.py`). It is historical and is not reached by the current
record → review → replay path. See [`docs/CONTEXT.md`](docs/CONTEXT.md).
