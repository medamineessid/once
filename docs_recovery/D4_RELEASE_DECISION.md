# D4 release and go/no-go decision — 2026-12-17

Status: recorded, 2026-12-17; G3 **Passed 2026-12-22** on `421070b` and **Passed 2026-12-29** on `ad54891`; G4 withdrawn; G5 DEFER; release DEFER (2026-12-22 decision and 2026-12-29 update below; PR #112 conflicts resolved 2026-12-29, merge not made)
Last verified: 2026-12-29 · frozen code `ad54891` (`ad548918de213dd283a82813158cd58f937bcb20`, last code commit `c87bdf4`; supersedes `421070b`, `6585635`, `e3e6c70`, `fed15d9`, `1ef35e1` before any gate run; no code after `ad54891`; docs after it are docs-only)
Owner: User 1 (owner)

> **2026-12-26 update:** the freeze moved to `ad54891` for G2 because `421070b` cannot finish the
> G2 sheet. This decision is unchanged: G2 not called, G3 **Passed 2026-12-22** on `421070b`
> only, G4 withdrawn, G5 DEFER, release **DEFER**, PR #112 open and DIRTY. Revisit after a read
> G2 record and a G5 decision; if the release includes code after `421070b`, decide whether a
> G3 re-run on `ad54891` is needed.

This is the written D4 decision required by `docs_recovery/GATE_SPRINT_PLAN.md`
rule 8 ("the floor rule"). It records what happened in the four-day sprint
window (2026-12-14 → 2026-12-17), not a product-readiness claim.

## Decisions

### G5 — DEFER

- Participants observed: **0** (threshold: at least 3 who did not write code).
- No G5 session was run in the sprint window. The G5 decision pack
  (`docs_recovery/G5_DECISION_PACK.md`) was not filled in.
- By the fixed thresholds in that pack, fewer than three participants is
  **DEFER**. G5 remains **not called**; the reason is "no independent
  participants observed".

### Release to `main` — DEFER

- PR #112 (`pilot/integration` → `main`) stays open and **unmerged**.
- Reason: G2, G3 and G4 have no record from an independent runner, G5 is
  deferred, and the release PR has not been re-cut on the current head.
- The first `main` release (G1, PR #86) is unaffected.

### Conditions to revisit the release decision

All of these must hold before #112 is merged. No exception is made to hit a
date.

1. **Met 2026-12-17:** PR #111 has an APPROVE review from User 3
   (`@Hedi-Choukeni`, UI half) per `docs/REVIEW_PR111.md` and is merged
   (`fed15d9`); User 2's audit half was not reviewed before merge. The release
   PR then carries it.
2. G2 and G3 each have a record from an independent runner, read by the owner,
   with the gate rows updated. G4 is run or explicitly recorded as deferred.
3. PR #112's head is up to date and CI, SonarCloud and pr-guards are green.
4. The owner gives the code-owner approval on #112.
5. A new decision paragraph is added below, signed and dated.

## Gate state at the close of the sprint

| Gate | State | Reason |
| --- | --- | --- |
| G0 | Prepared, not accepted | Scope and team agreement recorded in the daily log |
| G1 | **Passed 2026-12-06** | Independent review by User 2 on `4d7dcec`; see `EVIDENCE.md` |
| G2 | **Not called** | No independent runner posted a record |
| G3 | **Not called** | No independent runner posted a record |
| G4 | **Not called** | No independent runner posted a record |
| G5 | **Not called** | DEFER: 0 participants observed |

## What was verified on 2026-12-17 (owner checks)

Run on `feat/ui-audit-harness` at `a74e6cd` with `.venv/Scripts/python.exe`.
`git diff --name-only 1ef35e1..HEAD` has **0** files under `engine/`,
`controller/`, `ui/`, `storage/`, `integrations/` or `tests/`, so the frozen
code hash `1ef35e1` still describes the code under test.

- Full suite: `.venv/Scripts/python.exe -m pytest -q` ->
  `1395 passed, 6 skipped in 161.60s` (exit 0). The 6 skips include the
  opt-in `ONCE_REAL_DESKTOP=1` tests and the symlink test.
- Lint: `.venv/Scripts/ruff.exe check .` -> `All checks passed!`;
  `ruff format --check .` -> `401 files already formatted`.
- UI audit (offscreen, 100%): `scripts/ui_audit.py --scale 100 --offscreen` ->
  `{"scale": 100, "findings": 0, ...}` (exit 0).
- G1 mechanical harness: `scripts/g1_review.py` -> policy-bypass probe
  `REFUSED`/PASS, consent probe `0 network calls / 1 network call`/PASS.
- Fake acceptance harnesses: `accept_repair.py`, `accept_second_app.py`,
  `accept_notepad.py`, `accept_f1.py` with `--fake` -> each reports
  `"status": "PASS"` and `"acceptance_claim": false`. These are wiring checks
  only and are **never gate evidence**.

Not checked in this session: a real Windows desktop run, any gate sheet, or
PR #112's CI on a new head (its head has not changed yet).

### Owner pass later on 2026-12-17 (`fed15d9`)

User 3 (`@Hedi-Choukeni`) APPROVED PR #111 on `fea2d6c` (UI half; the audit
half of `docs/REVIEW_PR111.md` was not reviewed). The owner merged #125
(`3806634`), #126 (`64fc8a3`) and #111 (`fed15d9`) into `pilot/integration` and
re-froze the gate sheets at `fed15d9`, because no gate run had been made on
`1ef35e1`. On `fed15d9`:

- Full suite: `.venv/Scripts/python.exe -m pytest -q` ->
  `1409 passed, 6 skipped in 158.51s` (exit 0).
- Lint: `.venv/Scripts/ruff.exe check .` -> `All checks passed!`;
  `ruff format --check .` -> `412 files already formatted`.
- UI audit (offscreen, 100%): `scripts/ui_audit.py --scale 100 --offscreen` ->
  `{"scale": 100, "findings": 0, ...}` (exit 0).
- G1 harness exit 0 (`REFUSED`; `0 network calls / 1 network call`); all four
  `accept_*.py --fake` -> `PASS`, `acceptance_claim: false`.
- `grep -rn "Calculator" --include=*.py engine integrations controller storage recorder` -> no matches.

These are owner checks only; no gate was called and G2–G5 remain **not called**.

## Why the gates were not called

The sprint rules say a gate is called only from a reviewed real-desktop record
made by a person who did not author the code under test. The owner's
AI-assisted commits count as the owner's authorship, so the owner cannot run
G2–G5 as evidence. No such record was posted by User 2, User 3 or any other
independent person in the window. A fake run was not substituted.

## What stays ready for the next window

- Run sheets `docs/RUN_SHEET_G2.md`, `docs/RUN_SHEET_G3.md` and
  `docs/RUN_SHEET_G4.md` (and `tasks/TASK-025.md` / `TASK-026.md`) name the
  re-frozen hash `6585635` and the detached checkout command. Read the active sheet
  and brief from the docs head on `origin/pilot/integration`, not from the checked-out
  frozen tree (`docs_recovery/GATE_FREEZE.md`); issue #132 closed 2026-12-21.
- **Acceleration plan (2026-12-21):** `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`
  runs G2 and G3 in parallel, G4 after G2, and G5 recruitment/sessions after the G2
  record is read; hard stop 18:00 on 2026-12-22.
- The review queue is `docs_recovery/REVIEW_QUEUE_2026-12-17.md`.
- PR #122 salvaged `docs/feasibility-study.md` and `docs/pilot-review.md`
  under TASK-027; PR #110 is closed as superseded.
- **Successor plan (2026-12-18):** `docs_recovery/NEXT_WINDOW_PLAN.md` — Users 2 and 3
  take the remaining work for the 5-day window 2026-12-18 → 2026-12-22 (G2/G3/G4 runs,
  G5 sessions, PR #112 upkeep). The owner reads records, updates the gate rows and
  makes the decision. This decision stays **G5 DEFER, release DEFER** until then.

## Next actions and owners

| Action | Owner | Date (accelerated window) |
| --- | --- | --- |
| Run G2 from `421070b`, post the record on PR #112 | User 2 | 2026-12-22 (no record posted as of 13:48 UTC) |
| Run G3 from `421070b` in parallel, keep PR #112 fresh, post the record on PR #112 | User 3 | 2026-12-22 (record posted 12:45 UTC; **G3 Passed 2026-12-22**) |
| G4 withdrawn: no eligible independent runner (owner decision 2026-12-21); Calculator harness Windows 10 `CalculatorResults` mismatch recorded as a harness defect | — | recorded 2026-12-21 |
| Recruit now; observe ≥3 G5 participants (people who wrote no code) after G2 is read | Users 2/3; owner reads rows | 2026-12-21 → 14:00 on 12-22 |
| Read records, update gate rows/`EVIDENCE.md`, approve #112 if conditions hold, write decision | User 1 | within 2 hours of each record; final by 17:00 on 12-22 |

## Revisit log

- 2026-12-17 — initial decision: G5 DEFER, release DEFER.
- 2026-12-17 (later) — #114 merged as `bb2f645` after the owner wording fix `2cc79ca`; #111 merge
  conflict with `pilot/integration` cleared (`980457f`). Release stays **DEFER**: no G2/G3
  record and no collaborator review of #111 yet.
- 2026-12-17 (final) — #123 (`ce1025d`) and #124 (`f0b3615`) merged after review; #111 merged the
  latest integration docs (`f3fc710`) and waits for a collaborator review. Release still
  **DEFER**.
- 2026-12-17 (closing pass) — User 3 approved PR #111 (UI half); #125, #126 and #111 merged into
  `pilot/integration` (`fed15d9`). Gate sheets re-frozen at `fed15d9`; suite `1409 passed, 6 skipped`.
  Condition 1 met; conditions 2–5 still open, so release stays **DEFER** and G2–G5 stay **not called**.
- 2026-12-17 (UI polish) — PR #129 (`e3e6c70`) merged: checkbox border/check mark, high-DPI icon
  DPR clipping, EmptyState action width, empty Details canvas. Suite `1412 passed, 6 skipped`; real-Windows
  UI audit `total: 0`; 12 captures viewed. Gate sheets re-frozen at `e3e6c70`; no gate was called,
  so release stays **DEFER** and G2–G5 stay **not called**.
- 2026-12-18 — Users 2 and 3 proposed to take the remaining work because the contribution is
  uneven; the owner accepted. New 5-day handover window 2026-12-18 → 2026-12-22
  (`docs_recovery/NEXT_WINDOW_PLAN.md`): Users 2/3 run G2/G3/G4, book/observe G5 sessions, keep
  PR #112 fresh; owner reads records, updates the gate rows and decides. No gate was called, so
  the decision stays **G5 DEFER, release DEFER**.
- 2026-12-21 — Owner-authored PR #134 (`6585635`, merged as `414415c`) fixed the G3 dry-run
  blockers and added the read-only evidence helper (`tasks/TASK-029.md`). Checks on `6585635`:
  suite `1436 passed, 6 skipped`; Ruff clean; four fake harnesses `PASS` with `acceptance_claim:
  false`; policy probe `REFUSED`; consent probe `0 network calls / 1 network call`; `g1_review.py`
  exit 0; `app.py --diagnose` exit 0; owner 100% app captures of editor/repair viewed. Freeze and
  active gate docs moved together to `6585635`; acceleration plan
  `docs_recovery/ACCELERATION_PLAN_2026-12-21.md` issued; PR #112 refreshed and announced. No
  gate was called; decision stays **G5 DEFER, release DEFER** and G2–G5 stay **not called**.
- 2026-12-22 — PR #141 moved the freeze to `421070b` after #139 (QA Framework) and #140 (G3
  editor safety fix). User 3 posted the G3 record on PR #112 at 12:45 UTC on `421070b` (corrected
  13:31 UTC: local suite `1655 passed, 6 skipped`); owner read and **G3 Passed 2026-12-22**.
  G4 is withdrawn (no eligible independent runner; owner decision 2026-12-21). No G2 record and 0
  G5 participants; the G5 "G2 record read" precondition is unmet. PR #112 head `1efa211` is green
  on CI, pr-guards and SonarCloud. Decision stays **G5 DEFER, release DEFER**; conditions 2, 4
  and 5 remain open (condition 5 written in the 2026-12-22 decision below).
