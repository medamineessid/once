# Once — Recovered Architecture

Read-only reconstruction of the repository as it exists at commit
`adb385c438307a725b7072cbbbf95a32e7b21847` (branch `main`, 2026-11-27).

How this document was produced: Python files were read with an AST pass for module docstrings and
class/function names, then selected modules were read in full. The test suite was executed once
(command and result in `CURRENT_SCOPE.md` §5). No file in the repository was created, modified or
deleted; the only writes were the three files in `docs_recovery/`.

Two notes about the state of the working tree. `git status --porcelain` reports
`M ui/pages/home.py` with an empty `git diff` (a line-ending difference only) and untracked
`tasks/TASK-005.md`, `tasks/TASK-006.md`, `tmp/`. Everything below describes tracked files, not
those untracked artifacts.

Where a document in `docs/` claims something the code does not contain, it is flagged in
§11. This document does not repeat those claims as fact.

---

## 1. What the program actually is

The entry point's own docstring states the shape: *"Builds the Qt application and shows the main
window. File-system work belongs to the engine package; this module only wires the UI together."*
(`app.py:1-5`).

The shipped program is a **Windows desktop application that stores, runs and reviews declarative
automations, records new ones from real input, verifies headless commands, and supervises
coding-agent proposals**. It is not, in this commit, a file-management tool: the planner, executor
and undo machinery that `AGENTS.md` describes do not exist as code (§11.1).

There is no server, no scheduler and no background service. The process opens SQLite, builds one
window, and exits when the window closes (`app.py:143-260`).

## 2. Entry point and process lifecycle

`app.py` is the only executable entry (packaged by `once.spec`).

| Concern | Location |
| --- | --- |
| Flag parsing, Qt argv stripping (`--smoke-test`, `--shell`, `--classic`, `--screenshot`, `--page`, `--diagnose`) | `app.py:22-86` |
| Rotating UTF-8 log in `<app_data>/logs/once.log` (1 MB × 2 backups) and an unhandled-exception hook | `app.py:60-90` |
| Default app data folder `%LOCALAPPDATA%/Once`, overridable to a throwaway folder for capture runs | `app.py:99-101`, `app.py:124-126` |
| Window construction and failure reporting (three specific fatal cases: `OSError`, `StorageError`, `sqlite3.DatabaseError`) | `app.py:105-241` |
| Shell window is the default; `--classic` still reaches the older window | `app.py:153-156`, `app.py:38` |

`build_window()` returns `(QApplication, MainWindow, WorkflowService, RecordingService)` so tests
can drive and shut down the real wiring without an event loop (`app.py:108-140`).

## 3. Package map

Line counts are from `wc -l` at this commit; they are here to convey size, not importance.

| Package | Purpose (from module docstrings) | Size |
| --- | --- | --- |
| `app.py` | Entry point; builds `QApplication`, logging, services, window | 319 |
| `ui/` | PySide6 widgets and pages; shell, pages, editor canvas, components, design tokens | 10,230 |
| `controller/` | "Qt-free services that connect the UI to the workflow engine" | 2,125 |
| `engine/` | Deterministic, Qt-free domain logic: workflow model, runner, replay policy, resolver, verifier, loop | 3,876 |
| `storage/` | SQLite connection/migrations/history, workflow JSON, layouts, app registry | 1,473 |
| `integrations/` | Optional OS boundaries: pywinauto desktop, Chrome DevTools, git coding agent, recorder, kill switch | 4,034 |
| `recorder/` | Recording models, redaction, JSON storage, raw drafts | 278 |
| `ai/` | Provider protocol, fake provider, opt-in Gemini/Anthropic analysis, interview, approval gate, credentials | 1,136 |
| `tests/` | 97 test modules, 926 test functions | 21,814 |
| `scripts/` | Verification gate, fixture generators, probes, demo/proof scripts | — |

### 3.1 Layer rules, as encoded in tests

