# Pilot requirements — two-week working app

Status: proposed, 2026-11-29. Read-only recovery folder; no tracked file was changed.
Evidence baseline: commit `adb385c438307a725b7072cbbbf95a32e7b21847` (2026-11-26).
Companion documents: `PURPOSE.md`, `CAPABILITY_MATRIX.md`, `PILOT_PLAN.md`, `GUIDELINES.md`.

## 1. What the pilot promises

> Once records what a person does on a Windows desktop and repeats it faithfully, in the order it
> happened. When a target has moved or cannot be identified, Once stops and asks a person to point
> at the right control, remembers the choice, and retries from the failed step.

The pilot is a **working app for the F1 action vocabulary**, not a demo with a fixed script and not
a claim of full fidelity. Any sequence of F1 actions can be recorded and replayed. An action outside
F1 stops the run with a plain message and is never guessed.

The boundary is **applications that expose usable UI Automation metadata**, not a named list of
apps. Notepad, File Explorer, and Calculator are the conformance sample; they are not the product
boundary.

## 2. How to read a requirement

Each requirement has an owner and a proof level. A claim is only valid at the level it was proven.

| Level | Meaning | Example |
| --- | --- | --- |
| **L0** | Unit test with fakes, no real desktop | `tests/test_replay.py` |
| **L1** | Integration with real files or processes, no real desktop interaction | `tests/test_verifier.py` |
| **L2** | Real desktop, driven by a script | `scripts/prove_notepad_flow.py` |
| **L3** | Real desktop, driven through the GUI by a person | the pilot's acceptance runs |
| **L4** | A human checklist, signed and dated | the release checklist |

"Implemented" is not "verified." A P0 requirement is done only when its acceptance test has run at
the stated level and the evidence is linked from `EVIDENCE.md`.

Some acceptance test paths do not exist at the baseline commit (`tests/test_run_path_policy.py`,
`tests/test_pick_mode.py`, `tests/test_repair.py`, `tests/test_safety_class.py`, and others). They are
created by the named task. A path with no file today is a deliverable, not evidence. The tests that
already exist are the baseline named in `GUIDELINES.md` §4.

## 3. P0 — the pilot cannot ship without these

| ID | Requirement | Acceptance test | Level | Owner |
| --- | --- | --- | --- | --- |
| **P0-01** | A person can record an arbitrary sequence of supported actions without writing a script. The order is whatever the person did; there is no fixed step list. | `tests/test_recorder.py::test_arbitrary_click_key_scroll_order_is_preserved`; real run `scripts/accept_notepad.py` records six actions in the order performed | L0 + L3 | U3 |
| **P0-02** | Every recorded action is shown in plain language before approval, and an action Once cannot repeat is marked observation-only, not silently dropped. | `tests/test_review_page.py::test_new_step_kinds_have_plain_sentences`; `::test_observation_only_step_is_marked`; screenshot at 100% and 150% | L0 + L3 | U3 |
| **P0-03** | No desktop mutation runs without a `DesktopApproval` produced by `approve_desktop_workflow`; the fallback path refuses mutating steps instead of bypassing the policy. | `tests/test_run_path_policy.py::test_run_workflow_refuses_type_text`; `tests/test_workers.py::test_worker_refuses_mutating_workflow_without_approval`; `scripts/probe_policy_bypass.py` prints `REFUSED` | L0 + L2 | U2 |
| **P0-04** | The pilot replays the F1 actions: left click, double-click, right-click, type, scroll, the expanded key set, window focus, and close. Each action is a distinct policy entry. | One named test per kind in `tests/test_replay.py` and `tests/test_desktop_engine.py`; `scripts/accept_f1.py` performs each on a real app | L0 + L2/L3 | U2/U3 |
| **P0-05** | A moved or renamed control is re-found by identity clues (automation id, role, name, container, process), not by its old coordinates. If it cannot be identified uniquely, Once stops instead of clicking. | `tests/test_uia_adapter.py::test_a_moved_control_is_found_by_identity`; `::test_a_renamed_control_stops_instead_of_guessing`; real run in Calculator Standard → Scientific | L0 + L2 | U2 |
| **P0-06** | When a target is missing or ambiguous, the run stops, the reason is shown, and the person can point at the right control with `Ctrl+Alt+P`. The pick reads the control under the cursor; it does not click it. | `tests/test_pick_mode.py::test_pick_returns_a_descriptor_without_clicking`; `::test_password_field_is_refused`; `::test_element_without_identity_is_refused`; real run in File Explorer after a rename | L0 + L3 | U3 |
| **P0-07** | Retry starts at the failed step, shows the new target, requires a fresh approval, marks earlier steps as not repeated, and links the failed run, the repair, and the retry in history. | `tests/test_repair.py::test_retry_starts_at_the_failed_step`; `::test_retry_requires_a_fresh_approval`; `::test_history_links_failed_repair_and_retry`; real run | L0 + L3 | U2/U3 |
| **P0-08** | Every step carries a safety class. `REVERSIBLE` actions may run after workflow approval; `DESTRUCTIVE` actions always stop and ask. A click is not automatically destructive, and a delete is never automatically performed. | `tests/test_safety_class.py::test_click_on_save_is_reversible`; `::test_click_on_delete_is_destructive`; `::test_close_after_save_is_reversible`; `::test_close_without_save_is_destructive` | L0 | U2 |
| **P0-09** | Once is local by default. No recording data leaves the machine without a per-use consent dialog that names the provider and the data sent. No consent means the local deterministic provider is used. | `tests/test_consent.py::test_no_consent_never_calls_the_poster`; `::test_consent_calls_the_configured_provider`; `::test_no_key_falls_back_to_local`; `scripts/probe_consent.py` | L0 + L2 | U2/U3 |
| **P0-10** | Every run, step, repair, and approval is persisted and survives a restart. A failed, partial, or cancelled run is reported accurately. | `tests/test_repair.py::test_retry_survives_a_restart`; `tests/test_b1_run_outcomes.py` existing suite | L0 + L1 | U2 |
| **P0-11** | Stop and `Ctrl+Alt+Q` cancel before the next step starts; no further action is performed; the run is reported `CANCELLED`, not `FAILED`. | Existing `tests/test_kill_switch_run.py`; new `tests/test_cancel_f1.py::test_cancel_between_scroll_and_click` | L0 | U2 |
| **P0-12** | Every user-facing failure is plain language: what happened and what to do. No stack traces, internal IDs, or enum names in the UI. | `tests/test_ui_text.py::test_no_internal_tokens_in_visible_text`; screenshot review; `python app.py --diagnose` | L0 + L3 | U3 |
| **P0-13** | A one-folder build launches, runs with an isolated `--data-dir`, and renders a non-blank window. | `dist/Once/Once.exe --smoke-test --data-dir <temp>` exit 0; `--screenshot` non-blank; `tests/test_app_entry.py::test_data_dir_flag_isolates_the_database` | L1 + L2 | U1 |