- 2026-12-29 — Owner read User 3's G3 re-run record on `ad54891` (PR #112 comment
  `8094645958`, 2026-12-26) and called **G3 Passed 2026-12-29 on `ad54891`**; the 2026-12-22 pass
  on `421070b` stays history. Owner answer on G5 observer eligibility (`8068234493`): User 3
  cannot observe P3–P4 sessions (User 3 wrote the recorder and recording flow the session uses);
  no other eligible team observer exists; G5 stays **Not called — DEFER** (0 participants). G2
  still has no record; PR #112 is DIRTY on `README.md`, `docs/README.md` and
  `docs/ai_engineering_log.md`; release stays **DEFER**.

### 2026-12-29 (later) — PR #112 conflicts resolved; release still DEFER

- **Cause:** `main` `b1bc1a0` (PR #151 README refresh) changed `README.md`,
  `docs/README.md` and `docs/ai_engineering_log.md` after the branch point, so PR #112 was
  `DIRTY` (three conflicts).
- **Fix:** merged `origin/main` into `pilot/integration` (`0b4fc57`): kept `main`'s refreshed
  `README.md`; kept the pilot `docs/README.md` line and added `CONTRIBUTING.md`; put `main`'s
  2026-12-23 log entry first and appended the pilot entries after it. Docs only; no product
  code; frozen code head stays `ad54891`; log prefix check PASS against `origin/main`.
- **Owner instruction:** the owner said he bypasses peer review for PR #112. No owner
  code-owner approval review is posted on #112 here; the release decision does not change.
- **Release — DEFER.** Condition 2 is still open (G2 has no record). Conditions 4 and 5 remain
  open (no owner approval on #112; no new release decision paragraph).

## 2026-12-22 decision (close of the 5-day window; hard stop 18:00)

Written by User 1 (owner), 2026-12-22. This records the window close and claims no more than
the records support.

### G3 — PASS (called 2026-12-22)

- Record: PR #112 comment by User 3 (`@Hedi-Choukeni`), 2026-12-22 12:45 UTC, on frozen head
  `421070b`; correction 13:31 UTC (local suite `1655 passed, 6 skipped`, matching the baseline).
- Owner read on 2026-12-22: head matches (`git log -1 --oneline 421070b`); code head unchanged
  (docs-only diff since `421070b`); all 17 record-template lines complete; `accept_repair.py
  --fake` PASS with `acceptance_claim: false`.
- Values: baseline run `ba73c888` SUCCEEDED; renamed-target run `0003305e` FAILED with the exact
  control-not-found message; repair retry `96536fbd` SUCCEEDED with step 1 `SKIPPED` /
  `Not repeated: completed in an earlier run.` and `override_applied=step-2`; own-window and
  password refusals quoted; restart restore and stale-target refusal verified.
- Independence basis: User 3 did not author the repair panel, repair backend, pick mode, override
  storage or history UI (owner-authored `d753fbb`, `08fc3d7`, `7d46884`, `57bf7cf`, `6585635`).
  User 3 authored `d9699ca` (`_validate_approved_overrides` in `controller/service.py`), an
  approved-override safety guard in the shared approval gate, not the repair behaviour under
  test. The owner accepts this basis and calls G3 PASS.
- Limitation: only one control was pointed at; G2's external-application tour is separate.

### G2 — not called

- No record from User 2 was posted before the window close. No gate result exists. Issue #96
  stays open until an independent real-desktop `Edit` run.

### G4 — withdrawn (not called)

- Owner decision 2026-12-21: no eligible independent runner (all three team members authored
  files on the tested launch/click/inspect/close path; the owner cannot self-clear). The
  Calculator harness also has a Windows 10 `CalculatorResults` mismatch recorded as a harness
  defect.

### G5 — DEFER

- Participants observed: 0 (threshold: at least 3 who did not write code). The "G2 record read"
  precondition is also unmet. No session ran.

### Release to `main` — DEFER

- PR #112 (`pilot/integration` -> `main`) stays open and unmerged. Condition 1 holds (#111
  merged); condition 2 is not met (G3 is read and passed, but G2 has no record; G4 is deferred in
  writing); condition 3 holds (head `1efa211`: CI pass, pr-guards pass, SonarCloud quality gate
  passed); condition 4 (owner approval) is not given; condition 5 is this paragraph.
- Conditions 2, 4 and 5 remain open. No admin merge.

### Gate state at the 2026-12-22 window close

| Gate | State | Basis |
| --- | --- | --- |
| G0 | Prepared, not accepted | Scope recorded in the daily log |
| G1 | **Passed 2026-12-06** | Independent review by User 2 on `4d7dcec`; see `EVIDENCE.md` |
| G2 | **Not called** | No record posted |
| G3 | **Passed 2026-12-22** | Independent record on `421070b`, read by the owner |
| G4 | **Not called — withdrawn** | No eligible independent runner |
| G5 | **Not called — DEFER** | 0 participants; G2-read precondition unmet |

## 2026-12-29 update (owner, AI-assisted)

- **G3 — PASS on `ad54891` (called 2026-12-29).** User 3 posted the `docs/RUN_SHEET_G3.md`
  record on PR #112 on 2026-12-26 (comment `8094645958`) on frozen head `ad54891` (head line
  `ad54891 test(docs): accept an explicit no-code-after-freeze statement`). Record: baseline run
  `1da59fec` SUCCEEDED; renamed-target run `544289b1` FAILED with
  `Could not find the 'once-g3-target' listitem in g3-ad54891-run. after 1 attempt(s).`; retry
  `94387490` SUCCEEDED with step 1 `SKIPPED` / `Not repeated: completed in an earlier run.` and
  `override_applied=step-2`; own-window and password refusals quoted; restart restore and
  stale-target refusal verified. All template fields are filled. Independence: User 3 did not
  author the repair panel or the retry backend. The 2026-12-22 pass on `421070b` stays history.