- `engine/` must not import `PySide6`, `shiboken6`, `ui`, `controller` or `storage`
  (`tests/test_architecture.py:16`).
- `ui/` must not call file-mutating APIs (`os.rename`, `Path.unlink`, `shutil.copy2`, …); the
  guard is an AST check, so a mention in a comment cannot trigger it
  (`tests/test_architecture.py:19-50`).
- The UI reaches functionality only through `controller.WorkflowService`; the run itself happens
  on a `QThread` wrapper (`ui/workers.py:1-45`).

Dependency direction that the code actually has: `ui → controller → (engine, storage)`,
`controller → ai, integrations, recorder`, `engine → engine.resolve` only,
`storage → engine.errors` and `engine.workflow` types, `integrations → engine` types.

## 4. The seven pages

`ui/shell.py:217-223` adds, in order: Home, My automations, Activity, Settings, Review/details,
Create automation, Editor. Navigation is a painted sidebar (`ui/components/sidebar_item.py`) and a
`QStackedWidget` workspace.

| Page | File | What it does |
| --- | --- | --- |
| Home | `ui/pages/home.py` | Hero, counts, recent runs, launch actions |
| My automations | `ui/pages/my_automations.py` | Rows per saved workflow, run/stop, desktop approval panel, delete |
| Activity | `ui/pages/activity.py` | Read-only feed of persisted runs with delete/clear |
| Settings | `ui/pages/settings.py` | Authorized folder card, acceptance-checker card (`ui/components/verifier_panel.py`) |
| Review | `ui/pages/review.py`, `ui/review_view.py` | Review a proposed automation or an agent diff |
| Create automation | `ui/pages/create_automation.py` | Describe a task, or start/stop a recording |
| Editor | `ui/pages/editor.py`, `ui/editor/*` | Visual linear-automation editor (canvas, inspector, pure layout) |

## 5. Data flows

### 5.1 Describe → run → verify → history (the main loop)

1. A page asks the controller for saved workflows (`WorkflowService.list_saved`,
   `controller/service.py:1003`). Files are JSON in `<app_data>/workflows/*.json`
   (`controller/service.py:228-240`).
2. `WorkflowService.load` → `storage.workflows.load_workflow` validates the document
   (`controller/service.py:1003-1015`, `storage/workflows.py:303`).
3. Running is dispatched through `ui/workers.py` (`WorkflowWorker`) onto a `QThread`
   (`ui/pages/my_automations.py:574`).
4. If any step mutates the desktop, the approval gate must produce a `DesktopApproval` first
   (`engine/desktop.py:36-51`); `run_desktop_approved` refuses any other object
   (`controller/service.py:435-460`).
5. The gate validates against `DESKTOP_EXECUTION_POLICY` (`engine/desktop.py:29-34`), then
   `ReplayExecutor.execute` re-applies the same policy at execution time
   (`engine/replay.py:132-180`).

   Non-mutating shell runs take a different route: `WorkflowWorker` calls `run_workflow` when there
   is no approval and `replay=False` (`ui/workers.py:161-182`), which invokes `WorkflowRunner`
   directly (`controller/service.py:315`). Validation and per-kind target rules still apply there,
   but the `ReplayPolicy` allowlist does not.
6. `WorkflowRunner.run` iterates the steps, applies retries/timeouts, honours cancellation, and
   produces an immutable `WorkflowRun` of `StepResult`s (`engine/workflow.py:1065-1200`).
7. Step kinds that touch the OS are delegated through protocols (`DesktopActions`,
   `BrowserActions`, `WindowInspector`, `UIElementInspector`, `engine/workflow.py:394-447`) and
   implemented in `integrations/`.
8. `ExecutionHistory.record` inserts the run and its step results in one transaction
   (`storage/history.py:71-104`); the database file is `<app_data>/once.db`
   (`controller/service.py:228-240`).
9. Activity reads them back newest-first (`controller/service.py:1033`,
   `ui/pages/activity.py:235`) and formats outcome text in `ui/components/formatting.py`.

