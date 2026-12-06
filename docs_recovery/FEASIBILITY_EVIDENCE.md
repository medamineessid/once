# Feasibility evidence — what was run, what it proves, what is missing

Read-only evidence for commit `adb385c438307a725b7072cbbbf95a32e7b21847` (2026-11-26), gathered on
2026-11-27. No tracked file was changed. Artifacts are in the untracked `docs_recovery/` folder or
outside the repository.

This document separates five questions: **technical**, **economic**, **operational**, **schedule**,
and **security** feasibility. For each, it lists evidence that exists and evidence that does not.
Where I could not check something, it says **cannot confirm** rather than inferring a result.

## 0. Bottom line

- **Technical:** the application runs on this Windows 11 x64 machine; 1,012 tests pass; two
  real-desktop scripted flows pass; a frozen one-folder build launches and renders. The unproven
  join is GUI + real desktop in one run.
- **Economic:** no pricing, market, user-research, or cost data exists in the repository. Dependency
  and build facts exist; demand and unit economics **cannot be confirmed**.
- **Operational:** a local single-user app works; there is no installer, signature, crash reporting,
  or completed human real-desktop checklist. Multi-machine support **cannot be confirmed**.
- **Schedule:** `docs/PLAN.md` contains a three-week plan and a status table, but no velocity or
  effort data. Many tasks are `NOT STARTED`; the plan's PyInstaller spike is marked `NOT STARTED`
  even though my build succeeded. A delivery date **cannot be confirmed**.
- **Security:** approval gates, allowlists, redaction, and no-push rules are implemented and tested;
  a policy bypass exists in `ui/workers.py:161-182` but is currently non-mutating. There is no threat
  model, penetration test, dependency scan, SBOM, or code signing. Those **cannot be confirmed**.

## 1. Commands and exact results

### 1.1 Full test suite

Command, from the repository root:

```text
PYTHONDONTWRITEBYTECODE=1 ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider \
  --basetemp="C:/Users/DELL/AppData/Local/Temp/once_pytest_recovery_1795780482"
```

Exact tail (`docs_recovery/pytest_full.log`):

```text
SKIPPED [1] tests\test_app_starts.py:91: needs a real desktop: set ONCE_REAL_DESKTOP=1 to run the Notepad end-to-end test
SKIPPED [1] tests\test_scanner.py:54: symbolic links are not available on this machine
SKIPPED [1] tests\test_uia_adapter.py:548: needs a real desktop: set ONCE_REAL_DESKTOP=1 to run against a live window
SKIPPED [1] tests\test_workflow.py:159: symbolic links are not available on this machine
1012 passed, 4 skipped in 192.73s (0:03:12)
PYTEST_EXIT=0
```

Interpretation: the suite is green on this machine. The four skips are not passes:
two real-desktop gates and two symlink tests. **Coverage was not measured**; no `pytest --cov` run
was made, so no percentage is claimed.

### 1.2 Real-desktop Notepad record → approve → run

Command, from `docs_recovery/`:

```text
PYTHONDONTWRITEBYTECODE=1 LOCALAPPDATA='C:\Users\DELL\AppData\Local' \
  ../.venv/Scripts/python.exe ../scripts/prove_notepad_flow.py
```

Exact tail (`docs_recovery/notepad_proof.log`):

```text
  SUCCEEDED  The text was entered and confirmed by reading the control.
             chars=9
             readback_confirmed=true
             input_method=value_pattern
  SUCCEEDED  The shortcut was sent to the identified window only.
             keys=ctrl+z
             untargeted_injection=false
  SUCCEEDED  The application windows were closed.
             process_id=74492
             windows_closed=2
             exited=true
  new Notepad windows left behind: 0
Notepad processes after: 4
  ...
wrote shots\after\notepad-flow.json
RESULT: PASS
```

Artifact `docs_recovery/shots/after/notepad-flow.json` records two runs, both `SUCCEEDED`, with
`leftover_windows: 0`; the four pre-existing Notepad PIDs are unchanged, and the pre-existing
`ai_engineering_log.md – Bloc-notes` window is listed but not closed.