- **G5 — observer answer.** Owner answer to User 3's 2026-12-25 question (`8068234493`): a G5
  session uses the recorder and recording flow User 3 authored, and the review/approval/run
  part the owner authored; no team member is an eligible independent observer and the owner
  cannot self-clear. User 3 cannot observe P3–P4 sessions; no session is scheduled; G5 stays
  **Not called — DEFER** (fewer than three participants). A session may run only under an
  observer who wrote no code in this repository, after the owner reads the record.
- **G2 — not called.** Still no record; issue #143 stays open; User 2 posted no daily line on
  2026-12-29.
- **Release — DEFER.** PR #112 stays open and is DIRTY (conflicts in `README.md`,
  `docs/README.md`, `docs/ai_engineering_log.md` against `main` `b1bc1a0`). Condition 2 is still
  open because G2 has no record; condition 4 has no owner approval on #112.

### Gate state at 2026-12-29

| Gate | State | Basis |
| --- | --- | --- |
| G0 | Prepared, not accepted | Scope recorded in the daily log |
| G1 | **Passed 2026-12-06** | Independent review by User 2 on `4d7dcec`; see `EVIDENCE.md` |
| G2 | **Not called** | No record posted |
| G3 | **Passed 2026-12-29** on `ad54891` | Re-run record by User 3 (2026-12-26), read by the owner |
| G4 | **Not called — withdrawn** | No eligible independent runner |
| G5 | **Not called — DEFER** | 0 participants; observer eligibility answered 2026-12-29 |
