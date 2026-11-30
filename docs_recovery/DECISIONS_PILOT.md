# Pilot decisions

Append-only record of decisions made during the pilot. Source for D-S1…D-S8:
`SAFETY_NOTE.md` §2026-11-29. "Not implemented" means the decision is a task assignment, not a
claim about the code at commit `adb385c`.

## 2026-11-29 — safety decisions D-S1 to D-S8

| ID | Decision | Owner | Gate | Test | Status |
| --- | --- | --- | --- | --- | --- |
| D-S1 | `run_workflow` refuses mutating steps; `run_desktop_approved` is the only mutating path | U2 | G1 | `tests/test_run_path_policy.py` | Not implemented |
| D-S2 | `analyze_recording` defaults to `allow_cloud=False`; per-use dialog names provider, endpoint and data; choice not persisted | U2 backend, U3 dialog | G1/G4 | `tests/test_consent.py`, `tests/test_consent_ui.py` | Not implemented |
| D-S3 | Every step has a safety class: clicks/typing/launching reversible after approval; delete-like actions destructive; scroll/focus read-only | U2 | G1 | `tests/test_safety_class.py` | Not implemented |
| D-S4 | Repair produces a new workflow; retry calls `approve_desktop_workflow` again; a changed fingerprint invalidates the override | U2 engine, U3 UI | G3 | `tests/test_repair.py::test_retry_requires_a_fresh_approval` | Not implemented |
| D-S5 | Pick with `Ctrl+Alt+P` while hovering; read the element, never click it; refuse passwords, unidentifiable elements and Once's own window | U3 | G3 | `tests/test_pick_mode.py` | Not implemented |
| D-S6 | No mid-run question dialog; stop with a plain reason and repair from the panel | U3 panel, U2 engine | G3 | scripted repair run | Not implemented |
| D-S7 | A new action kind needs recorder field, step kind, policy entry, executor, safety class, review sentence, plus success and refusal tests | U2 + U3 | every F1 gate | per-kind tests | Not implemented |
| D-S8 | Approved desktop runs use the resolver by default; `ONCE_SMART_REPLAY=0` is the kill switch | U2 | G2 | `tests/test_smart_replay_wiring.py` | Not implemented |

D-S8 has a prerequisite: fix the missing descriptor and the process-clue defect before enabling the
resolver. Turning it on first would stop every step for the wrong reason.

## 2026-11-30 — role assignment

- **Question:** which collaborator owns User 2 and which owns User 3?
- **Choice:** User 2 = `@AzerNaouai` (engine, resolver, replay, policy); User 3 = `@Hedi-Choukeni`
  (recorder, review/repair UI, history). User 1 remains `@medamineessid`.
- **Reason:** owner decision; recorded in `PILOT_PLAN.md`, `GUIDELINES.md`, and both task lists.

## 2026-11-30 — publication and verification handling

- **Question:** how do collaborators see the decisions and their own task lists?
- **Choice:** publish `docs_recovery/` on branch `docs/pilot-recovery-package` via PR #40; do not
  push directly to `main`; do not use the merge bypass while review is required.
- **Reason:** shared visibility with review; branch protection requires one approving review.
