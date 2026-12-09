# Gaps and risks

Status: current
Last verified: 2026-12-09 · `pilot/integration` `6f71c22`
Owner: owner

This register separates known implementation gaps from operational risks. It
uses the repository's evidence levels: tests only, real desktop, and not
verified. A gap is a missing or incomplete capability. A risk is a likely
failure or safety problem that must have a mitigation.

## Gaps

| Gap | Evidence | How to fix | Done when |
| --- | --- | --- | --- |
| Smart replay is implemented but lacks a full real-desktop tour in an external application | Controlled local Qt window (A3, 2026-12-04) and a narrow Calculator Standard → Scientific click (P0-05 L2, `1 passed in 3.48s`). No full external-application tour is verified | Keep the default off, preserve descriptor safety and write-failure behavior, and run a saved automation plus a changed-screen replay in a real application on a real PC. | One saved automation and one changed-screen replay in an external application use the resolver, ask or stop correctly, and persist evidence. |
| The real-desktop acceptance checklist is not executed | Not verified | Run the person-owned checklist on a clean Windows 11 PC and complete `docs/evidence/TEMPLATE.md` for each scenario. | Every checklist row has a dated, machine-specific result and any app-window captures. |
| Chrome/tab replay is not built | Not verified | Add one explicit Chrome integration flow using DevTools tab APIs, bind target identity to the expected page, and test changing tab and result order. | The Chrome scenario passes tests and a real-PC checklist without ambiguous or wrong-tab actions. |
| Original finish-line and implementation scope disagree | Verified in `docs/PLAN.md`, `tasks/TASK-014.md`, and `integrations/chrome_devtools.py` | Owner decides whether A5 is mandatory. A5 is owner-only and sized L; TASK-014 adds scenario fixtures, not browser tab selection. | A5 passes its tests and real-desktop acceptance, or the demo claim is explicitly narrowed. |
| G2/G3 need independent Windows reviewers | PR #102 and PR #109 are owner-authored; G2/G3 not called | Assign User 2 or User 3 only after confirming they did not author the relevant changes and have separate Windows machines. The owner cannot be the independent reviewer for these PRs. | Completed run sheets, reviewer identity, exact head and evidence are recorded. |
| G4/G5 have no accepted results yet | Not verified | Run `docs/run-sheet-g4.md`; complete five interviews if available and record the sample size in `docs/pilot-review.md`. | G4 has real and independent results; G5 has a dated decision and honestly states any demand gap. |
| Smart replay is switched globally, not per application | Tests only (`controller/service.py:smart_replay_enabled`, `ui/pages/settings.py`) | Owner ruling: either state the global switch as the policy in `AGENTS.md`, or add a per-application gate with a test for an application Once has never seen | The policy in `AGENTS.md` and the behaviour agree with what the Settings switch does |
| My-automations and run-history refresh has follow-up gaps | Tests only | Audit the save/run/delete refresh paths, use one refresh/reconcile function after each worker result, and ensure unreadable validation text includes an exact reason. | Every mutation updates the visible list, detail, and Activity state with no stale row or raw id. |
| Packaging is stale | Not verified | Rebuild with the pinned environment, run `Once.exe --smoke-test`, and test from a clean Windows account and temporary data directory. | A fresh build opens, saves, runs, and closes without repository or developer-machine paths. |
| Remaining modal `QMessageBox` call sites have not all been migrated | Tests only | Replace each remaining call with the tokenised dialog/banner component and add focused tests for default action and keyboard focus. | No modal call remains outside startup-failure handling unless an explicit acceptance test permits it. |
| Repository status documents can drift from live HEAD | Verified in this inspection | Update [docs/STATE.md](./STATE.md), [docs/PLAN.md](./PLAN.md), [docs/MVP_CHECKLIST.md](./MVP_CHECKLIST.md), and evidence counts only after a recorded verification command. | The live branch/hash and current test evidence match the source of truth. |
| No license file is present | Verified | Ask the owner which license policy is intended, add a conventional `LICENSE`, and update package and notice metadata consistently. | A standard license text and its SPDX identifier, if applicable, are present. |

Closed since 2026-12-04: V2/V4 were fixed by PR #104, V6/V7/V9 by PR #106, and V10 was not
reproduced. Those two rows were removed on 2026-12-09 instead of being left to look open. The
Settings "Acceptance checker" card now says it runs the command the person configures, and the
100%/150% captures were viewed on 2026-12-09; whether that feature ships at all remains the owner's
call. The repair-loop plan is `docs/repair-loop-next-plan.md`.

## Risks and mitigations

