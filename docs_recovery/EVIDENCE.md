# Evidence index — pilot

A P0 is complete only when the named test passes **and** a proof artefact is linked here at the
stated level (L0 unit, L1 persistence, L2 controlled/scripted run, L3 real desktop). A green test
written by the implementer is not a substitute for User 1's independent check.

P0-09 has both levels linked. P0-03 has the L2 probe and the named tests, but stays Partial because
User 1 wrote the fix and cannot independently review it. P0-08 has its four contracted tests, but
the classifier fixes are owner-authored, so it is Partial until User 2 reviews them. "Not started"
means no proof artefact has been linked.

| ID | Level | Status | Proof artefact | Verified by | Notes |
| --- | --- | --- | --- | --- | --- |
| P0-01 | L0 + L3 | Not started |  |  | Arbitrary action order recorded and replayed |
| P0-02 | L0 + L3 | Not started |  |  | Plain-language review; observation-only marker |
| P0-03 | L0 + L2 | Partial | `evidence/g1-policy-probe.log` (L2 probe green); `evidence/integration-88b0ea2.log` (post-merge rerun) | User 1 wrote the fix and ran the probes; independent review pending | No mutation through the fallback path |
| P0-04 | L0 + L2/L3 | Not started |  |  | F1 action vocabulary, each with a real result |
| P0-05 | L0 + L2 | Not started |  |  | Moved control found by identity or stops |
| P0-06 | L0 + L3 | Not started |  |  | `Ctrl+Alt+P` pick reads without clicking |
| P0-07 | L0 + L3 | Not started |  |  | Failed run -> repair -> retry, linked in history |
| P0-08 | L0 | Partial | `tests/test_safety_class.py` (the four contracted names) | User 1 ran the tests; classifier fixes are owner-authored, so User 2 review is pending | Safety classes, including destructive refusal |
| P0-09 | L0 + L2 | Passed | `evidence/consent-probe-u3.log` (L2) and the three contracted tests in `tests/test_consent.py` (L0) | User 1 ran the probe and the three tests | No cloud call without per-use consent |
| P0-10 | L0 + L1 | Not started |  |  | Runs and repairs survive a restart |
| P0-11 | L0 | Not started |  |  | Cancel before next step; run reported CANCELLED |
| P0-12 | L0 + L3 | Not started |  |  | Plain failure text; no internal IDs in the UI |
| P0-13 | L1 + L2 | Not started |  |  | One-folder build with an isolated data directory |

## Gate results

| Gate | Called | Result | Evidence |
| --- | --- | --- | --- |
| G0 | Not called | Prepared; collaborator confirmation pending | `DAILY_LOG.md` 2026-11-30 |
| G1 | Not called | Both probes pass; fix is owner-authored, so independent review is required before the call | `evidence/g1-policy-probe.log`, `evidence/consent-probe-u3.log` |
| G2 | Not called | — |  |
| G3 | Not called | — |  |
| G4 | Not called | — |  |
| G5 | Not called | — |  |

### G1 authorship note (2026-12-01)

User 2 had no branch, PR, or comment on the pilot when this was written. To unblock G1, User 1
added the fallback refusal in `controller/service.py` (application service, not engine, recorder,
or UI) and the two contracted tests. Both probes now pass. Because the fix was not written by
User 2, G1 stays **not called**: User 2 or the human owner must read the diff and independently
run the probes before acceptance. The tests are not a substitute for that review.

### P0-08 classifier note (2026-12-02)

User 2's branch added `engine/safety.py::classify_safety`, but it classified every click as
`REVERSIBLE`, so a click on **Delete** would have run after workflow approval. The four test names
contracted in `PILOT_REQUIREMENTS.md` did not exist either. User 1 replaced the decision table with
the one in `PILOT_PLAN.md` §5.5, added `tests/test_safety_class.py` with the four contracted names
plus localized labels, unsaved closes and delete keystrokes, and left the class on the approved
step. P0-08 stays **Partial** until User 2 reads the diff and confirms the table is what the
recorder should produce.

Two further classifier gaps were found on 2026-12-02/03 and belong to the same review: #57
(`RawDraftAction.source_event` is ignored) and #60 (every `PRESS_KEYS` combination is
`DESTRUCTIVE`, including `ctrl+c`). Both have reproductions and are assigned to User 2.

### P0-09 test-name alignment (2026-12-01)

User 3's behaviour and tests were correct, but the three names contracted in `PILOT_REQUIREMENTS.md`
did not exist on his branch. To close the contract without changing the requirement, User 1 renamed
two of his tests and added the missing no-key case in `tests/test_consent.py`. Behaviour did not
change; the three contracted commands now pass. User 3 may rename them back only together with a
contract change agreed by both owners.

## Harness readiness (not gate evidence)

`scripts/accept_*.py` were run only with `--fake` on 2026-11-30. Those reports carry
`acceptance_claim: false` and prove the harness wiring, not any product feature. No P0 row above
is ticked from a fake run. See `DAILY_LOG.md` 2026-11-30 (U1-4) for the exact verdicts.

`scripts/accept_f1.py` still reports `NOT_READY`, now for a narrower and accurate reason: the five
step kinds validate, but the desktop provider has no `focus_window`, `double_click_element`,
`right_click_element`, `scroll_element`, or `press_keys` method yet. A step kind existing is not the
same as a capability that can run.

### Integration verification 2026-12-03 (`0c6f3f3`, not gate evidence)

- Full suite: `1179 passed, 5 skipped in 710.31s`, exit 0. Skips: two real-desktop, two symlink,
  and the opt-in smart-replay test (`ONCE_REAL_DESKTOP` unset).
- `probe_policy_bypass.py` -> `REFUSED`, exit 0.
- `probe_consent.py` -> `0 network calls / 1 network call`, exit 0.
- Fake harnesses: `accept_notepad` PASS, `accept_second_app` PASS, `accept_f1` NOT_READY,
  `accept_repair` NOT_READY; all carried `acceptance_claim: false`.
- PR #62 integrated User 2's UIA window-target fix and opt-in smart-replay test. PR #63 integrated
  User 3's app-wide visible-text token check. No real desktop was run and no gate was called.
- Output: `evidence/integration-0c6f3f3.log`.

