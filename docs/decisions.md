# Once — Decision Log

Append-only. Each entry: date, question, evidence, choice, reason.
Decisions D1–D10 below are copied verbatim from `AGENTS.md` (they are pre-made and must not be re-litigated; if one is found wrong, flag it in the step report and continue with it).

## 2026-10-22 — Revised product direction and first milestone

- **Question:** How should the file-management-first specification fit the
  clarified workflow automation vision?
- **Choice:** Treat workflow orchestration as the primary product and retain
  file scanning, planning, execution, and recovery as one later integration.
  Preserve the existing safety invariants for that integration.
- **Reason:** This preserves verified prior work while preventing the first
  milestone from becoming a file-organizer GUI that cannot grow into the
  intended orchestration product.
- **Implementation decision:** The first milestone uses immutable declarative
  `REPORT` and `FAIL` steps. They exercise real orchestration state and error
  propagation without pretending to control an external application.
- **Unresolved:** The contracts for desktop automation, browser automation,
  coding-agent coordination, and monitoring integrations require separate
  design and verification before implementation.

## 2026-10-22 — AI-assisted recorder provider and credential policy

- **Question:** How should Once support AI-assisted recording without allowing
  an AI provider to execute actions or expose credentials?
- **Choice:** Add a provider-independent interface, a deterministic fake
  provider for tests, and Gemini as the first real cloud adapter. Cloud AI is
  disabled by default and requires explicit activation and consent.
- **Credential policy:** Use Windows Credential Manager for normal Windows
  operation. Permit environment-variable credentials only for development and
  tests. Never store credentials in ordinary configuration files, workflow
  JSON, recordings, logs, or source control.
- **Reason:** This permits a real demonstrator while preserving local-first
  operation, test determinism, and the rule that AI proposes validated
  workflow data but never executes it.
- **Implementation decision:** The first recorder milestone stores an event log
  plus user-selectable screenshots/keyframes. Continuous video is optional,
  not required for the event-log source of truth. Target application support
  begins with whichever Windows UI metadata can be captured and verified on
  the development machine; unsupported targets must be reported rather than
  implied to work.
- **Unresolved:** Gemini SDK/API compatibility and Windows UI Automation
  capture-library compatibility on Python 3.14.3 require a primary-source
  compatibility spike and real local installation tests before pinning
  dependencies.

## 2026-10-22 — Recorder library compatibility spike

- **Question:** Which libraries can support the first local recorder milestone
  on Windows with Python 3.14.3?
- **Evidence:** PyPI reports `mss 10.2.0` with Python 3.9+ and Windows
  classifiers; `pywin32 312` has a CPython 3.14 Windows wheel and Python 3.14
  classifier; `pywinauto 0.6.9` provides Windows UI Automation support but
  publishes no `Requires-Python` bound; `pynput 1.8.2` imports on this
  interpreter but its PyPI classifiers stop at Python 3.9.
- **Local verification:** Installed `mss==10.2.0`, `pynput==1.8.2`,
  `pywinauto==0.6.9`, and `pywin32==312` into `.venv`. Imports succeeded.
  `mss.MSS().monitors` detected 2 monitors. `pywinauto.Desktop(backend="uia")`
  enumerated a live Windows taskbar window. A probe that printed
  `pynput.__version__` failed because that attribute is not exposed; the
  package import itself succeeded.
- **Choice:** Pin these versions, keep OS capture behind replaceable adapters,
  and treat `pynput` Python 3.14 support as empirically verified for import
  only, not as a formal upstream compatibility guarantee.
- **Reason:** These libraries provide the needed Windows capabilities without
  placing OS APIs in the UI or engine. Automated tests continue to use fake
  event sources and do not send input.

## 2026-10-22 — Gemini request authentication

- **Question:** Where should the Gemini API credential be sent?
- **Evidence:** Official Gemini API documentation at
  `https://ai.google.dev/gemini-api/docs` shows REST requests using the
  `x-goog-api-key` header. The API-key documentation also recommends
  environment variables for local development.
- **Choice:** Send the key only in the `x-goog-api-key` header, never in the
  URL query string. Keep the adapter disabled unless explicitly enabled by the
  caller.
- **Reason:** URLs can be copied into logs, browser history, proxies, or error
  reports. Header transport reduces accidental credential exposure.

---

## 2026-10-21 — Step 0: Pre-flight evidence and toolchain decision

### A. Environment detection (verified locally, commands run 2026-10-21)