### 5.2 Record → draft → review → approve → save

1. `RecordingService` owns sessions and writes JSON recordings through `RecordingStore`
   (`controller/recording.py`, `recorder/storage.py:16`).
2. Events are redacted at capture/persist time: password elements lose text and key
   (`recorder/redaction.py:9-18`).
3. `recorder/drafts.py:34` (`build_raw_draft`) turns a recording into raw, non-runnable actions.
4. The draft becomes a `ProviderDraft`; a provider (deterministic fake, or the opt-in Gemini or
   Anthropic analysis path) may answer with a question or a workflow draft (`ai/models.py`,
   `ai/provider.py:61`, `ai/analyze_recording.py:70-180`, `ai/gemini.py:20`).
5. `preview_proposal` validates the workflow and renders steps *without running anything*
   (`ai/approval.py:34-49`).
6. `approve_proposal` returns the only type `save_approved` / `run_approved` accept
   (`ai/approval.py:51-60`, `controller/service.py:347-400`).
7. `save_approved` refuses a workflow whose steps are all observation-only, then writes JSON and
   registers launch approvals for existing executables (`controller/service.py:347-370`).

### 5.3 Acceptance verification → evidence bundle

1. Cases are loaded from strict JSON with bounded counts (`engine/acceptance.py:1-30`,
   `load_acceptance_cases`).
2. `AllowlistedCommand` is an exact argv template that must contain exactly one `{input}` and at
   most one `{checkout}` (`engine/verifier.py:25-45`).
3. `AcceptanceVerifier` runs it with `shell=False`, a timeout, and tails capped at 2,000 characters
   (`engine/verifier.py:237`, `:13`).
4. Output is redacted for emails and secret-shaped `key=value` pairs before it is stored
   (`engine/verifier.py:340-355`).
5. The `EvidenceBundle` is persisted (`storage/history.py` `record_verification`) and can be
   written to disk for an agent (`controller/service.py:1135-1144`).

### 5.4 Coding agent → diff review → pre-merge verification → apply

1. `request_agent_fix` runs one fixed argv with the `{evidence}` placeholder and shell disabled
   (`controller/service.py:818-835`, `integrations/coding_agent.py:40-60`).
2. The agent works on its own branch; the repository object records base branch and commit
   (`integrations/coding_agent.py:75-160`).
3. The diff becomes a bounded `ChangeReview` (100,000 chars, 500 files —
   `engine/agent_change.py:10-12`).
4. Pre-merge verification checks out the exact commit into a disposable git worktree and runs the
   allowlisted checker there (`controller/service.py:572-665`).
5. `approval_blockers` refuses approval without a passed, non-cancelled pre-merge record and a
   still-matching branch tip (`controller/service.py:732-800`).
6. `apply_agent_change` performs `git merge --ff-only` only for a recorded approval
   (`controller/service.py:872-905`, `integrations/coding_agent.py:150`). No push exists anywhere in
   the codebase (verified by grep for `push`).

### 5.5 Smart replay (implemented, default-off)

`engine/resolve` scores candidate elements against recorded clues and returns one of
`RESOLVED / ASK_USER / STOP` (`engine/resolve/policy.py`). `SmartReplay` bridges that to a UI
adapter (`engine/smart_replay.py`), consulted only when enabled and the step carries a descriptor.
The switch is `ONCE_SMART_REPLAY=1` or the persisted `smart-replay.json` toggled from Settings;
`controller/service.py:smart_replay_enabled` resolves it and `_active_smart_replay` hands the
provider to the run, so the shipped path does use it once a person enables it. The default is off,
and `docs/known_limits.md` records what is still unproven.

## 6. Component diagram