Interpretation: the controller/engine path can record, approve, launch, type, send a shortcut, and
close on this real Windows desktop. **This is a script, not the Qt GUI.** It does not prove that the
default shell's buttons compose with the real-desktop adapter.

### 1.3 Real-desktop Character Map record → approve → run

Command, from `docs_recovery/`:

```text
PYTHONDONTWRITEBYTECODE=1 ../.venv/Scripts/python.exe ../scripts/prove_core_flow.py
```

Result: exit 0; two runs `SUCCEEDED`; each run reports `our_window_remains: false`. Artifact
`docs_recovery/shots/after/core-flow.json`.

Interpretation: a second safe Windows accessory follows the same path. It is still one machine,
one OS build, and a script rather than the GUI.

### 1.4 Approval refusal

Command:

```text
PYTHONDONTWRITEBYTECODE=1 ./.venv/Scripts/python.exe docs_recovery/check_approval_refusal.py
```

Exact output (`docs_recovery/approval_refusal.log`):

```text
== 2. Bare workflow passed where a DesktopApproval is required ==
REFUSED  run_desktop_approved(Workflow): Only a workflow approved through the desktop approval gate can run desktop actions.

== 3. Same-shaped forged approval object ==
REFUSED  run_desktop_approved(ForgedApproval): Only a workflow approved through the desktop approval gate can run desktop actions.

== 4. Unapproved proposal where ApprovedProposal is required ==
REFUSED  save_approved(Workflow): Only an explicitly approved proposal can be saved.
REFUSED  run_approved(Workflow): Only an explicitly approved proposal can run.

== 5. Unapproved change where ApprovedChange is required ==
REFUSED  apply_agent_change(object): Only an explicitly approved change can be applied. Review the diff and approve it first.

== 6. Positive control: the gate produces an approval, then it runs ==
approve_desktop_workflow -> DesktopApproval
approved run status=SUCCEEDED desktop calls=['TYPE_TEXT']
```

Interpretation: the three approval gates reject objects that were not produced by their gate, and
the positive control shows the gate is not simply refusing everything. The probe is a read-only
script; it uses a fake desktop provider.

### 1.5 Run-path probe

Command:

```text
PYTHONDONTWRITEBYTECODE=1 ./.venv/Scripts/python.exe docs_recovery/probe_run_path.py
```

Exact output (`docs_recovery/run_path_probe.log`):

```text
== service.run_workflow (what ui/workers.py:176 calls) ==
TYPE_TEXT, no adapters: run=FAILED step=INCONCLUSIVE message=No desktop interaction provider was configured, so this action could not run. Nothing was changed on the desktop. after 1 attempt(s).
INSPECT_PATH, no allowed_root: run=FAILED step=INCONCLUSIVE message=No authorized folder was provided for this path check. after 1 attempt(s).
INSPECT_PATH, allowed_root supplied directly: run=SUCCEEDED step=VERIFIED message=Path inspected.

== service.run_replay (the policy-gated path the worker skips) ==
TYPE_TEXT through run_replay: REFUSED: Replay does not allow these step kinds: TYPE_TEXT.
```

Interpretation: the `run_workflow` branch cannot perform desktop actions because the service passes
no adapters; it cannot inspect paths through the worker because the worker passes no `allowed_root`.
The policy-gated `run_replay` refuses `TYPE_TEXT` before execution. The branch is still a policy
bypass; see `SAFETY_NOTE.md`.

### 1.6 Supervised fix loop, cancel and approve

Commands, from `docs_recovery/`:

```text
printf 'cancel\n'  | PYTHONDONTWRITEBYTECODE=1 ../.venv/Scripts/python.exe ../scripts/run_demo.py
printf 'approve\n' | PYTHONDONTWRITEBYTECODE=1 ../.venv/Scripts/python.exe ../scripts/run_demo.py
```

Cancel tail (`docs_recovery/run_demo_cancel.log`):

```text
=== 5. verify the proposal in an isolated worktree
isolated verification passed: True
approval blockers: none - approval is possible

=== 6. explicit human approval (this pauses for you)
Type 'approve' to apply the proposal, anything else to cancel:

CANCELLED: nothing was applied. The proposal stays recorded for review.
```