**Owner** means the implementation owner. User 1 independently verifies every P0 at the stated level
and records the evidence; a green test written by the implementer is not a substitute for that
verification.

### P0 acceptance rules

- A P0 row is not done because the code exists. It is done when the named test passes **and** the
  evidence is linked in `EVIDENCE.md` at the stated level.
- P0-04 and P0-05 are not satisfied by fake surfaces alone. At least one real-desktop run is
  required for each action kind.
- P0-07 is the pilot's thesis. If it fails at G3, stop feature work and use the falsification rule
  in `PILOT_PLAN.md` §10.

## 4. P1 — pilot if time allows, never at the cost of P0

| ID | Requirement | Acceptance test | Why it is not P0 |
| --- | --- | --- | --- |
| **P1-01** | Drag and drop: record a press, a bounded move path, and a release; replay it with a target-verified start and end. | `tests/test_drag.py`; real run in File Explorer | High risk, needs a separate policy and a clear cancel path |
| **P1-02** | Menu navigation and file dialogs as explicit, reviewable steps rather than incidental clicks. | `tests/test_menu_step.py`; real save-dialog run | UIA already exposes them as clicks; a dedicated step is polish |
| **P1-03** | Clipboard content capture with consent, redaction, and a storage decision. | `tests/test_clipboard_consent.py` | Secrets risk; needs a product decision first |
| **P1-04** | Guided recording: confirm each target at record time. | `tests/test_guided_recording.py` | Slows recording; not required to prove replay |
| **P1-05** | In-app "needs attention" banner for a workflow whose target changed. | `tests/test_attention_banner.py` | Convenience; the repair panel already reports it |
| **P1-06** | A third app, preferably a harder one (Settings or a Java app). | Conformance run | Breadth after the second app, never before |
| **P1-07** | Confirm a destructive step with the resolved target shown, then continue. | `tests/test_destructive_confirm.py` | Safety design; stopping is the safe default |
| **P1-08** | Coverage report and CI floor for `engine/`, `storage/`, `controller/`. | `pytest --cov` output in the PR | Quality signal, not user value |

## 5. P2 — after the pilot

- Installer, code signing, uninstall, auto-update.
- Vision fallback for canvas and custom-drawn apps.
- Multi-monitor, mixed-DPI, Windows 10 and ARM64 conformance.
- Scheduling and unattended runs behind an explicit policy.
- LLM drafting or ranking, never runtime execution.
- Adapters for apps that expose no UI Automation.

## 6. Out — do not build, do not stub, do not "prepare for"

