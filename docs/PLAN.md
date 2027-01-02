# Once — three-lane team plan (3 weeks)

Status: current
Last verified: 2027-01-02 · owner extended the temporary merge rights on `main` from 2027-01-03 to 2027-01-10 (2026-12-30 owner steps recorded: PR #157 review `REQUEST CHANGES`; PR #154/#155 merged by User 2); document-every-step rule set (TASK-047); PR #112 conflicts resolved; frozen code `ad54891` (last code commit `c87bdf4`; PR #153 merge `943812a`, PR #152 merge `2978378`); `1686 passed, 6 skipped`; G3 **Passed 2026-12-29** on `ad54891`; G4 withdrawn; G2 not called; G5 DEFER; release DEFER; plan `docs_recovery/NEXT_WINDOW_PLAN.md`; balanced lanes in `docs_recovery/BALANCE_PLAN_2026-12-26.md`; standing cross-review and higher daily load in `docs_recovery/REVIEW_QUEUE_2026-12-26.md`
Owner: owner

## Finish line

The demo is the finish line: record once; change the screen (more tabs, wanted result lower in the list); replay finds the right thing or asks, and never clicks wrong. Lane A owns replay semantics; lane B owns what the user sees; lane C owns proof and delivery. A task is DONE only when its brief's acceptance commands have been run and their real output is pasted. No capability is claimed at `real desktop` level without an approved real-PC run.

## Status

Current (2026-12-26): G2 re-frozen at `ad54891` because `421070b` cannot finish the G2 sheet (close always refused, second recording blocked, wait/typing merge missing); G3 **Passed 2026-12-22** on `421070b` only; G4 withdrawn; G2 not called; G5 DEFER (0 participants); PR #112 **DEFER** and open; mypy/mutmut deferred; balanced lanes: G3 re-run on `ad54891` required before release (User 3), #143 clean-PC check, peer reviews both ways, human review of owner work assigned in `docs_recovery/REVIEW_QUEUE_2026-12-26.md` (User 2 8 items, User 3 7 items), two G5 rows each. From 2026-12-28 (TASK-043, owner decision): User 2 and User 3 review each other's work for everything they do, until the owner says stop; daily minimum is two owner-queue verdicts (safety first), one cross-review verdict, one lane gate/blocker step and the daily line on PR #112 by 18:00; coding-agent notice in both task files and `RESUME.md`; not a gate record. From 2026-12-28 (TASK-044, owner decision): the owner stops writing product code and normal docs and keeps the gate role; User 2 and User 3 decide their lane work alone; owner-only items wait for one 60-minute owner window each working day at 17:00; gates first; the fix author never runs that gate. From 2026-12-29 (TASK-045, owner decision): the owner keeps all ownership and wants only the major items; major (any PR to `main`, product code, `.github/` and guard/verify scripts, dependencies, rules and gate state, deadlines) waits for the 17:00 window, routine (task briefs, `qa/`, `tests/`, routine docs, sync lines in `STATE.md`/`PLAN.md`, a log append) needs no owner step and closes on one cross-review `APPROVE` plus green `CI` and `pr-guards`, merged into `pilot/integration` by the author or the reviewer; PR #156 is closed as redundant (QA framework already on `pilot/integration`; release comes from there). From 2026-12-29 (TASK-047, owner decision): every step and every GitHub issue is documented in the same session by everyone (AGENTS.md standing rule; review queue; both task files; RESUME; WORKING_AGREEMENT); PR #112 conflicts with `main` were resolved by merging `main` into `pilot/integration` (docs only; release stays DEFER, G2 no record). Owner check 2026-12-29: PR #154 got the owner code-owner review `APPROVE` on `18a50ee` (CI, pr-guards, Sonar pass; six captures viewed; focused tests 17 passed), merge waits for User 2's peer review and the G2 record; the G3 `ad54891` re-run record is complete and waits for the owner call; PR #112 is `DIRTY` on README/README/log conflicts with `main` `b1bc1a0`; G5 needs the owner answer on observer eligibility; the review-queue record table is filled for User 3 R1–R7. Owner call 2026-12-29: G3 re-run record on `ad54891` (2026-12-26) read, **G3 Passed on `ad54891`**; G5 observer answer (User 3 cannot observe; no eligible team observer), G5 DEFER; G2 not called; frozen head `ad54891`; release DEFER. From 2026-12-30 (owner decision): temporary merge rights on `main` (`required_approving_review_count: 0`, `require_code_owner_reviews: false`, end 2027-01-10, extended by the owner from 2027-01-03 on 2027-01-02; required `CI` and conversation resolution still apply; restore with `tmp/restore-main-review.sh`); owner code-owner review of PR #157 `REQUEST CHANGES` (process only: task brief, `Task:` line, User 3 cross-review, owner-only paths); PR #154 and #155 merged by User 2. 2027-01-01: owner agent recorded the 2026-12-30 steps in the repo docs; no product code changed; no gate row moved.
The table below is historical (2026-12-08).

Checked 2026-12-08 against `pilot/integration 57bf7cf`; the 2026-12-08 review PRs #101–#106 merged (with #106 integrated via #107); A3 re-checked 2026-12-04 against `abcde87`; P0-05 merged at `6c3cda2` (PR #69); test-only #72 merged at `5df5127`; G1 passed on 2026-12-06 after User 2's independent review on `4d7dcec`; the #74 fix is merged at `2411c32` (PR #79) and P0-03 is Passed; the repair loop is implemented and tested only (saved targets, cancellable retry from the failed step, repair panel, linked history, close cancels a live retry, saved target restored after restart when its fingerprint matches; `08fc3d7`, `57bf7cf`), G2/G3 are **not called** and their run sheets wait for an independent reviewer; the first `main` release merged as `c0561d3` (PR #86, owner-approved) on 2026-12-06; PR #88 (P0-05 rerun harness) merged as `a13606a`, PR #89 (TASK-021 brief) merged as `b5b068be`, PR #90 (release-PR pr-guards exemption) merged as `6709b0f`, PR #85 (U3 #44 mapping + replay) merged as `a7f6d75`, PR #87 (U3-6 review page) merged as `d63e691`, PR #92 (launch root cause docs) merged as `d28bd1b`, and PR #93 (User 2 P0-08 safety gate) merged as `46366b2` with P0-08 now Passed at L0; PR #87's U3-12 evidence extras are preserved on `pilot/u3-evidence` with `tasks/TASK-022.md` as their brief; pilot P0-13 one-folder packaging passed separately (see `docs_recovery/EVIDENCE.md`), while C3's team-plan spike note remains open. `not verified` means no real-desktop run.

| task | brief | status | PR / issue | evidence |
| --- | --- | --- | --- | --- |
| A1 wire the smart-replay flag into the app path | — | DONE | — | tests only: controller routing, persisted default-off switch, write-failure handling and descriptor save/reload tests |
| A3 prove the desktop adapter and the approval → rerun loop | — | DONE (controlled window) | #65 (harness fix) | real desktop (controlled local Qt window), 2026-12-04: saved, approved, reloaded, reordered target, re-resolved, reran, history checked; external-application tour remains G2 |
| P0-05 moved/renamed control handling (pilot) | `PILOT_REQUIREMENTS.md` | PARTIAL (L0 + L2) | #69 merged `6c3cda2` | two contracted tests + scripted Calculator Standard → Scientific run, 2026-12-04; owner-authored, independent review pending; not G2 |
| P0-08 safety classes and destructive refusal (pilot) | `PILOT_REQUIREMENTS.md` | DONE (L0) | PR #91 integrated as #93 `46366b2` | four contracted tests `4 passed`; targeted suites `187 passed, 1 skipped`; `g1_review.py` exit 0; local full suite `1311 passed, 6 skipped`; G1 not called, no real-desktop run |
| A5 Chrome tab case | — | NOT STARTED | — | not verified |
| B1 finish the UI audit tool | TASK-007 | IN PROGRESS (harness green; 3 real defects found) | `feat/ui-audit-harness`, issue #15 | tests only + viewed captures: 10 harness tests; audit at 100% reports 9 findings (parameter-dialog contrast, clipped details title, list/label overlap, running-row contrast) |
| B2 blocking defects V1, V2, V4 | TASK-008 | DONE (V1, V2, V4) | #29 (V1), #104 (V2/V4), issue #16 | tests only; captures viewed by the author |
| B3 layout defects V3, V5, V8 | TASK-009 | DONE (V3, V5, V8) | #27, #36, #106 (V3), issue #17 | tests only |
| B4 polish defects V6, V7, V9, V10 | TASK-010 | PARTIAL (V6, V7, V9; V10 not reproduced) | #106, issue #18 | tests + author-viewed captures; V10 open if it reappears |
| B5 V5 animation follow-ups | TASK-011 | IN PROGRESS | #27 (base), #19 | tests only; follow-ups wait for B1 |
| B6 pick-one dialog and sample-fed run report | TASK-012 | NOT STARTED | issue #20 | not verified |
| B7 Settings switch screen | TASK-013 | DONE | issue #21 | tests only: Settings checkbox persists and reports write failure |
| C1 Chrome-style tab and lower-result cases | TASK-014 | NOT STARTED | issue #22 | not verified |
| C2 real-PC evidence template and checklist | TASK-015 | NOT STARTED | issue #23 | not verified |
| C3 PyInstaller spike | TASK-016 | NOT STARTED | issue #24 | not verified |
| C4 demo kit | TASK-017 | NOT STARTED | issue #25 | not verified |
| C5 privacy checklist | TASK-018 | NOT STARTED | issue #26 | not verified |
| C6 a person runs the real-PC checklist | TASK-019 | NOT STARTED | issue #33 | not verified |
| C7 record and rehearse the demo | TASK-020 | NOT STARTED | issue #34 | not verified |

## Lanes, tasks and sizes

| lane | scope | tasks | sizes |
| --- | --- | --- | --- |
| A — replay core (owner) | `engine/`, `integrations/`, `recorder/`, `storage/`, `controller/`, step schema, `docs/ai_engineering_log.md`, `docs/STATE.md` | A1 wire the smart-replay flag into the app path; A3 prove the desktop adapter and the approval → rerun loop; A5 Chrome case: new tab, search, choose the result by its site even when order changes, using Chrome DevTools tab and page APIs and the existing resolver; A4 standing duty: keep the schema and architecture tests green | A1 M, A3 L, A5 L |
| B — app experience | `ui/`, UI tests, UI screenshots | B1 TASK-007 M; B2 TASK-008 M; B3 TASK-009 M; B4 TASK-010 M; B5 TASK-011 S; B6 TASK-012 M; B7 TASK-013 M | S–M |
| C — proof and delivery | `tests/`, packaging scripts, `docs/DEMO.md`, `docs/evidence/` | C1 TASK-014 M; C2 TASK-015 S; C3 TASK-016 M; C4 TASK-017 S; C5 TASK-018 S; C6 TASK-019 M; C7 TASK-020 M | S–M |

A2 (bounded, postcondition-checked typing) is a **stretch goal**, not part of
the finish line. A4 is a **standing duty**, not a task to schedule. Lane A is
owner-only and lands in its own PRs. Lane B and C briefs live in `tasks/`;
each names exact files and the commands the owner has run on this base.

## Week 0 — setup before Week 1

- Merge this PR; protect `main`; auto-delete merged branches; remove SonarCloud.
- Kickoff call: each person gets the app running locally.

## Three-week order

- **Week 1 — unblock the surface.** Owner settles draft PR #12 and lands B1
  (TASK-007). In parallel C1 (TASK-014) adds the Chrome-style tab and
  result-lower scenarios, and C2 (TASK-015) writes the real-PC evidence
  template. Owner starts A1 and carries out A4.
- **Week 2 — fix what the audit found.** B2–B5 (TASK-008..011) take V1–V10 in
  small groups, then B6 (TASK-012) adds the pick-one dialog and sample-fed run
  report. C3 (TASK-016) runs the PyInstaller spike only after
  `dependency-approved` is granted. Owner lands A5 and works A2 if time allows.
- **Week 3 — prove and hand over.** B7 (TASK-013) adds the Settings switch
  screen. C4 (TASK-017) builds the demo kit from C1+C2; C5 (TASK-018) adds the
  privacy checklist from C2. C6 (TASK-019) is a person running the real-PC
  checklist on their own PC; C7 (TASK-020) records and rehearses the demo.
  Owner lands A3, reruns the full gate, records the
  evidence level of every claim and runs the finish-line demo. Report anything
  left unfinished; do not quietly close it.

## Daily and weekly rhythm

- **Session rule:** re-read repo state before acting (`git.exe branch
  --show-current`, `git.exe status --short`, fetch, `gh.exe`); work only on
  `feat/<lane>-<task>` from up-to-date `main`, with absolute paths.
- **Daily 3-line update:** done, next, stuck, every day in the team channel.
- **Friday integration:** merge, run the demo script on a clean copy, list what failed.
- **Explain-back:** the author explains each big PR in 5 lines, out loud in week 3.
- **Peer review:** lane B and C read each other's PRs for clarity; the owner merges.
- **Screenshot rule:** a person looks at every screenshot and writes one
  sentence per image. A capture nobody has opened is not evidence, whatever its
  file name or size says.
- Run the brief's acceptance commands, paste the real last lines and never
  write DONE from an unrun command. Open one PR per brief using
  `.github/pull_request_template.md`, then ask for review with
  `docs/REVIEW_PROMPT.md`.
- **Docs-versus-code rule:** if `docs/STATE.md`, a brief or an old doc disagrees
  with the code and pasted test output, the repo state wins. Report the drift
  to the owner and leave `docs/STATE.md` untouched.

## Evidence levels

Use exactly one of these in every PR and in `docs/STATE.md`:

- **tests only** — the named pytest checks are green; no real desktop run.
- **tests + own real screen** — tests are green and app-window captures came
  from the real `app.py` path; unread/unseen captures do not count.
- **real desktop** — an approved, repeated run on the real Windows desktop with
  the adapter and the full flow, plus a completed `docs/evidence/TEMPLATE.md`.

`not verified` is a status, not a level: use it when nothing above was run.

## Risks

- Draft PR #12's audit tests are red; B1 cannot be called done until they pass.
- Smart replay is observation-only in the app until A1/A3 land; UI work must not
  imply typing or replay that does not exist.
- Real-PC evidence cannot be produced by CI; C2 must leave gaps explicit.
- PyInstaller may need a new dependency; C3 waits for owner approval.
- UI edits can drift from `docs/UI_SPEC.md`; B tasks must re-run the audit.
- Chrome result order and site identity come from DevTools APIs; A5 fails closed
  and asks instead of guessing if those APIs are unavailable.
- Docs can drift from code; apply the docs-versus-code rule above.