Approve tail (`docs_recovery/run_demo_approve.log`):

```text
Type 'approve' to apply the proposal, anything else to cancel: applied; extractor now contains the corrected totals mapping

=== 7. rerun verification after the merge
post-merge verification passed: True
  case INV-1: exit=0 invoice_number='INV-1', total=105.0

=== 8. restart the service: history must survive
proposal c11a6ccd status: APPROVED
verification phase POST_MERGE: passed=True
verification phase PRE_MERGE: passed=True
verification run 45e8f3e6: passed=True
verification run bb20a3de: passed=True
verification run bab92a52: passed=False
```

Interpretation: the controller pipeline works end to end in a disposable git repository. The
"agent" is a deterministic rule-based fix generator (`scripts/run_demo.py:1-16`), not a live coding
agent. The script path is not the default shell, and the demo leaves its temporary workspace behind
for inspection (outside the repository).

### 1.7 Frozen one-folder build

Build command (abridged; `BUILD` was a temp directory outside the repository):

```text
BUILD=$(mktemp -d /mnt/c/Users/DELL/AppData/Local/Temp/once_recovery_build_XXXXXX)
./.venv/Scripts/python.exe -m PyInstaller once.spec --noconfirm --clean \
  --workpath "$BUILD/work" --distpath "$BUILD/dist"
```

Exact build tail (build log outside the repository):

```text
79691 INFO: Building EXE from EXE-00.toc completed successfully.
79695 INFO: checking COLLECT
79695 INFO: Building COLLECT because COLLECT-00.toc is non existent
79696 INFO: Building COLLECT COLLECT-00.toc
80583 INFO: Building COLLECT COLLECT-00.toc completed successfully.
80587 INFO: Build complete! The results are available in: C:\mnt\c\Users\DELL\AppData\Local\Temp\once_recovery_build_pH1D0n\dist
```

Launch results:

```text
Once.exe --smoke-test        -> exit 0
Once.exe --screenshot ...    -> exit 0
docs_recovery/frozen-home.png -> PNG 1600 x 1025, 76,636 bytes; viewed, non-blank
```

Artifact size: `dist/Once` is 130 MB; `Once.exe` is 4,927,852 bytes.

Interpretation: a frozen build can start and render on this machine. **It is not an installer**, it
is unsigned, and it was not exercised through record → approve → run. PyInstaller interpreted the
WSL path as `C:\mnt\c\...`; the artifact is still outside the repository.

### 1.8 Environment

```text
Microsoft Windows [version 10.0.26300.10075]
Windows-11-10.0.26300-SP0
AMD64
Python 3.14.3
PySide6 6.12.0
```

Source: `cmd.exe /c ver`, `platform.platform()`, `python --version`, `PySide6.__version__`.

## 2. Technical feasibility

| Area | Evidence present | Evidence missing / cannot confirm |
| --- | --- | --- |
| Runtime | Python 3.14.3, PySide6 6.12.0, Windows 11 26300; `app.py:105-241` | Windows 10; a clean VM; a second machine; 150% scaling; other DPI/locales |
| Test suite | `1012 passed, 4 skipped`; `docs_recovery/pytest_full.log` | Line coverage; repeated runs for flakiness; stress/soak; concurrency |
| Workflow engine | `engine/workflow.py`; bounded steps, retries, cancellation, outcomes; `tests/test_workflow.py` | A 100-step real run; large evidence payloads; power-loss recovery |
| Desktop adapter | Real Notepad and Character Map scripts; `integrations/windows_desktop.py`; fake-surface tests | GUI + real desktop joined; Office/Electron/Java/elevated apps; multi-monitor; Alt-Tab guard |
| Recording | `controller/recording.py`; redaction and draft tests | A real password field; sampled screenshots on a real desktop; a long recording |
| Browser | CDP client; `tests/test_chrome_devtools.py` with fake HTTP/WS | Live Chrome; `docs/PLAN.md:25` marks A5 NOT STARTED |
| AI provider | Deterministic fake; opt-in Gemini and Anthropic adapters (`ai/analyze_recording.py:70-180`, `ai/gemini.py:20-60`); `tests/test_ai_provider.py`, `tests/test_analyze_recording.py` | Live Gemini or Anthropic; live Credential Manager; provider latency/cost; no in-app consent gate found |
| Verification | Real subprocess in `scripts/run_demo.py`; `engine/verifier.py` | Real invoice corpus; accuracy; a second checker; malicious output |
| Coding agent | Real git worktree/merge demo; `tests/test_coding_agent.py` | A live coding agent; a large repository; conflict resolution; push/PR |
| Packaging | PyInstaller exit 0; `Once.exe --smoke-test` exit 0; screenshot | Installer; code signing; clean-machine install; uninstall; auto-update |
| Performance | Suite 192.73s; Notepad runs 2.2s and 2.04s | Startup time; memory; 100-step run; long idle; large history |