| Fact | Evidence (command) | Result |
|---|---|---|
| OS | `cmd //c ver` | Microsoft Windows [version 10.0.26300.9550] (Windows 11, build 26300) |
| Python interpreters | `py -0p` | `-V:3.14 *` `C:\Python314\python.exe` (default); `-V:3.13` `C:\Python313\python.exe`; `-V:3.12` `<local-app-data>\Programs\Python\Python312\python.exe` |
| Default interpreter | `python --version` | Python 3.14.3 |
| 3.13 patch level via launcher | `py -3.13 -c "import sys; print(sys.version)"` | 3.13.5 |
| git | `git --version` | git version 2.55.0.windows.4 |
| Repo state | `git rev-parse --show-toplevel` (after Step 1 `git init`) | New project repo rooted at `<once-repo>` (created as a fresh repo outside the parent home repo). |
| `st_birthtime` on Windows | `py -3.14 -c "import os; print(hasattr(os.stat('.'), 'st_birthtime'))"` and same on 3.13 | True on both (3.14.3 and 3.13.5). Creation time IS available on Windows; `FileEntry.birthtime_ns` needs no fallback on the target OS. Fallback `None` remains for non-Windows dev machines. |

### B. Current facts looked up (do not rely on memory) — all fetched 2026-10-21

**1. Python versions currently supported by python.org**  
Source: https://devguide.python.org/versions/

- 3.15 — bugfix — first release 2026-10-09 — EOL 2031-10
- 3.14 — bugfix — first release 2025-10-07 — EOL 2030-10
- 3.13 — security — EOL 2029-10
- 3.12 — security — EOL 2028-10
- 3.11 — security — EOL 2027-10
- main branch = future 3.16 (feature stage; python.org/downloads lists 3.16 as pre-release, planned 2027-10-06)
- 3.10 reached end-of-life 2026-10-01 (no longer supported)

**2. Latest stable PySide6, Requires-Python, Windows x64 wheels**  
Source: https://pypi.org/project/PySide6/ (fetched 2026-10-21)

- Latest release: **PySide6 6.12.0**
- `Requires-Python`: **>=3.10, <3.16**
- Trove classifiers list Python 3.10, 3.11, 3.12, 3.13, 3.14, **3.15**
- Windows x64 wheel exists: `pyside6-6.12.0-cp310-abi3-win_amd64.whl` — an **abi3** wheel built on CPython 3.10, so the same wheel installs on any CPython 3.10–3.15 including 3.14
- **Not concluded unsupported:** the existence of a single cp310-abi3 wheel does not mean 3.14 is unsupported; per the user direction, PySide6 support on 3.14 is treated as plausible and must be verified by a real install + import in Step 1. Until verified, it is marked **NOT VERIFIED** here.
- License: LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only (relevant to packaging obligations, Step 15/17).

**3. Dev-tool versions and compatibility**  
Versions obtained via `py -3.14 -m pip index versions <pkg>` (live PyPI query, 2026-10-21); details from PyPI pages where fetched.

| Package | Latest version | Python compatibility (evidence) |
|---|---|---|
| pytest | 9.1.1 | "Python 3.10+ or PyPy3" — https://pypi.org/project/pytest/ |
| pytest-cov | 7.1.0 | no upper bound published; depends on pytest (3.10+) |
| pytest-qt | 4.5.0 | works with PySide6/PyQt6/PyQt5; prefers PySide6 — https://pypi.org/project/pytest-qt/ |
| ruff | 0.17.1 | standalone Rust binary; independent of runtime interpreter version |
| pyinstaller | 6.22.3 | supports 3.8–3.15 (does not work with beta 3.16) — https://pypi.org/project/pyinstaller/ |
| send2trash | 2.1.0 | classifiers list Python 3.8–**3.14** (no 3.15) — https://pypi.org/pypi/send2trash/2.1.0/json |

**send2trash maintenance check (required by D2):**

