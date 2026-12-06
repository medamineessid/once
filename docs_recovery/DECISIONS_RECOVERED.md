# Once — Design Decisions Recovered From the Code

Every entry names the decision as it appears in code, cites where it lives, lists the alternatives
that were technically available at that point, and gives a reason **only** where one is written down
in a docstring, comment, `docs/`, or `README.md`. Where nothing is written down, the entry says
`reason not documented: ask the author`.

Reasons quoted from `docs/decisions.md` are the author's own words; that file is an append-only
decision log (`docs/decisions.md:1-4`). Reasons marked *code comment* come from a module or function
docstring.

Repository state: commit `adb385c`, 2026-11-27.

---

## 1. Workflows are declarative, immutable data — not scripts

**Choice.** A workflow is a frozen dataclass of frozen steps with a closed set of step kinds. There
is no field that can hold code, a shell command or a path to a script; unknown kinds fail validation.

**Evidence.** `engine/workflow.py:28-51` (`StepKind` is a `StrEnum` with 19 members, `REPORT` … `WAIT_PAGE`);
`engine/workflow.py:185-235` (`@dataclass(frozen=True)` on `WorkflowStep` and `Workflow`);
`engine/workflow.py:19-25` (`MAX_WORKFLOW_STEPS = 100` and the bounded text lengths);
`storage/workflows.py:63-71` (per-schema-version allowlist of step keys).

**Alternatives that were available.** A Python DSL or "record and replay a script"; a free-form JSON
blob accepted as-is; a plugin step registry that could grow without validator changes.

**Reason (documented).** `docs/decisions.md:6-20`: workflow orchestration is the primary product, and
the first milestone "uses immutable declarative `REPORT` and `FAIL` steps. They exercise real
orchestration state and error propagation without pretending to control an external application."
`README.md:1-5` states the same rule for the shipped product: "it never lets a model decide what to
click".

---

## 2. Two independent encodings of "what should happen" are normalised at construction

**Choice.** `postcondition` (schema 1–3 spelling) and `expected` (schema 4 spelling) are kept in
sync inside `WorkflowStep.__post_init__`, and an undeclared safety class is derived from the step
kind (read-only kinds are `READ_ONLY`, everything else `DESTRUCTIVE`).

**Evidence.** `engine/workflow.py:201-232`; read-only set at `engine/workflow.py:167-182`.

**Alternatives.** Migrating every stored file to the new field on load; keeping only one field and
breaking old files; refusing old files.

**Reason (code comment).** The docstring says the normalisation exists so that "a workflow loaded
from an old file and a workflow built from a new one compare equal", and so an undeclared safety
class cannot silently default to "safe".

---

## 3. Execution is a deterministic step loop with terminal outcomes, not a task graph

**Choice.** Steps run in tuple order. A non-continuing status stops the run and the remaining steps
are recorded as `SKIPPED` with a reason. Cancellation is checked before each step and marks the rest
`SKIPPED`. Retries are bounded per step.

**Evidence.** `engine/workflow.py:1065-1200` (`run`), retry loop at `engine/workflow.py:1150+`;
statuses at `engine/workflow.py:58-71`; continuing set at `engine/workflow.py:73-83`; cancellation
branch at `engine/workflow.py:1097-1110`.

**Alternatives.** A DAG scheduler with parallel branches; re-running from the failed step only;
continuing past failures by default.

**Reason (code comment, partial).** The skipped-step comment explains only the cancellation probe
(`engine/workflow.py:1123-1135`). There is no written reason for choosing a linear loop over a DAG:
**reason not documented: ask the author.**

---

## 4. A finished run distinguishes "performed" from "observed"

**Choice.** `REPORT` steps and read-only inspections do not get to call a run a success. A run with
nothing performed ends `OBSERVATION_ONLY`; a mixed run ends `PARTIALLY_PERFORMED`; failures win over
both.

**Evidence.** `engine/workflow.py:83-95` (status names and their docstrings), decision function
`_final_status` at `engine/workflow.py:277-295`; performed set at `engine/workflow.py:78-82`;
UI wording in `ui/components/formatting.py`.

**Alternatives.** Report `SUCCEEDED` for any run with no failures; treat observations as ordinary
successes.