**Technical conclusion:** feasible for a narrow local slice on this machine. The largest unproven
technical join is GUI + real desktop; the largest missing integration proofs are live Chrome and
live cloud analysis (Gemini or Anthropic).

## 3. Economic feasibility

| Item | Evidence present | Evidence missing / cannot confirm |
| --- | --- | --- |
| Runtime dependencies | Six pinned packages in `requirements.txt`: PySide6, send2trash, mss, pynput, pywinauto, pywin32 | Whether all are acceptable for redistribution; maintenance/lifecycle risk |
| Paid services | Default path uses no paid API; Gemini and Anthropic analysis are optional and credential-gated (`ai/analyze_recording.py:70-110`; `tests/test_ai_provider.py::test_gemini_is_disabled_by_default`) | Gemini/Anthropic/agent API unit costs; usage volume; live pricing |
| Build footprint | `dist/Once` 130 MB; `Once.exe` 4.9 MB | Distribution cost; update bandwidth; installer size |
| Code size | 23,152 lines in app packages; 23,194 lines in tests (`wc -l`) | Maintenance cost per year; defect rate; onboarding cost |
| Test cost | Full suite 192.73s; CI runs on `windows-latest` with Python 3.14 (`.github/workflows/tests.yml`) | CI minutes cost; flaky-test cost; coverage-driven cost |
| Licensing | `THIRD-PARTY-NOTICES.md` exists | **No project `LICENSE` file found**; no legal review; no commercial terms |
| Telemetry/accounts | None; `AGENTS.md:187` says no telemetry, no auto-update | Usage data for pricing/retention; support analytics |
| Demand | None found | **No user research, interviews, surveys, pricing, market size, willingness-to-pay, competitor, or acquisition data** (grep over `docs/`, `README.md`, `AGENTS.md`) |

**Economic conclusion:** **cannot confirm** economic viability. The repository contains engineering
artifacts, not a business case. Any statement about demand, price, or market size would be invented.

## 4. Operational feasibility

| Item | Evidence present | Evidence missing / cannot confirm |
| --- | --- | --- |
| Local data | `%LOCALAPPDATA%/Once`; SQLite `once.db`; rotating `logs/once.log` (`app.py:60-90`, `:99-101`) | Backup/restore UI; disk-full behaviour; roaming profiles |
| Recovery | Migrations back up and roll back (`storage/database.py:152-201`); atomic workflow saves (`engine/fs.py:9-25`) | Power-loss recovery; corrupted WAL; restore procedure |
| History | Runs, steps, evidence in SQLite (`storage/history.py:71-104`); Activity delete/clear tests | Retention policy; export; large-history performance |
| Safety controls | Approval gates, kill switch, cleanup, path confinement; tests in §6 | A real-desktop kill-switch run; an elevated-app test |
| Demo/proof scripts | `scripts/prove_notepad_flow.py`, `prove_core_flow.py`, `run_demo.py`, `verify.ps1` | A GUI-driven demo script; a one-command demo for a non-developer |
| Packaging | One-folder PyInstaller build; `--smoke-test`; `--screenshot` | Installer, uninstaller, code signing, auto-update, clean-machine test |
| Human evidence | `docs/REAL_DESKTOP_CHECKLIST.md`, `docs/acceptance_checklist.md`, `docs/demo_checklist.md` exist | **`docs/evidence/` does not exist**; the checklist says it was never run (`docs/REAL_DESKTOP_CHECKLIST.md:3`); no completed evidence file |
| Support | Logs and plain-language errors | Crash reporting; support workflow; remote diagnostics; SLAs |
| Platform | Windows 11 26300 x64; `docs/known_limits.md:10-16` says Windows 10/11 x64 only | Windows 10; ARM64; multi-user; admin policy; localization |

