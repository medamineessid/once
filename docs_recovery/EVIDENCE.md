# Evidence index — pilot

A P0 is complete only when the named test passes **and** a proof artefact is linked here at the
stated level (L0 unit, L1 persistence, L2 controlled/scripted run, L3 real desktop). A green test
written by the implementer is not a substitute for User 1's independent check.

No P0 is ticked yet. "Not started" means no proof artefact has been linked.

| ID | Level | Status | Proof artefact | Verified by | Notes |
| --- | --- | --- | --- | --- | --- |
| P0-01 | L0 + L3 | Not started |  |  | Arbitrary action order recorded and replayed |
| P0-02 | L0 + L3 | Not started |  |  | Plain-language review; observation-only marker |
| P0-03 | L0 + L2 | Not started |  |  | No mutation through the fallback path |
| P0-04 | L0 + L2/L3 | Not started |  |  | F1 action vocabulary, each with a real result |
| P0-05 | L0 + L2 | Not started |  |  | Moved control found by identity or stops |
| P0-06 | L0 + L3 | Not started |  |  | `Ctrl+Alt+P` pick reads without clicking |
| P0-07 | L0 + L3 | Not started |  |  | Failed run -> repair -> retry, linked in history |
| P0-08 | L0 | Not started |  |  | Safety classes, including destructive refusal |
| P0-09 | L0 + L2 | Not started |  |  | No cloud call without per-use consent |
| P0-10 | L0 + L1 | Not started |  |  | Runs and repairs survive a restart |
| P0-11 | L0 | Not started |  |  | Cancel before next step; run reported CANCELLED |
| P0-12 | L0 + L3 | Not started |  |  | Plain failure text; no internal IDs in the UI |
| P0-13 | L1 + L2 | Not started |  |  | One-folder build with an isolated data directory |

## Gate results

| Gate | Called | Result | Evidence |
| --- | --- | --- | --- |
| G0 | Not called | Prepared; collaborator confirmation pending | `DAILY_LOG.md` 2026-11-30 |
| G1 | Not called | Failing baseline recorded, not accepted | `evidence/safety-probe-baseline.log` |
| G2 | Not called | — |  |
| G3 | Not called | — |  |
| G4 | Not called | — |  |
| G5 | Not called | — |  |

## Harness readiness (not gate evidence)

`scripts/accept_*.py` were run only with `--fake` on 2026-11-30. Those reports carry
`acceptance_claim: false` and prove the harness wiring, not any product feature. No P0 row above
is ticked from a fake run. See `DAILY_LOG.md` 2026-11-30 (U1-4) for the exact verdicts.