**Reason (code comment).** `_final_status` docstring: "a run that performed nothing is honest about
it instead of claiming success", referencing `docs/contracts/run-outcomes.md`.

---

## 5. Validation happens before anything runs, in the engine, with plain-language messages

**Choice.** `WorkflowRunner.validate` is called by the runner, by both gates, by the replay executor
and by the storage loader. It checks identity, duplicates, limits, numeric bounds, absolute paths and
per-kind target fields, and raises `WorkflowValidationError` with a sentence naming the step.

**Evidence.** `engine/workflow.py:948-1063` (`WorkflowRunner.validate`), per-kind checks
`engine/workflow.py:449-945`; called from `engine/replay.py:101-115` (`ReplayExecutor.validate`) and
`ai/approval.py:34-40`; error type `engine/errors.py:11-13`.

**Alternatives.** A JSON-Schema file plus a schema library; validating only in the UI; validating at
write time only.

**Reason (documented).** `AGENTS.md` TECH STACK: "Workflows: JSON validated by hand-written validator
(stdlib), no extra dependency." `docs/decisions.md:250-268` adds why validation is repeated at each
boundary: the reviewed text, the approved decision and the applied content "must be the same content".

---

## 6. Approval is a type, not a boolean

**Choice.** Three separate gate functions return three distinct frozen types, and the execution
methods accept nothing else:
`approve_desktop_workflow → DesktopApproval` (`engine/desktop.py:36-51`, consumed at
`controller/service.py:447-460`), `approve_proposal → ApprovedProposal` (`ai/approval.py:27-60`,
consumed at `controller/service.py:347-356`), `approve_change → ApprovedChange`
(`engine/agent_change.py:64`, consumed at `controller/service.py:874-885`).

**Evidence.** The `isinstance` refusals at `controller/service.py:456`, `:349`, `:875`; the docstrings
at `engine/desktop.py:1-8` and `ai/approval.py:1` ("Explicit review and approval gate").

**Alternatives.** An `approved: bool` argument; a dialog that sets a flag on the service; trusting the
caller to have shown the preview.

**Reason (code comment).** `engine/desktop.py:1-8`: the gate "reuses the same policy allowlist that
the executor applies at runtime, so approval and execution cannot disagree about which step kinds are
permitted, and no other code path can construct the approval type."

---

## 7. Permission is an allowlist evaluated twice: at approval and again at execution

**Choice.** `ReplayPolicy` holds an `allowed_kinds` frozenset and `max_steps`. Two policies exist:
read-only (`engine/replay.py:28-45`) and desktop interaction (`engine/replay.py:69-87`), plus a
desktop *execution* policy that also permits non-executing `REPORT` steps
(`engine/desktop.py:29-34`). `ReplayExecutor.validate` re-checks the allowlist at run time.

**Evidence.** `engine/replay.py:94-180`; mutating kinds enumerated separately at
`engine/replay.py:47-60`.

**Alternatives.** A single global allowlist; checking only at approval; checking only at execution.