**Operational conclusion:** feasible as a local, single-user, developer-operated tool. It is not
operationally ready for a non-technical user until an installer, a completed human checklist, and a
clean-machine test exist. Those are **cannot confirm**, not "done".

## 5. Schedule feasibility

| Item | Evidence present | Evidence missing / cannot confirm |
| --- | --- | --- |
| Plan | `docs/PLAN.md` has a three-week, three-lane plan, task sizes, and a status table | Actual velocity; effort logs; burndown; staffing; dependencies; a validated release date |
| Status | `docs/PLAN.md:21-39` lists many `NOT STARTED` tasks (A1, A3, A5, B4, B6, B7, C1–C7) | Why they are not started; remaining effort; owner availability |
| Test/build loop | Full suite 192.73s; PyInstaller build ~80.6s (build log) | CI queue time; flaky reruns; review time |
| Documentation drift | `docs/STATE.md:4` was last verified at `main f2e6ca3`; current commit is `adb385c` | Whether later commits changed the claims; a current evidence audit |
| Plan vs reality | `docs/PLAN.md:35` marks the PyInstaller spike `NOT STARTED`; my build succeeded | Whether the spike's acceptance criteria are met; whether the plan is stale |
| Option estimates | `SCOPE_OPTIONS.md` gives 60–120 / 80–160 / 100–180 hour ranges | Any measured basis; those are explicitly estimates |

**Schedule conclusion:** **cannot confirm** the three-week plan or any delivery date. The plan is a
statement of intent, not a measured schedule. The PyInstaller discrepancy shows the status table can
lag the code.

## 6. Security feasibility

| Control | Evidence present | Evidence missing / cannot confirm |
| --- | --- | --- |
| Desktop approval | `DesktopApproval` gate; bare/forged objects refused; positive control (`docs_recovery/approval_refusal.log`) | Whether every future mutating kind is added to `MUTATING_DESKTOP_KINDS` (`engine/replay.py:45-60`) |
| Policy allowlist | Read-only policy rejects mutating steps (`tests/test_desktop_engine.py::test_read_only_policy_rejects_mutating_desktop_steps`) | The `ui/workers.py:161-182` fallback bypasses `ReplayPolicy`; see `SAFETY_NOTE.md` |
| Command execution | Exact argv, `shell=False` (`engine/verifier.py:237`, `integrations/coding_agent.py:69-90`) | No OS sandbox; verifier and agent run as the user |
| Agent changes | Separate branch, bounded diff, worktree verification, explicit approval, `--ff-only`, no push (`controller/service.py:818-905`) | A live malicious agent; repository hooks; supply-chain compromise of git |
| Network | Only opt-in cloud-analysis endpoints (Gemini or Anthropic) and loopback Chrome DevTools (`ai/analyze_recording.py:158-180`, `ai/gemini.py:57`, `integrations/chrome_devtools.py:108`, `integrations/devtools_ws.py:45`) | No OS-level egress control; no proxy/TLS pinning review; no live endpoint test |
| Cloud consent | `ai/analyze_recording.py:1-20` says opt-in and fail-safe; `ai/gemini.py:30` refuses when `enabled=False`; the cloud request receives only the redacted draft, not screenshots or raw keystrokes (`ai/analyze_recording.py:1-10`) | **No per-use consent gate found:** `ui/shell.py:578` calls `analyze_recording` directly; `ai/analyze_recording.py:78-89` selects a provider and reads a key without a consent parameter; no consent dialog in `ui/`, `controller/`, or `ai/` |
| Redaction | Recorder password redaction (`tests/test_recorder.py::test_recording_store_redacts_password_data`); verifier email/secret redaction (`tests/test_verifier.py::test_verifier_redacts_secret_and_email_in_evidence`) | Other secret formats; logs may contain file paths; no secrets scan |
| Path safety | Authorized-root checks; symlink refusal tests (`tests/test_workflow.py::test_workflow_runner_rejects_symlink_target`) | Two symlink tests skipped on this machine; no Windows junction test here |
| Data at rest | SQLite history and JSON files | **No encryption at rest**; no tamper-evident audit log; no access control beyond the OS user |
| Authentication | Local single-user app | No multi-user auth; no role separation; no admin policy |
| Supply chain | Pinned dependencies (`requirements.txt`) | No SBOM, dependency vulnerability scan, lockfile hash verification, or code signing |
| Threat model | `docs/desktop_automation.md` describes the desktop boundary | **No dedicated threat-model document** (`grep -i "threat model"` finds nothing) |
| Testing | Approval probes, policy tests, redaction tests, architecture tests | No penetration test, SAST/DAST, fuzzing, or independent review |