```mermaid
graph TD
    subgraph Entry
        APP[app.py<br/>build_window / main]
    end

    subgraph UI["ui/ (PySide6 only)"]
        SHELL[shell.py<br/>sidebar + workspace]
        PAGES[pages/<br/>home, my_automations, activity,<br/>settings, review, create, editor]
        COMP[components/<br/>dialog, banner, approval_panel,<br/>scroll_page, hero, ...]
        WORK[workers.py<br/>QThread wrappers]
    end

    subgraph CTRL["controller/ (Qt-free)"]
        SVC[service.py<br/>WorkflowService]
        EDIT[editor.py]
        REC[recording.py]
        EVT[run_events.py]
        APPR[approvals.py]
    end

    subgraph ENG["engine/ (Qt-free, stdlib)"]
        WF[workflow.py<br/>model + validate + runner]
        REP[replay.py<br/>policy + executor]
        GATE[desktop.py / agent_change.py<br/>approval gates]
        RES[resolve/ + smart_replay.py<br/>target resolution]
        VER[verifier.py + acceptance.py]
        LOOP[loop.py<br/>bounded fix loop]
        MODELS[models.py<br/>file-management types - unused]
    end

    subgraph STOR["storage/ (sqlite3 + JSON)"]
        DB[(once.db<br/>history, layouts,<br/>approvals, proposals)]
        WFJ[[workflows/*.json]]
    end

    subgraph INT["integrations/ + recorder/ + ai/"]
        DESK[windows_desktop.py<br/>pywinauto]
        BROWSER[chrome_devtools.py<br/>CDP over localhost]
        AGENT[coding_agent.py<br/>git]
        RECINT[recorder.py<br/>pynput, mss, UIA]
        AIP[ai/provider.py<br/>fake or opt-in cloud]
    end

    APP --> SHELL
    SHELL --> PAGES
    PAGES --> COMP
    PAGES --> WORK
    WORK --> SVC
    SVC --> WF
    SVC --> REP
    SVC --> GATE
    SVC --> VER
    SVC --> LOOP
    SVC --> REC
    SVC --> AIP
    REP --> WF
    WF --> DESK
    WF --> BROWSER
    WF --> RES
    SVC --> AGENT
    RECINT --> REC
    SVC --> DB
    SVC --> WFJ
    DB --> PAGES
    WFJ --> PAGES
    MODELS -.-> SCANNER[scanner.py / filters.py<br/>only used by tests]
```

## 7. Persistence

### 7.1 SQLite (`<app_data>/once.db`)

Connection is opened through a percent-encoded `file:` URI with `foreign_keys=ON`
(`storage/database.py:203-221`). Migrations are an ordered tuple; a database from a *newer* app is
refused untouched, and an existing non-empty database is copied to
`once.db.v<version>.bak` before any migration (`storage/database.py:152-201`).

Tables created by migration 1 (`storage/database.py:15-121`):

| Table | Holds |
| --- | --- |
| `workflow_runs`, `workflow_step_results` | One row per run; one row per step with `evidence` JSON |
| `acceptance_runs`, `acceptance_case_results` | Verification runs and per-case tails/fields |
| `agent_proposals`, `agent_decisions` | Proposed diffs and human approve/reject |
| `proposal_verifications` | PRE_MERGE / POST_MERGE verification linked to a run |
| `worktree_checkouts` | Worktree lifecycle for stale-worktree recovery |
| `loop_runs`, `loop_decisions` | Bounded fix-loop attempts and decisions |
| `workflow_layouts` | Editor positions/notes, kept out of the workflow definition |
| `approved_applications` | Executable identity + SHA-256 the user approved once |

`storage/app_registry.py` (`SqliteApplicationRegistry`) is the second connection to the same file.

### 7.2 Files

- `workflows/*.json` — versioned workflow documents, strict key allowlist per schema version
  (`storage/workflows.py:63-71`), written atomically (`engine/fs.py:9-25`).
- `recordings/` — JSON recordings plus sampled screenshots, deletable from the UI
  (`recorder/storage.py:16`).
- `logs/once.log` — rotating file handler; file contents are never logged (`app.py:60-75`).