**Reason (code comment).** `engine/desktop.py:1-8` (approval and execution cannot disagree),
`engine/replay.py:47-50` ("require an explicit, recorded approval of the exact workflow before they
may run").

---

## 8. Local SQLite is the history store, with ordered migrations, a pre-upgrade backup and a refusal for newer databases

**Choice.** One file, `<app_data>/once.db`, opened through a percent-encoded `file:` URI with foreign
keys on. Migrations are a tuple applied in order under `BEGIN IMMEDIATE`; a copy is written beside the
database before any migration; a database stamped newer than the app is refused untouched.

**Evidence.** `storage/database.py:15-121` (schema), `:152-163` (backup), `:165-201` (refusal and
transaction), `:203-221` (connection); `PRAGMA user_version` is read and written inside `:165-201`.

**Alternatives.** JSON files per run; an ORM plus Alembic; no migrations (delete and recreate).

**Reason (code comment + docs).** Docstrings state the safety intent: "Once could not back up its
history database before upgrading it. Nothing was changed." (`storage/database.py:152-163`) and "a
database from a newer app version is refused without modification" (`storage/database.py:165-201`). `AGENTS.md` TECH
STACK preselects SQLite via stdlib `sqlite3`. There is no written comparison against an ORM:
**reason for that specific choice not documented: ask the author.**

---

## 9. Workflow definitions live in versioned JSON files, separate from run history

**Choice.** A workflow is `<app_data>/workflows/<workflow_id>.json`, carrying a `schema_version`,
written atomically through a temp file plus `replace`. Editor positions/notes are *not* in the file;
they live in the `workflow_layouts` SQLite table.

**Evidence.** `storage/workflows.py:57-130` (conversion and key allowlist), `:292-320`
(`save_workflow`/`load_workflow`); atomic write `engine/fs.py:9-25`; separate layout table
`storage/database.py:108-111` and `storage/layouts.py:1`.

**Alternatives.** Workflows in SQLite rows; layout embedded in the workflow file; a single combined
document per automation.

**Reason (code comment).** `controller/service.py:365-380` (`save_layout`): "Persist editor metadata
without adding it to the workflow definition." The reason for JSON-over-SQLite for definitions
themselves is **not documented: ask the author.**

---

## 10. Evidence is bounded and redacted before it is stored or handed to an agent

**Choice.** Command output is kept as tails of 2,000 characters, emails and secret-shaped
`key=value` pairs are replaced before storage, and diffs are capped at 100,000 characters / 500 files.
Cases and fields per case are capped at 100.

**Evidence.** `engine/verifier.py:13-17`, `:337-355` (redaction regexes), `:81-125` (bundle
serialisation); `engine/acceptance.py:13-15`; `engine/agent_change.py:10-12`.

**Alternatives.** Storing full stdout; trusting the caller to redact; storing the diff without a cap.

**Reason (documented).** `AGENTS.md` invariant O5 and D13 ("Evidence bundles contain bounded output
tails and redacted data; they never contain credentials, secrets, or unrestricted raw process output").
The specific 2,000-character tail is **not documented: ask the author.**

---

## 11. The coding agent is an argv template with no shell, its own branch, and no push

**Choice.** The agent is invoked as an exact argv containing exactly one `{evidence}` argument, with
`shell=False` and a timeout of at most 600 s. Once creates a unique `once/agent/...` branch, refuses a
dirty repository, returns to the original branch after capture, and applies a change only with
`git merge --ff-only`. There is no push, rebase or merge-commit path in the code.

**Evidence.** `integrations/coding_agent.py:40-66` (`AgentCommand`), `:69-160` (`GitRepository`,
`fast_forward` at `:150`); `controller/service.py:872-905` (apply checks).

**Alternatives.** Letting the agent commit directly to the working branch; `git push` after approval;
piping a prompt to a shell.

**Reason (documented, quoted).** `docs/decisions.md:210-224`: "The agent command is an
exactly-configured argv template with one {evidence} placeholder, no shell, timeout <= 600 s … there
is no push, rebase, or merge-commit code path at all." Stated reason there: "deterministic,
fail-closed behavior; proposals are untrusted data; every proposal, approval, and rejection is
persisted (O7)."

---

## 12. Pre-merge verification runs in a disposable git worktree, and approval requires its record

**Choice.** Before a human may approve, the allowlisted checker runs against the exact proposal commit
checked out as a detached worktree; the worktree is bound through a `{checkout}` argv placeholder.
`approval_blockers` refuses approval without a passing, non-cancelled `PRE_MERGE` record whose commit
is still the branch tip.

**Evidence.** `controller/service.py:572-665` (`verify_proposal_pre_merge`), `:732-800`
(`approval_blockers`); recording at `storage/history.py` `record_proposal_verification`; table
`proposal_verifications` in `storage/database.py:89-100`.

**Alternatives.** Verifying after the merge only; verifying the working tree; trusting the agent's own
test output.

**Reason (documented, quoted).** `docs/decisions.md:227-248`: "approval is now grounded in persisted
evidence of the exact reviewed commit without ever touching the main checkout". It also records the
gap it closes: an earlier decision left "verification reruns happen after the approved merge, not
before".

---

## 13. Smart replay is off unless an environment variable says otherwise, and it never guesses

**Choice.** `SmartReplay` is consulted only when `ONCE_SMART_REPLAY=1` *and* the step carries a
descriptor. The resolver scores recorded clues, then returns exactly one of `RESOLVED`, `ASK_USER` or
`STOP`. A destructive step is never auto-chosen, even with a perfect score; an unattended run stops
instead of asking; waits are bounded polls that check cancellation.

**Evidence.** `engine/smart_replay.py:49` (`SMART_REPLAY_ENV`), `:89-101`
(`options_from_environment`, default off), `:121` (`SmartReplay`); decision table
`engine/resolve/policy.py:71-165`, thresholds in `engine/resolve/models.py` (`MIN_CONFIDENCE`,
`CLEAR_GAP`).

**Alternatives.** On by default behind a fallback; positional/coordinate replay; best-effort guessing
with a confidence score.

**Reason (code comment + docs).** `engine/smart_replay.py:1-10`: "with the flag off every workflow runs
through exactly the code path it ran through before", plus the three safety rules; the rules are
attributed there to `docs/SMART_REPLAY.md` §6, §10, §11. `engine/resolve/policy.py:1-10` adds: "the
only input that can produce `RESOLVED` is a reversible-or-read-only step with a single clear winner."

---

## 14. Recording keeps an event log as the source of truth and removes password material at capture

**Choice.** A recording is a list of typed events plus optional screenshots; password elements lose
their text and key before persistence; recordings and drafts can be deleted from the UI.

**Evidence.** `recorder/models.py:1` (`RecordedEventKind`, `UIElementInfo`, `RecordedEvent`,
`Recording`), `recorder/redaction.py:9-18`, `recorder/storage.py:16-120` (`save`, `delete`),
`recorder/drafts.py:34`.

**Alternatives.** Storing video as the primary artifact; scrubbing only at export time; storing raw
keystrokes.

**Reason (documented).** `docs/decisions.md:23-46`: "The first recorder milestone stores an event log
plus user-selectable screenshots/keyframes. Continuous video is optional, not required for the
event-log source of truth."

---

## 15. Cloud AI is optional, provider-independent, and tested with a deterministic fake

**Choice.** `AnalysisProvider` is a protocol; `FakeAnalysisProvider` replays configured responses and
refuses unbounded interviews; cloud analysis is a separate opt-in path for Gemini or Anthropic.
Credentials are read from Windows Credential Manager first, then environment variables, and are sent
in a provider-specific header (`x-goog-api-key` for Gemini, `x-api-key` for Anthropic) rather than
the URL.

**Evidence.** `ai/provider.py:1-80`, `ai/analyze_recording.py:70-180` (fixed endpoints at `:158-180`),
`ai/gemini.py:20-60` (header at `:53`), `ai/credentials.py:25-70`, `ai/interview.py:23` (turn limit
enforcement).

**Alternatives.** A vendor SDK; keys in `settings.json`; a single hard-coded provider.

**Reason (documented).** `docs/decisions.md:23-46` (provider independence, fake provider for
determinism, Credential Manager normal path) and `docs/decisions.md:70-84`: "Send the key only in the
`x-goog-api-key` header, never in the URL query string … URLs can be copied into logs, browser history,
proxies, or error reports."

---

## 16. A browser launched by Once is owned by the run that launched it

**Choice.** Every approved desktop run closes the browser sessions it holds in a `finally` block; an
`atexit` hook covers normal process exit; a documented `keep_browsers_after_run=True` exception exists
for a launch-only run whose DevTools port a later run consumes.

**Evidence.** `controller/service.py:435-506`, `:196-210` (`close_browser_sessions`, registered with
`atexit` at `:196`), `integrations/chrome_devtools.py:128-160` and `:729` (`shutdown`).

**Alternatives.** Leave Chrome running until the app exits; kill by image name; require the user to
close it.

**Reason (documented, quoted).** `docs/decisions.md:368-399`: "the approval gate is per workflow, so no
browser should outlive its approved run by default"; the same entry states the known gap that a hard
crash leaves an orphaned profile.

---

## 17. The UI cannot mutate the file system, and the engine cannot import Qt

**Choice.** `ui/` calls only `controller.WorkflowService`; a static AST test fails if `ui/` calls
`os.rename`, `Path.unlink`, `shutil.copy2` and similar; another test fails if `engine/` imports
`PySide6`, `ui`, `controller` or `storage`.

**Evidence.** `tests/test_architecture.py:9-60`; enforcement of the direction in `ui/workers.py`
(thread wrappers around service calls) and `controller/service.py:1` ("Qt-free services").

**Alternatives.** Allowing the UI to call engine functions directly; a single-tier application.

**Reason (documented).** `AGENTS.md` SAFETY INVARIANTS S8 and S9 state the rule and require a test for
it. The reason given there is layering enforcement; nothing in the code explains why this specific
split over an MVVM presenter: **reason for that granularity not documented: ask the author.**

---

## 18. The fix loop is bounded by policy, and every decision is persisted

**Choice.** `LoopPolicy` carries maximum attempts, wall-time and stop-on-no-progress limits; each
attempt's decision code and reason are stored in `loop_decisions`.

**Evidence.** `engine/loop.py:71` (`LoopPolicy`), `:1` (module docstring "Bounded diagnose-fix-test
loop"); `storage/database.py:74-86` (`loop_runs`, `loop_decisions`); controller entry
`controller/service.py:789-815` (`run_supervised_loop`).

**Alternatives.** Loop until green; let the UI hold the attempt count.

**Reason (documented).** `AGENTS.md` invariant O4 (mandatory maximum iterations, maximum wall time,
stop-on-no-progress) and O7 (every run, decision and approval persisted). The chosen numbers are
**not documented: ask the author.**

---

## 19. The shell window is the default, with the older window kept as an escape hatch

**Choice.** `app.py` builds `ui/shell.py:MainWindow` unless `--classic` is passed, in which case it
builds `ui/main_window.py:MainWindow`.

**Evidence.** `app.py:38` (`CLASSIC_FLAG`), `app.py:153-156` and the comment there.

**Alternatives.** Delete the old window; keep only the classic window.

**Reason (documented in a comment).** `app.py:153-155`: "Default to the redesigned shell (Slice 8
CHECKPOINT 2 lifted by explicit user request on 2026-11-02); the legacy window remains reachable
explicitly via `--classic` for one release cycle."

---

## 20. The file-management model is retained but has no implementation path

**Choice.** `engine/models.py` still defines `OperationType`, `Fingerprint`, `FileEntry`, `Issue`,
`Operation`, `Plan`, `ApprovedPlan`, `RunReport` and the `IssueCode`/`OpStatus`/`RunStatus` enums. No
non-test module imports `Plan`, `ApprovedPlan`, `RunReport` or `approve_plan`. `engine/scanner.py` and
`engine/filters.py` are imported only by `tests/test_scanner.py`.

**Evidence.** `engine/models.py:1-170`; grep results for `ApprovedPlan`, `RunReport`, `approve_plan`:
zero references outside `engine/models.py`; `tests/test_scanner.py:9-10`.

**Alternatives.** Delete the unused domain model; implement the planner next.

**Reason (documented).** `docs/decisions.md:6-20`: file scanning/planning/execution/recovery is
"retain[ed] … as one later integration", to preserve "verified prior work". `docs/STATE.md:28` records
the current state as "Archived / historical … not built in this line".

---

## Decisions with no written reason at all

These are real, load-bearing choices for which nothing in code, docs, README or tests explains *why*:

| Decision | Evidence | Reason |
| --- | --- | --- |
| Linear step loop instead of a DAG | `engine/workflow.py:1065` | reason not documented: ask the author |
| JSON files for definitions, SQLite for history | `storage/workflows.py`, `storage/database.py` | reason not documented: ask the author |
| 2,000-character evidence tail | `engine/verifier.py:13` | reason not documented: ask the author |
| Exact loop limits (attempts/time) | `engine/loop.py:71` | reason not documented: ask the author |
| `QThread` + cancel flag instead of `QRunnable`/process isolation | `ui/workers.py:1-45` | reason not documented: ask the author |
| Hand-rolled WebSocket client instead of a library | `integrations/devtools_ws.py:1-12` | reason not documented: ask the author (the docstring states the *scope*: "no compression, no server-initiated requests, no browser URLs", not why) |