**Security conclusion:** the local safety controls are real and tested at the unit/controller level,
but the security case is incomplete. The approval bypass is a design gap even though its current
blast radius is limited. A production claim would need a threat model, signing, dependency scanning,
and an independent review; none exists.

## 7. Failures and limitations observed

1. **PyInstaller rewrote the WSL path.** The build output landed at
   `C:\mnt\c\Users\DELL\AppData\Local\Temp\...` instead of the expected
   `C:\Users\DELL\AppData\Local\Temp\...`. The build still succeeded and stayed outside the
   repository, but the path is not what was requested.
2. **`LOCALAPPDATA` was not forwarded to the Windows executable.** I set a throwaway
   `LOCALAPPDATA` for `Once.exe --smoke-test`; the throwaway folder stayed empty, and the app used
   the real `%LOCALAPPDATA%\Once` directory (which contains `once.db`, `history.db`, `logs/`,
   `recordings/`, `workflows/`). I did not snapshot mtimes before the run, so **cannot confirm**
   whether the app wrote to the real database. The screenshot run also used the real app data.
3. **`--smoke-test` exit 0 is not proof of isolation.** It exited 0, but the intended throwaway
   data folder was not used, so the run does not prove a clean first-run experience.
4. **Four tests skipped.** Two need a real desktop (`tests/test_app_starts.py:91`,
   `tests/test_uia_adapter.py:548`); two need symlinks (`tests/test_scanner.py:54`,
   `tests/test_workflow.py:159`). They are not passes.
5. **No coverage number.** `pytest --cov` was not run. Test count is not coverage.
6. **No completed human real-desktop checklist.** `docs/REAL_DESKTOP_CHECKLIST.md:3` says it was
   never run; `docs/evidence/` does not exist. My scripted runs are not a substitute, and the
   checklist says an AI may not tick its boxes.
7. **Documentation contradiction.** `docs/STATE.md:22` says the desktop flow is `real desktop
   (Notepad)`, while `docs/REAL_DESKTOP_CHECKLIST.md:3` says the checklist was never run and
   `docs/evidence/` is missing. The evidence level is not backed by a completed human record.
8. **Plan status is stale for PyInstaller.** `docs/PLAN.md:35` marks the PyInstaller spike
   `NOT STARTED`; my build succeeded on this machine. The plan was not updated.
9. **No live Chrome.** `tests/test_chrome_devtools.py` uses fake HTTP/WebSocket; `docs/PLAN.md:25`
   marks A5 `NOT STARTED`.
10. **No live cloud analysis.** Gemini and Anthropic adapters exist, but no live call or live
    Credential Manager test was made; the tests inject a fake poster.
11. **No per-use cloud consent gate was found.** The default shell calls `analyze_recording` at
    `ui/shell.py:578`; that function selects a provider and reads a key without a consent parameter
    (`ai/analyze_recording.py:78-89`). `ai/gemini.py:30` has an `enabled` flag, but
    `analyze_recording` does not use it. Whether external key configuration is the intended
    "explicit activation" is **cannot confirm**.
12. **The fix-loop agent is a fake.** `scripts/run_demo.py:1-16` uses a deterministic rule-based fix
    generator; it does not prove a real coding agent can produce a reviewable diff.