- Phone app, public launch in two weeks, app-store distribution.
- Runtime LLM execution of actions or code.
- File-management planning, execution, or undo.
- Plugin marketplace, accounts, cloud sync, telemetry.
- Permanent deletion of user data.
- `Win` key combinations, `Alt+F4`, `Alt+Tab`, `Ctrl+Alt+Delete`, or any OS-level combination that
  can lock, sign out, or terminate an unrelated application.
- Clipboard content storage without a written consent and redaction decision.
- Browser automation beyond the existing single case.

## 7. Fidelity tiers

| Tier | Actions | Pilot status |
| --- | --- | --- |
| **F0** | Launch, wait, click (invoke/toggle/select/left-centre), type, small shortcut set, close, inspect, path checks | Implemented; keep |
| **F1** | Left click, double-click, right-click, scroll, expanded keys, window focus, copy/paste shortcut fidelity, close | **Pilot must** |
| **F2** | Drag and drop, dedicated menu/file-dialog steps, clipboard content with consent, multi-monitor | P1/P2 |
| **F3** | Canvas/custom-drawn apps, elevated apps, vision fallback, IME, touch/pen | Later |

### The exact F1 vocabulary

| Action | Recorded as | Replayed as | Bounds |
| --- | --- | --- | --- |
| Left click | `MOUSE_CLICK`, button `LEFT`, click count 1 | `CLICK_UI_ELEMENT` | Existing policy |
| Double-click | `MOUSE_CLICK`, button `LEFT`, click count 2 | `DOUBLE_CLICK_UI_ELEMENT` | Two clicks within the system double-click time and 4 px |
| Right-click | `MOUSE_CLICK`, button `RIGHT` | `RIGHT_CLICK_UI_ELEMENT` | One click; menu item selection is a separate left click |
| Scroll | `SCROLL`, direction, notches | `SCROLL_UI_ELEMENT` | 1–10 notches per step |
| Type | `TEXT_INPUT` | `TYPE_TEXT` | 500 characters |
| Existing shortcuts | `KEY_PRESS`, key in the current allowlist | `PRESS_SHORTCUT` | Existing allowlist |
| Expanded keys | `KEY_PRESS`, normalized combo | `PRESS_KEYS` | One key plus up to three modifiers; named keys and F1–F12; no `Win` |
| Window focus | `WINDOW_FOCUS` | `FOCUS_WINDOW` | Title and/or process; ambiguous fails closed |
| Close | `WINDOW_CLOSE` | `CLOSE_APPLICATION` | Only an app this run launched |
| Copy/paste | `KEY_PRESS`, `ctrl+c` / `ctrl+v` | `PRESS_SHORTCUT` | Shortcut only; clipboard content is never stored |

### What is not in F1

Drag, scroll momentum, pen/touch, IME composition, canvas coordinates, clipboard content, `Win`
combinations, elevated apps, and any action that cannot be described as one of the rows above.

## 8. What the pilot may and may not claim

**May claim:**

- A person can record an arbitrary sequence of F1 actions and replay it.
- A moved control is re-found by identity or the run stops.
- A missing control is repaired by pointing, and retry resumes at the failed step.
- Every claim has evidence at a named level.

**May not claim:**

- "Everything the user does is repeated." F2 and F3 actions are not in the pilot.
- "Works with every app." The boundary is UIA-capable apps.
- "Fully automatic." A human approves, and a human repairs.
- "Production-ready." No installer, signing, support, or clean-machine proof.

The distinction is the point. The current repository already contains a mismatch between the
product story and the proof. The pilot must not repeat it.

## 9. Change control

- A new P0 requires the owner's written approval and a named acceptance test.
- A new action kind requires: an event field or kind, a workflow step kind, a policy entry, an
  executor implementation, a safety class, a review sentence, and tests for the success and refusal
  paths. All six are one change, not six.
- Removing a P0 requires a dated decision in `docs_recovery/DECISIONS_PILOT.md` and an entry in
  `KNOWN_LIMITS.md`.
- The interface contract in `PILOT_PLAN.md` §5 is frozen at G0. A change needs both owners and a
  note in the daily log.

## 10. Evidence index to create

| File | Contents |
| --- | --- |
| `docs_recovery/EVIDENCE.md` | One row per P0: test name, command, result, level, date, commit |
| `docs_recovery/evidence/` | Logs, JSON run reports, app-window screenshots (under 300 KB each) |
| `docs_recovery/KNOWN_LIMITS.md` | Every action and app that does not work, with the exact failure |
| `docs_recovery/DEMAND.md` | Interview notes and the demand decision |
| `docs_recovery/PILOT_REVIEW.md` | Gate results and the go/no-go decision |
| `docs_recovery/DAILY_LOG.md` | Append-only daily record: verified, not verified, next |
| `docs_recovery/DECISIONS_PILOT.md` | Dated decisions: question, choice, reason, owner |
| `docs_recovery/DEMO.md` | The ten-minute demo, step by step, with the expected result |