| Risk | Impact | Mitigation now | Remove risk by |
| --- | --- | --- | --- |
| Wrong desktop target or stale UI element | Mutating or typing in the wrong application or control | Resolve by unique target, recheck the active window and bounds, refuse ambiguous matches, and require explicit approval. | Complete real-desktop smart-replay verification across changed position, changed list order, moved window, and focus loss. |
| Keyboard or pointer action is misreported | User believes a step ran when it did not | Keep step evidence, separate observed-only steps, verify postconditions where supported, and stop on a failed target. | Require target and postcondition evidence for every mutating step before reporting success. |
| Kill switch fails outside the foreground desktop | A live run cannot be cancelled | Keep the visible Stop control, run cancellation on the Qt service path, and document low-level-hook limitations. | Repeat a physical kill-switch test on supported Windows builds and use only evidence that includes cancellation status and no leftover windows. |
| Start menu, taskbar or custom-drawn controls are unstable | Replay finds a wrong or nonexistent element | Fail closed, avoid coordinate-only desktop steps, and classify shell/custom surfaces as unreliable. | Add only stable, verified descriptors; document unsupported surfaces and expose no promising fallback. |
| Recording captures sensitive text or UI state | Password or personal information leaves the local machine | Keep password fields out of descriptors, redact event metadata, make cloud providers opt-in, and store recordings under the Once data folder. | Add deletion/review tests, secret scans, and a privacy review for every exported evidence bundle. |
| Network or cloud integration changes the local-first guarantee | Data leaves the machine without consent | Keep AI/cloud integrations disabled by default and use explicit provider activation and consent; no replay-time model decision. | Complete a consent audit and verify that default configuration makes no network call. |
| Coding-agent proposal is stale or ambiguous | A proposal, diff or approval is applied to the wrong revision | Require branch, tip, diff and review identity checks; merge only by fast-forward; never push or merge without human approval. | Finish pre-approval worktree verification and test changed-base/repository races as hard failures. |
| Verifier command is too broad or output is unsafe | Arbitrary code or secrets are executed or transmitted | Keep exact argv templates, a timeout, one controlled input placeholder, bounded output tails, and redacted evidence. | Add allowlist fuzz tests and a production configuration review for every checker. |
| SQLite or workflow write is interrupted | History or workflow becomes corrupted or a partial draft replaces valid data | Keep SQLite transactions, use unique temporary siblings for workflow/recording writes, and refuse traversal/symlink escape. | Run interruption/failure-injection tests and document backup/recovery behavior. |
| Evidence and status text expose internal identifiers | UI becomes confusing or leaks implementation detail | Use friendly names and plain status text; keep raw IDs in details or diagnostics. | Add snapshot and token tests that reject workflow IDs, step IDs, enum names, and stack traces in normal UI text. |
| UI is unreadable or clipped at supported sizes | Actions are missed or overlap controls | Keep one button system, central tokens, geometry tests, app-window screenshots, and 960/1600 px layout checks. | A person reviews real app-window captures at 100% and 150% before release; CI blocks clipping and overlap regressions. |
| Packaging carries incompatible native dependencies | App fails on another Windows machine | Pin exact runtime and development versions and avoid undeclared imports. | Test a clean virtual environment and the packaged executable on Windows 10 and 11, with no development Python on PATH. |
| Stale status documents mislead users or reviewers | A shipped build is overstated | Apply the repository docs-versus-code rule: tests and source win over historical claims. | Add a state-generation or CI guard that compares advertised status with named verification evidence. |
| No license blocks reuse decisions | Users cannot know whether or how they may use the software | Label the repository as all-rights-reserved until a decision is made. | Owner approves and adds a license before any public distribution or third-party reuse. |
| Dependencies or environment versions drift | Development and packaged behavior become inconsistent | Pin all manifests and use the pinned Python 3.12 toolchain. | Add clean-environment installation and lockfile/import verification to CI. |

## Immediate priority

1. Confirm A5 scope, owner-policy decisions, independent reviewers, Windows
   machines and interview availability before committing to the 10-day plan.
2. Run G2 and G3 from their run sheets on a fixed candidate head; neither the
   owner-authored PRs nor fake harnesses satisfy independent real-desktop proof.
3. Run G4 on Calculator through the generic harness and record the independent
   repeat.
4. Open and review the prepared integration-to-main release PR with a
   collaborator as author; document migration 2 and its backup/rollback behavior.
5. Record interview sample size and the G5 decision. If interviews do not
   happen, leave demand unknown.
6. Update evidence and capability claims only after the corresponding result
   has been reviewed.

## Operating rule

Do not add a new claim to [docs/STATE.md](./STATE.md) until it has a named
automated test or an approved real-desktop evidence file. Do not describe a
failed or missing integration as available, and do not close a gap through a
mock-only test.