13. **Notepad proof context.** Four pre-existing Notepad processes and one pre-existing window were
    present. The proof recorded them and left them untouched; the new windows were closed. This is
    evidence of cleanup, but it also shows the test must distinguish its own process from a user's
    existing documents.
14. **The demo leaves a temp workspace.** The approve run reports
    `Workspace kept at C:\Users\DELL\AppData\Local\Temp\once-demo-3wdirrxc for inspection.` It is
    outside the repository, but it is not cleaned up automatically.
15. **The `run_workflow` branch is a policy bypass.** See `SAFETY_NOTE.md`. Today it cannot mutate
    the desktop because no adapters are injected, but the safety is structural, not enforced by a
    `ReplayPolicy`.

## 8. Consolidated "cannot confirm"

- GUI record → approve → run on a real desktop in one run.
- 150% display scaling, Alt-Tab focus guard, and a real `Ctrl+Alt+Q` kill-switch run.
- Windows 10, ARM64, multi-monitor, and non-French locales.
- Live Chrome automation.
- Live Gemini or Anthropic analysis and Windows Credential Manager.
- Whether external key configuration satisfies the required explicit cloud consent; no per-use
  consent gate was found in the default-shell path.
- A clean-machine install, SmartScreen behaviour, code signing, uninstall, auto-update.
- A second machine or a clean VM.
- Line coverage and flake rate.
- Economic viability, demand, pricing, unit economics, and support cost.
- The three-week schedule or any delivery date.
- Whether the frozen app wrote to the real `%LOCALAPPDATA%\Once` database during the screenshot run.
- File-management planning, execution, or undo (the code does not exist).

## 9. Five least-sure items

1. **Whether the GUI and real-desktop halves compose.** I ran the GUI tests and the real-desktop
   scripts separately; I did not run one GUI-driven record → approve → replay on the real desktop.
2. **Whether the frozen app modified the real app data.** `LOCALAPPDATA` was not forwarded, the
   throwaway folder stayed empty, and I did not snapshot the real database's mtime before the run.
3. **Whether the skipped tests would pass.** Two need a real desktop and two need symlinks; this
   machine provided neither. The suite's green result does not cover them.
4. **Whether the `real desktop` claim in `docs/STATE.md` is valid.** The checklist says it was never
   run and `docs/evidence/` is missing; my scripted proof is not the human checklist.
5. **Whether any of this is economically viable.** No user research, pricing, market data, or cost
   model exists in the repository; the engineering evidence cannot answer demand.

---

## 2026-11-29 update — feasibility of the two-week working app

The evidence above is a snapshot at `adb385c`. This section answers a different question: **what can
three people prove in two weeks without overclaiming?**

### The honest answer

A working recorder for the **F1 action vocabulary**, with stop-and-repair and retry, is feasible in
two weeks for three people if the scope is frozen and the safety work comes first. Full fidelity is
not feasible, and claiming it would repeat the mismatch that caused this recovery.

| Scope | Feasible in two weeks? | Why |
| --- | --- | --- |
| F0 (existing launch, click, type, small shortcuts, close) | Already implemented | Two real-desktop proofs exist; keep them |
| F1 (left, double, right, scroll, expanded keys, focus, copy/paste shortcuts) | **Yes, with the plan** | Each action needs an event field, a step kind, a policy entry, an executor, a safety class, and tests; the UIA adapter and resolver already exist |
| Resolver wiring + stop/repair/retry | **Yes, but it is the critical path** | The resolver and UIA adapter exist; the draft descriptor and the process-clue defect are the blockers |
| Drag and drop | No, not safely | Needs a bounded move path, a start/end target policy, and a cancel path; P1 at best |
| Clipboard content | No, not without a product decision | Secrets, redaction, storage, and consent are unresolved; shortcut fidelity only |
| Menus and file dialogs as dedicated steps | Not as dedicated steps | UIA exposes them as clicks and typing; the pilot uses that path |
| Canvas/custom-drawn apps, elevated apps, IME, touch | No | No UIA metadata or no safe input model; F3 |
| Installer, signing, clean-machine install | No | P2; the one-folder build is the pilot's distribution proof |

### The detection and action gap