- Latest release 2.1.0; GitHub release dated **Jan 13, 2026** (https://github.com/arsenetar/send2trash/releases — taken from search-snippet evidence because the raw page was not fetchable from this environment; treat the date as best-evidence, the version itself as verified from PyPI)
- PyPI Development Status: "5 - Production/Stable"
- Windows support: uses native `IFileOperation` (Vista+, with pywin32) falling back to `SHFileOperation`; pure `ctypes`, no compilation needed (PyPI package description)
- Compatibility with the chosen Python on Windows verified locally: `py -3.14 -m pip install --dry-run send2trash==2.1.0` → `Would install Send2Trash-2.1.0` (exit 0)
- Verdict: **approved as the D2 runtime dependency**, pinned in Step 1 after a real install

**4. Microsoft's current reserved names and invalid characters**  
Source: https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file ("Naming Files, Paths, and Namespaces", fetched 2026-10-21)

- Reserved characters: `< > : " / \ | ? *`, the ASCII NUL character (integer zero), and characters with integer values **1 through 31**
- Reserved device names (case-insensitive): **CON, PRN, AUX, NUL, COM0–COM9, LPT0–LPT9**, plus the same names with the superscript-digit variants COM¹ COM² COM³ and LPT¹ LPT² LPT³
- Quote: "Also avoid these names followed immediately by an extension; for example, NUL.txt and NUL.tar.gz are both equivalent to NUL."
- Superscript digits confirmed: Windows treats the ISO/IEC 8859-1 superscript digits ¹ ² ³ as digits in COM#/LPT# device names, making those reserved in every directory
- "Do not end a file or directory name with a space or a period… it is acceptable to specify a period as the first character of a name. For example, '.temp'."
- Names are case-insensitive by default ("consider the names OSCAR, Oscar, and oscar to be the same"); NTFS POSIX case-sensitivity exists but is not the default. This backs D4/collision_key design.

**5. `os.stat_result.st_birthtime` on Windows**  
Verified locally (see table A): available on both installed interpreters (3.14.3, 3.13.5). Fallback if ever absent (non-Windows dev): `birthtime_ns=None`, date rules fall back to modified time with a WARNING (design already required by AGENTS.md InsertDate rule).

### C. Python version choice (the rule: newest version officially supported by PySide6 AND by all dev dependencies)

- PySide6 6.12.0 documents `Requires-Python >=3.10, <3.16`; PyInstaller 6.22.3 supports 3.8–3.15; pytest supports 3.10+.
- **send2trash 2.1.0 publishes support only up to Python 3.14**, and send2trash is the one allowed non-stdlib runtime dependency (D2).
- Chosen: **Python 3.14 (currently installed 3.14.3)**. It is the newest version supported by all known dependencies and is already the default interpreter here.

**NOT VERIFIED:** empirical PySide6 import on 3.14. That must be confirmed in Step 1 by installing PySide6 6.12.0 and importing it successfully. Until then, treat PySide6-on-3.14 as *probable but unverified*.

### D. Pre-made decisions D1–D10 (copied from AGENTS.md — standing, not re-opened here)

- **D1.** Same-volume moves/renames only. A MOVE whose source and destination are on different volumes/drives is an ERROR (`CROSS_VOLUME_MOVE_UNSUPPORTED`) in v1, because it silently becomes copy+delete. COPY across volumes is allowed.
- **D2.** Undo of a COPY must remove the created copy. Because v1 forbids permanent deletion, the copy is sent to the Windows Recycle Bin via `send2trash`, and only after verifying the copy is unchanged (size, mtime_ns, SHA-256 equal to the journal's post-copy record). Fallback if `send2trash` is unavailable/unsuitable: mark COPY operations "not undoable" (explain in UI) — do NOT implement os.remove/unlink for user files.
- **D3.** Undo of CREATE_FOLDER removes the folder only if it was created by that run AND is currently empty (`os.rmdir`, which fails on non-empty). This is not deletion of user data.
- **D4.** Rename cycles (A->B and B->A in one plan) are an ERROR (`CYCLE_DETECTED`) in v1. Chains (A->B, B->C) are allowed and are executed in dependency order. Case-only renames (a.txt -> A.txt) are allowed and executed via a journaled two-step temporary name because Windows paths are case-insensitive.
- **D5.** Extensions are never changed by rename rules (only optional case normalisation such as `.JPG` -> `.jpg`).
- **D6.** Per-operation failure policy: continue with other independent operations; operations depending on a failed one (e.g. move into a folder whose creation failed) are SKIPPED with a reason. A `stop_on_error` flag exists (default False).
- **D7.** A plan containing ERROR issues cannot be executed. The UI offers "Exclude problem files and re-plan", which produces a NEW plan that the user must review and approve again.
- **D8.** Scanning is non-recursive by default; skips directories, symlinks/junctions, and (by default) hidden/system files. The user can opt in to subfolders and to hidden files.
- **D9.** Long paths: any resulting path longer than 259 characters is an ERROR (`PATH_TOO_LONG`). Do not use the `\\?\` prefix in v1.
- **D10.** Inference of rules from examples is deterministic (no ML, no network): enumerate candidate rules, keep only those reproducing ALL examples exactly, then check whether surviving candidates disagree on other files in the folder; if they do, ASK the user instead of guessing.

Standing assessment: none of D1–D10 found wrong at this time. D2's dependency requirement is satisfied (evidence in B.3). D4's case-only-rename premise is backed by Microsoft's case-insensitivity documentation (B.4). D4 reserved-name list extended per user direction to include **COM0 and LPT0**, citing the same Microsoft source.

### E. Pinning policy for Step 1

Availability verified today (B.3); exact pins will be written into `requirements.txt` / `requirements-dev.txt` only after a real, successful install in Step 1, with the `pip list` excerpt pasted into the step report, per AGENTS.md ("Do NOT pin anything you could not verify"). Planned pins: PySide6==6.12.0, send2trash==2.1.0, pytest==9.1.1, pytest-cov==7.1.0, pytest-qt==4.5.0, ruff==0.17.1, pyinstaller==6.22.3 — each still to be confirmed by installation.

### F. Open questions for the human (max 3)

1. **send2trash 2.1.0 release date is best-evidence, not directly verified.** The GitHub release page did not fetch in this environment; the date came from a search snippet. If you require primary-source verification, the human can open https://github.com/arsenetar/send2trash/releases and confirm.
2. **PySide6 6.12.0 on Python 3.14 is marked NOT VERIFIED until Step 1 installs + imports it.** If it fails, the fallback decision (not yet exercised) is to revert to Python 3.13 for the runtime.
3. None other — no blocking questions.

### G. Additional standing decisions from the master plan

- **D11.** A failed copy may leave an app-created `<dest>.once-part-<uuid8>` temporary. Cleanup uses the Recycle Bin only when safe; otherwise the path is reported.
- **D12.** A suffix is the final `Path.suffix`; dotfiles have an empty suffix and their full name as the stem.
- **D13.** Creation time uses `st_birthtime` when available, never `st_ctime`; missing creation time falls back to modified time with a warning.
- **D14.** Byte sizes use integer arithmetic; human-readable size formatting belongs only in the UI.

## 2026-10-22 — Resume check

The repository was confirmed at `<once-repo>` and had no commits. `AGENTS.md`,
the Step 1 skeleton, and the pre-existing Phase 0 decision/log files were present.
The repo-local Git identity remains unset in this project. The user may configure it later with a repo-local `git config user.name` and `git config user.email` if desired.
The baseline command showed one fixture failure caused by Windows text newline
translation (`"a\n"` is stored as three bytes), and Ruff reported one unformatted file.

## 2026-10-22 — Step 1: Project foundation

The selected Python 3.14 environment installed all exact pins successfully.
`PySide6 import ok` was confirmed with `.\.venv\Scripts\python.exe -c
"import PySide6.QtWidgets; print('PySide6 import ok')"`. PyInstaller 6.22.3
was added to the development requirements and installed successfully.

## 2026-10-23 — Coding-agent proposal slice (A5)
- Question: How does a proposed agent change get from "agent ran" to "merged"
  without violating O6/D14, given no live agent service exists?
- Choice: (a) The agent command is an exactly-configured argv template with one
  {evidence} placeholder, no shell, timeout <= 600 s. (b) Once always creates a
  unique `once/agent/<id>` branch, refuses dirty repositories, and returns to
  the original branch after capture. (c) The agent's result is snapshotted into
  one clearly-labelled commit on that branch so the reviewed diff and the
  approved branch tip are the same content. (d) Approval is a gate type
  (ApprovedChange, constructible only via approve_change with a ChangeReview)
  and each proposal can be decided at most once. (e) Applying a change is a
  local `git merge --ff-only` that refuses if base or agent tip moved; there is
  no push, rebase, or merge-commit code path at all.
- Reason: deterministic, fail-closed behavior; proposals are untrusted data;
  every proposal, approval, and rejection is persisted (O7).
- Known gap: verification reruns happen after the approved merge, not before,
  because pre-approval sandboxed reruns would need git worktree machinery.
## 2026-10-24 — Pre-approval verification in a disposable git worktree (A6)
- Question: where exactly does the required verification run before a human
  approves a proposal, so that approved content is verified content?
- Choice: pre-merge verification runs the user's allowlisted checker argv
  against the exact proposal commit checked out as a detached worktree
  (`<worktree_root>/proposal-<first 8 hex of proposal id>`). The checker binds
  the worktree via an explicit `{checkout}` argv placeholder (at most one, in
  addition to the existing `{input}`; fail-closed when required but missing).
  Worktree lifecycle is journaled (`proposal_verifications` PRE_MERGE /
  POST_MERGE rows bound to the commit; `worktree_checkouts` rows ACTIVE /
  CLOSED / LEFTOVER / REFUSED). Approval refuses unless the proposal is
  PENDING and its current agent tip has a passing, non-cancelled PRE_MERGE
  record that is still the branch tip; applying still requires base and tip
  to be unchanged and a local ff-only merge. Cancellation marks remaining
  cases cancelled and cannot pass.
- Reason: closes the recorded known gap "verification reruns happen after the
  merge, not before"; approval is now grounded in persisted evidence of the
  exact reviewed commit without ever touching the main checkout (verified:
  main checkout content unchanged during verification).
- Known gap: no packaged Windows installer has been exercised end-to-end; the
  GUI starts without a configured checker unless the session provides one
  (main window currently passes no verifier_config, so real first-run usage
  of the tab still needs an operator-provided checker configuration).
## 2026-10-24 — Recorded-proposal identity and the session checker configuration (A7)
- Question: how can approval/apply/verification be bound to the exact recorded
  proposal, and how does a real session configure the required acceptance
  checks without weakening the allowlist?
- Choice: (a) Any review, approval, or apply use now compares the presented
  ChangeReview with the persisted `agent_proposals` row of the same id;
  any difference (diff, branch names, commits, changed-file lists, truncation)
  blocks approval, refuses application, and refuses pre-merge verification
  with plain-language recovery instructions. (b) A session configures the
  checker through `%LOCALAPPDATA%/Once/verifier.json` (cases_path, argv,
  timeout_seconds, worktree_root). The argv is validated by the same
  `AllowlistedCommand` rules as every verifier command (exactly one {input},
  at most one {checkout}, no shell, timeout bounded). A missing file simply
  means no checks configured; an existing invalid file produces a visible
  error note in the Agent proposals tab instead of silently running without
  verification. (c) Branch ref checks inside `approval_blockers` no longer
  raise on missing branches; they become explicit blockers.
- Reason: proposals are untrusted data; the reviewed text, the approved
  decision, and the applied commit must be the same content, and the
  configuration file must never become a bypass of the verification allowlist.
- Known gap: no GUI editor exists for verifier.json; a user edits the file as
  plain JSON. No real interactive (non-automated) GUI session with the full
  approve-apply cycle has been demonstrated; this was exercised through
  pytest-qt (real Qt widgets, real Git repositories, deterministic fake
  agent) plus real `app.py --smoke-test` runs.

## 2026-10-24 — Restart-safe apply, config editor, packaging (A8/B/C/D/E)
- Question: (a) what happens when the app dies after the approval is recorded
  but before the change is applied? (b) how does a user edit verifier.json
  without bypassing validation? (c) how is the Windows release built and
  proven?
- Choice: (a) approval is already durable; apply is offered again after a
  restart through `apply_recorded_approval`, which re-checks identity, branch,
  head cleanliness, and agent-tip match under the same gate as a fresh apply
  (already-applied/pending/rejected/mismatched proposals are refused with
  plain-language `apply_blockers`). (b) `ui/verifier_dialog.py` writes only
  through `save_verifier_config`, which validates with exactly the restart
  rules (`document_to_config`) and saves atomically (temp file + replace); a
  failed save never touches the existing file. (c) `once.spec` (one-folder,
  non-console exe, lazy-import hidden includes: pynput, mss, pywinauto,
  win32api, win32cred; dev-only pytest excluded). app.py additionally installs
  a rotating UTF-8 log at `%LOCALAPPDATA%/Once/logs/once.log` (1 MB x 3 files)
  plus a plain-language OSError startup-failure dialog, exit code 1.
- Reason: the human decision must survive process death but never bypass the
  gate; configuration editing must not duplicate the allowlist rules in the
  UI; the release artifact must be rebuildable from the repo and its
  configured smoke test must actually launch the exe.
- Evidence: `python -m PyInstaller once.spec --noconfirm --clean` ->
  `Build complete!`; packaged smoke runs exit 0 from an isolated
  LOCALAPPDATA, with once.db + logs present in the isolated folder; corrupt
  verifier.json keeps the app startable (exit 0). NOT VERIFIED: clicking the
  real startup-failure dialog in the packaged exe (automation blocked by the
  modal; handler verified by unit test with a stubbed message box).
- Known gap: a real Claude Code run is not authorized in this environment
  (paid cloud access), so adapter verification remains deterministic-only;
  the exact command surface was confirmed from `claude --help` (`-p/--print`,
  `--allowedTools`).

## 2026-10-24 — Roadmap integrations 6–9 reconciled against the actual build (Priority E)
- Question: which of the remaining planned integrations are implemented,
  which are needed for the first usable release, and which are deliberately
  deferred?
- Choice:
  - (6) File-management integration (AGENTS.md "retained contract":
    scanner/planner/validator/executor/recovery): deliberately deferred. The
    supervised test-and-fix loop (describe -> run -> verify -> propose ->
    review -> apply) is complete without it, and it would reintroduce the
    riskiest write paths before the review/apply gate is hardened in the field.
    The surviving read-only primitives (`engine/scanner.py`, `engine/fs.py`,
    `engine/filters.py`, deterministic S1 snapshot tests) remain the foundation
    for that rebuild; the AGENTS.md file-management safety contract stays the
    spec for any future planner/executor re-implementation.
  - (7) Additional integrations: the coding-agent integration exists and is
    heavily tested with deterministic fake agents in real temporary Git repos
    (`tests/test_coding_agent.py`, `tests/test_worktree_verification.py`);
    the Windows UI Automation inspection is read-only and tested
    (`tests/test_integrations_recorder.py`, `tests/test_replay.py`). No new
    speculative integrations were added. A live paid coding-agent run remains
    unauthorized in this environment and is therefore NOT VERIFIED.
  - (8) User workflow editor and history UI: substantially implemented in
    `ui/main_window.py` (workflow create/open/save/run/cancel, history details,
    recording management, AI draft review loop) with pytest-qt coverage
    (`tests/test_review_ui.py`) and controller-level tests; exercised only
    offscreen/automated, never by hand as an interactive GUI session.
  - (9) AI-assisted recorder: local recording service, redaction, offline
    deterministic analysis, bounded interview, validated draft preview and
    explicit approval are implemented and tested (`tests/test_recording_flow.py`,
    `tests/test_ai_interview.py`, `tests/test_ai_provider.py` fake provider).
    Live cloud (Gemini) analysis stays opt-in with a user-supplied credential
    and remains unverified against a real provider by policy.
- Reason: mark only capabilities that have real implementations and automated
  verification; deferrals are documented with reasons instead of being stubbed
  to reach roadmap completion.
- Evidence: test-module survey run 2026-10-24 (counts of tests per module from
  the committed suite); grep of `ui/main_window.py` panel/step wiring;
  `grep -rn INSPECT_PATH engine` for the read-only path-inspection step.


### 2026-10-25 — Desktop interactions are allowed only with an identified target, and window identity needs only one identifier
- Question: modern (WinUI) Notepad exposes an editor with an empty
  AutomationId and titles that gain an unsaved-changes marker after typing;
  should the engine reject title-free identities or element targets without an
  AutomationId?
- Choice: (1) allow a window target with any one of title/process_id/class_name
  (still no unknown fields, all bounded); (2) allow an element target by
  class_name when the AutomationId is empty; (3) keep the runtime refusal for
  ambiguous/missing/disabled targets unchanged. Documented in
  docs/desktop_automation.md with the Notepad live-demo evidence.
- Reason: fail-closed ambiguity checks happen at execution time against the
  real desktop, so requiring a title or AutomationId at validation time would
  prohibit real applications that legitimately lack them; refusing ambiguity at
  runtime preserves the safety invariant (never act on a guessed target).
- Evidence: live Notepad probes (class Notepad, RichEditD2DPT Document, empty
  automation_id); scripts/notepad_demo.py PASS run 2026-10-25;
  tests/test_desktop_engine.py::test_window_identity_allows_process_and_class_without_a_title,
  ::test_window_identity_requires_some_identifier, tests/test_replay.py updated
  selector-requirement test (refusal message now "automation_id or class_name").

## 2026-10-25 — Browser session lifetime through the controller
- Question: engine-launched Chrome previously lived until an explicit
  provider `shutdown()` (only the demo script called it). When must the real
  app close the browser and delete its temporary profile?
- Choice: `WorkflowService.run_desktop_approved` closes every browser
  session the provider holds at the end of each approved run — finished,
  failed, or cancelled — via a `finally` block. `keep_browsers_after_run=True`
  is the documented exception for a launch-only run whose DevTools port is
  consumed by exactly one later run, which then closes the browser when it
  finishes. Normal exit is covered by an `atexit` hook registered when the
  service is constructed (`close_browser_sessions`, idempotent). Hard app
  crashes are intentionally NOT handled yet.
- Reason: the approval gate is per workflow, so no browser should outlive its
  approved run by default; this is the safest interpretation (no leaked
  Chrome on any normal path). The opt-out exists only because a browser's
  DevTools port is dynamic (`--remote-debugging-port=0`), so the demonstrated
  two-run pattern (launch, read the port from evidence, then approve and run
  the consuming workflow) needs the browser alive between two executions.
- Consequence/known gap: if the app is killed (crash, power loss, Task
  Manager), the browser survives as an orphan with its `once-chrome-profile-*`
  temp profile until Windows clears `%TEMP%`. Options for the future (not
  implemented, ordered roughly by cost): (1) Windows Job Object via
  `pywin32`'s `win32job` — create a kill-on-close job, assign the Chrome
  process: the OS closes Chrome on any host-process death, cheap and robust
  (~1-2 hundred lines + tests); (2) a lockfile owned by the app whose
  existence Chrome's lifetime is reconciled against on the next startup,
  reuse the pattern planned for run-journal reconciliation (~1 day, needs a
  runner process or startup scan, can also clean stale temp profiles); (3)
  `--remote-allow-origins`-style watchdog — a shell parent watching Once;
  rejected because it adds an unmanaged wrapper process.

## 2026-10-24 — Merge story for redesigned shell UI

- Question: how should the redesigned `ui/shell.py` MainWindow merge onto `main`,
  given that `main` still contains the old multi-tab `ui/main_window.py` runner and
  `app.py` on `redesign-ui` still imports `ui.main_window`?
- Choice: treat the current `redesign-ui` branch as the single source of truth for
  the redesigned shell UI, finish it as a complete vertical slice there, then land it
  on `main` by rebasing `redesign-ui` onto `main` and resolving the `MainWindow`
  module rename/import mismatch as part of that rebase. Do not perform a naive
  `git merge` between the two main-window implementations.
- Reason: both branches now define a `MainWindow`, but they describe different
  products. `main`'s `MainWindow` is the old recorder + workflow-runner + proposal
  review shell. `redesign-ui`'s shell is the new sidebar/workspace shell with a
  separate page set and smoke test. Merging them directly would keep both and
  confuse the entry point and the smoke tests.
- Note: this decision is about branch strategy, not a code change. The next
  non-document action is a rebase with conflict resolution, not another shell edit.


## 2026-11-26 — Documentation cleanup

- **Question:** Which documents should stay current, and what should happen to the rest?
- **Choice:** Move the prompts, the blocked/parked notes, the audits, the lane_b
  notes and the superseded progress files into `docs/archive/` with a historical
  note at the top; rename the collaborator's document to
  `docs/ai-assisted-development.md`; and index every living document in
  `docs/README.md` with a Status, a last-verified date and hash, and an owner.
  New documents use lowercase-with-hyphens names.
- **Reason:** The repository had three generations of docs side by side, and a
  reader could not tell a current claim from a historical one. A date, a hash and
  two status words are the cheapest honest fix, and they make a stale page fail a
  test instead of quietly misleading someone.
- **Scope:** documentation only. No product code, no edit to earlier entries of
  this file, and none to the append-only engineering log.

## 2026-12-03 — U3-12 app-wide visible-text token check
- **Question:** what counts as a "leaked internal token" when `tests/test_ui_text.py::test_no_internal_tokens_in_visible_text` is extended from the cloud-consent dialog to all visible app text?
- **Choice:** keep the original strict `INTERNAL_TOKEN` ban unchanged for the consent dialog; add a separate app-wide scan (all shell pages + sidebar + banner + footer + tooltips/status tips + a scan of every string constant in `ui.strings`) using the same ban list plus brace/`__` bans, but allow documented user-facing placeholder syntax `{input}`, `{name}`, `{action}`, `{step_name}`. `QWidget.objectName` is never scanned (not visible text). The app-wide test scans constructed (empty-state) pages, not user-populated list contents. `objectName`s like `parameterField_*` are unaffected.
- **Reason:** `{input}` is the user-facing verifier syntax (`engine/verifier.INPUT_PLACEHOLDER`, placeholder text "exactly one {input}"), `{name}` is the documented Run-parameter syntax, and `{action}`/`{step_name}` are `DESKTOP_APPROVAL_STEP_TEMPLATE` keys consumed by `.format()` before display; banning them would false-positive on honest text while catching no leak. User data in populated lists is not app text.
- **Scope:** test-only change; no production strings changed.

## 2026-12-04 — Register desktop approvals per approval instance

- **Question:** How can the controller distinguish a factory-issued approval
  from a manually constructed object or a copied token?
- **Choice:** Give each approval a private unique token and register the exact
  approval object, token, workflow identity, and validated snapshot in a
  weak-key registry. `is_desktop_approval` accepts only an exact registered
  approval whose token and workflow still match; the controller uses this
  check before execution.
- **Reason:** A shape check or a token copied from another approval does not
  prove factory provenance. The weak-key registry avoids retaining approvals
  after their runs while preserving workflow-snapshot validation.
- **Boundary:** Registry state is process-local and protects the supported
  application API; it is not intended to defend against arbitrary Python code
  already executing inside the process.
- **Verification:** Focused approval, fallback-policy, engine, worker, and
  replay tests passed (`70 passed, 1 deselected`). The UI Automation test was
  deselected because it emits a Windows fatal exception in this environment.

## 2026-12-06 — Leave a recorded step out at approval time

- **Question:** how does a reviewer disable a step without destroying the recording or creating a
  second approval path?
- **Choice:** every replayable step gets an "Include this step" checkbox in the review row. The
  checkbox only changes in-memory presentation state; `_approve` filters unchecked steps into a new
  `ProviderDraft` and sends that through the existing `approve_proposal` -> `save_approved` gate.
  Observation-only steps get no checkbox because they cannot run anyway.
- **Reason:** the reviewer needs an honest undo before approval, but the saved workflow must be the
  exact thing the one approval gate validated. Filtering before the gate keeps that invariant and
  means a disabled step never reaches the executor. Replacing the status chip in place avoids
  squeezing the title and effect text at the 960px shell width.
- **Boundary:** the checkbox is not a general workflow editor and does not reorder or rewrite steps;
  a rejected step is still shown, marked "Skipped", so the person can put it back before approving.
- **Verification:** `test_disabling_a_step_removes_it_from_the_approved_workflow` asserts the
  approved signal and the persisted workflow contain only the checked step.

## 2026-12-06 — Classify recorded drafts by their recorded event kind

- **Question:** How should the deterministic provider classify mapped steps
  while #57 (`classify_safety` ignores `RawDraftAction.source_event`) is still
  open?
- **Choice:** pass a thin read-only adapter that exposes `source_event.value`
  as `kind` to the existing `classify_safety`; do not change
  `engine/safety.py` and do not add a second classifier.
- **Reason:** the recorded event kind is the evidence the classifier was
  designed to read, and the adapter keeps one classification path. Steps are
  classified once when the draft is built; replay never reclassifies.
- **Boundary:** this does not fix #57 or #60. Until they land, callers outside
  the provider still cannot pass a `RawDraftAction` directly, and `PRESS_KEYS`
  remains over-classified for direct callers.
- **Verification:** `tests/test_u3_step_mapping.py` covers double-click,
  right-click, middle-click, scroll, named and combined keys, refused
  combinations, focus de-duplication, descriptors, and safety classes.

## 2026-12-06 — Fix the shared classifier instead of adapting to it

- **Question:** should #57/#60 stay worked around in the U3 provider, or be fixed in the one shared
  `engine.safety.classify_safety`?
- **Choice:** fix the classifier. `_kind` falls back to `RawDraftAction.source_event` when a raw
  draft carries no `kind`, and `PRESS_KEYS` is reversible except delete keystrokes. Remove the
  provider's `_SafetyAction` adapter and pass the recorded action directly. Implement the five
  missing desktop provider methods and dispatch each step kind to its exact method, failing closed
  with `INCONCLUSIVE` when a legacy provider lacks one.
- **Reason:** the recorded event kind is exactly the evidence the classifier was designed to read;
  adapting every caller would spread the same workaround and leave #57/#60 open. A single
  classifier keeps the stored safety class authoritative and replay never reclassifies.
- **Boundary:** the new methods and dispatch are verified with the fake provider and fake desktop
  surfaces. `scripts/accept_f1.py --fake` reports `acceptance_claim: false`; no live Windows UI
  acceptance is claimed. No real desktop run exercises focus, gestures, scroll, or keys yet.
- **Supersedes:** the 2026-12-06 entry "Classify recorded drafts by their recorded event kind",
  which chose a temporary adapter while #57/#60 were open.
- **Verification:** safety/mapping group `46 passed`; new provider tests `21 passed`; dispatch and
  legacy-provider tests `2 passed`; Windows fake `accept_f1` reports `PASS` with all nine steps
  `SUCCEEDED`.

## 2026-12-14 — Redact personal data in place, keep the engineering log append-only

- **Question:** should the tracked tree keep the author mailbox and the owner's
  `C:\Users\<user>\...` paths in historical docs, or redact them even though
  `docs/README.md` describes the archive as unedited?
- **Choice:** redact the mailbox and the account name in place across the archive, living docs,
  captures and dev probes; leave the six older `docs/ai_engineering_log.md` entries untouched
  because the log is append-only; disclose the residual in `docs/known_limits.md` and
  `CHANGELOG.md`.
- **Reason:** the account name and mailbox add no evidentiary value to the paths, while a public
  repository makes them a standing privacy risk. The append-only rule protects the audit trail,
  so the residual is disclosed rather than silently rewritten.
- **Boundary:** no product code changed and no gate was called. The mailbox in commit-author
  metadata and any old log entry remain; removing them would need a history rewrite, which was
  not done.
- **Verification:** `ruff check .` -> `All checks passed!`; `pytest -q` ->
  `1395 passed, 6 skipped in 182.18s`; the redaction grep is clean except the TASK-006 detection
  pattern and the append-only log.