## 8. External processes and OS surfaces

| Surface | Used by | Mechanism |
| --- | --- | --- |
| Windows UI Automation | `integrations/windows_automation.py`, `windows_desktop.py`, `uia_adapter.py` | `pywinauto` |
| Keyboard/mouse capture | `integrations/recorder.py` | `pynput` |
| Screen sampling | `integrations/recorder.py` | `mss` |
| Global kill switch | `integrations/kill_switch.py:67` | `pywin32` + hotkey |
| Chrome | `integrations/chrome_devtools.py`, `devtools_ws.py` | CDP over `127.0.0.1`; hand-written RFC 6455 client |
| git | `integrations/coding_agent.py:69-160` | exact argv, `shell=False` |
| Verification commands | `engine/verifier.py:237` | exact argv, `shell=False`, bounded timeout |
| Coding agent | `integrations/coding_agent.py:321` | user-configured argv with one `{evidence}` argument |

## 9. Network surface

Two categories, both explicit and opt-in:

- **Cloud analysis** — fixed HTTPS endpoints in `ai/analyze_recording.py:158-180` (Gemini or
  Anthropic) and `ai/gemini.py:57` (Gemini). The call is made only when a provider key is
  configured; the request carries the redacted draft, not screenshots or raw keystrokes
  (`ai/analyze_recording.py:1-10`).
- **Loopback Chrome DevTools** — `integrations/chrome_devtools.py:108` and `devtools_ws.py:45`
  connect to `127.0.0.1` on the Chrome instance Once launched.

No other module imports `urllib`, `http.client` or `socket` (grep over `ai/`, `integrations/`,
`engine/`, `controller/`, `storage/`, `ui/`, `app.py`).

## 10. Tests as an architectural constraint

`tests/test_architecture.py` enforces the layering above; `tests/test_ci.py` and
`scripts/verify.ps1` enforce the verification gate; several doc-contract tests
(`tests/test_team_plan_docs.py`, `test_docs_index.py`, `test_governance_docs.py`, `test_docs_truth.py`)
constrain the documentation itself. The per-area coverage list is in `CURRENT_SCOPE.md` §5.

## 11. Where `docs/` and the code disagree

These are observations, not recommendations.

1. **File-management engine absent.** `docs/CONTEXT.md:25` lists "planner, executor, recovery" in
   `engine/`. There is no `engine/planner.py`, `executor.py`, `validator.py`, `approval.py`,
   `recovery.py`, `groups.py`, `rules.py`, `inference.py`, `windows_names.py` or `planner.py`.
   `engine/models.py` defines `Plan`, `ApprovedPlan`, `RunReport`, `Operation` and `OperationType`;
   none of them is referenced by any non-test module (grep: 0 references to `ApprovedPlan`,
   `RunReport`, `approve_plan` outside `engine/models.py`). `engine/scanner.py` and
   `engine/filters.py` are imported only by `tests/test_scanner.py`.
2. **`send2trash` is declared but unused.** It is pinned in `requirements.txt:2`; no module imports
   it (grep finds only a string inside `tests/test_check_pr_guards.py`).
3. **`docs/STATE.md:28` already says file management is "Archived / historical"**, which matches
   the code; `docs/CONTEXT.md` is the stale one.
4. **`docs/STATE.md` now records smart replay as implemented behind a default-off switch**, which
   matches §5.5. An earlier STATE revision said it was not wired, and this section used to agree;
   the controller switch (`controller/service.py:smart_replay_enabled`) is what changed.
5. **Unreachable duplicate code** in `engine/workflow.py`: the `postcondition` rejection constructs
   the same error twice (`:1014-1023`, the second `raise` can never run), and
   `step_ids.add(step.step_id)` appears twice (`:1062-1063`). This is dead code, not a live defect.
6. **`tests/test_safety_invariants.py:10-40`** calls itself "best-effort": the S1 test exercises
   `list_saved()`, not a planner, because there is no planner to exercise.