The full matrix is in `CAPABILITY_MATRIX.md`. The short version:

- **Detected today:** any mouse button press (button identity ignored), the small key set, buffered
  text, window open/close/title/focus, UIA metadata.
- **Not detected today:** scroll, drag, double-click as a distinct event, right-click meaning,
  expanded keys, clipboard content, screenshots, IME, touch.
- **Performed today:** launch, wait, click (invoke/toggle/select/left-centre), type, the small
  shortcut set, close, inspect, path checks.
- **Not performed today:** right-click, double-click, scroll, drag, expanded keys, focus, clipboard
  content.

The pilot's work is mostly on the **not detected / not performed** side. That is why the plan has
separate recorder and engine tasks and a frozen interface contract.

### Copy and paste: the exact finding

`Ctrl+C` and `Ctrl+V` are captured as `KEY_PRESS` events (`integrations/recorder.py:344-355`;
`_CTRL_LETTERS` includes `c` and `v`). The clipboard is never read, stored, or restored; there is no
clipboard module in the repository. At replay, Once sends the same shortcut
(`integrations/windows_desktop.py:992-1020`), so the paste uses **whatever is on the clipboard at
replay time**. If the source selection is identical and the app copies the same data, it works. If
the clipboard changed, the result differs.

This is a deliberate safety choice. The pilot documents it as a limitation. Clipboard capture is a
later decision requiring redaction, consent, and a storage design.

### The three defects that change the estimate

1. **No descriptor on draft steps.** `ai/provider.py` builds click/type/shortcut steps without
   `descriptor=`. `SmartReplay.handles()` requires one, so the resolver never runs on a recorded
   step. Fixing this is a small code change with a large product effect: it is the difference
   between "the resolver exists" and "the resolver is the product path."
2. **Process clue is the window title.** `UiaTargetAdapter._process_name()` returns the window
   title. The resolver treats `PROCESS` as an app-scope clue and disqualifies a candidate whose
   process value does not intersect the recorded value. A recorded `notepad.exe` descriptor will
   disqualify `Untitled - Notepad`. This must be fixed before any real-desktop resolver run, or the
   run will stop on every step for the wrong reason.
3. **Every click is `DESTRUCTIVE`.** `WorkflowStep.__post_init__` derives `DESTRUCTIVE` for every
   non-read-only kind. The resolver then requires confirmation for every click. The pilot adds
   `engine/safety.py` and classifies clicks as `REVERSIBLE`, delete-like actions as `DESTRUCTIVE`.

Each defect is a P0 task with a named test. None is fixed by this documentation change.

### What the two weeks can prove at which level

| Claim | Highest feasible level | How |
| --- | --- | --- |
| A recorded F1 task replays | L3 | A person records and watches it through the GUI |
| A moved control is re-found | L2/L3 | Calculator Standard → Scientific; scripted then watched |
| A renamed target is repaired and retried | L3 | File Explorer scratch file; failed run, pick, retry |
| A second app works without app-specific code | L2/L3 | Calculator; a diff search for app-name branches |
| The build launches with isolated data | L2 | `Once.exe --smoke-test --data-dir` |
| The approval gate refuses forged objects | L0/L2 | Existing tests plus the bypass probe |
| No network without consent | L0/L2 | Consent probe with a raising poster |
| Full fidelity | **Not claimable** | F2/F3 are not in the two weeks |
| Every app | **Not claimable** | The boundary is UIA-capable apps |

### What remains NOT VERIFIED after the pilot

- Windows 10, ARM64, multi-monitor, mixed DPI, non-French locales.
- Live Chrome automation and live cloud analysis.
- A clean-machine install, SmartScreen, code signing, uninstall.
- A second machine or a clean VM.
- Demand, pricing, and support cost.
- Whether a real coding agent can produce a reviewable diff (the demo agent is a fake).

### The feasibility conclusion

The two-week pilot is feasible **only** as F1 plus the repair loop, with the safety work first and
the cut list enforced. It is not feasible as "everything the user does." The plan says so in
`PURPOSE.md`, `PILOT_REQUIREMENTS.md` §8, and `PILOT_PLAN.md` §10. That honesty is a deliverable,
not a weakness.
