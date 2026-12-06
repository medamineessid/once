# Pilot handoff — state and next actions

Status: current, 2026-12-06
Last verified: 2026-12-06 against `pilot/integration` @ `ff607e1` (run `git log -1 --oneline` for the live head)
Owner: User 1 (`@medamineessid`)
Use this file when picking the pilot up cold, or when another agent takes over. This is the live
handoff; update it in every meaningful PR/session (see "Update protocol").

## Where the code is

- `pilot/integration` contains the merges through PR #81; run `git log -1 --oneline` for the live
  head rather than trusting a hash here. Head when verified: `ff607e1`.
- PR #76 merged P0-13 packaging evidence and the `once.spec` fonts fix (`b4331ed`).
- PR #78 merged the stable resume handoff (`docs_recovery/RESUME.md`) as `3cf2e26`.
- **PR #79 merged** User 2's #74 fix (`20c1921`) via an owner review branch as `2411c32`. Commit
  author is preserved as `@AzerNaouai`; the owner wrote no engine/controller code and only resolved
  the append-only log conflict. Collaborator PR #77 is closed as superseded.
- PR #80 recorded the post-merge #79 evidence and the exact G1 re-review checklist.
- PR #81 added the mechanical G1 harness (`scripts/g1_review.py` + guard test) as `ff607e1`;
  post-merge harness exit 0 and full suite `1188 passed, 6 skipped in 654.61s`.
- PR #52 merged User 2's step interfaces (`88b0ea2`) with owner review fixes (`b78a671`).
- PR #62 integrated User 2's UIA window-target fix and opt-in smart-replay test from draft PR #61.
- PR #63 integrated User 3's app-wide visible-text token check (U3-12).
- PR #64 recorded the post-#63 evidence; PR #66 fixed the opt-in test harness and recorded the A3
  controlled-window result (`abcde87`).
- PR #69 merged as `6c3cda2`; it added the two contracted P0-05 tests and the opt-in Calculator
  Standard → Scientific L2 test. It is test-only; no product code changed.
- PRs #40, #43, #45 and #51 were closed as already integrated or superseded. Their branches are kept.
- PR #61 remains open as User 2's draft for the real-desktop run; its code is already on
  `pilot/integration`, so it must not be merged to `main` as a second path.
- Issue #65 records the test-harness defect found when the opt-in test was first run. The
  harness-only fix is merged via PR #66 (`be9b6dd`); it is owner-authored, so User 2 should review
  and close #65.
- Evidence: `docs_recovery/EVIDENCE.md`, `DAILY_LOG.md`, `evidence/integration-0c6f3f3.log`,
  `evidence/integration-be9b6dd.log`, `evidence/full-suite-6c3cda2.log`,
  `evidence/post-merge-6c3cda2-probes.log`, `evidence/p0-13-build.log`,
  `evidence/p0-13-home-100.png`, `evidence/p0-13-home-150.png`.

## Verified on the integration branch (not gate acceptance)

| Check | Observed |
| --- | --- |
| `./.venv/Scripts/python.exe -m pytest -q` | `1181 passed, 6 skipped in 327.15s`, exit 0 on merged `5df5127` (three real-desktop, two symlink, one opt-in Calculator skip) |
| `scripts/probe_policy_bypass.py` | `REFUSED`, exit 0 |
| `scripts/probe_consent.py` | `0 network calls / 1 network call`, exit 0 |
| `scripts/accept_notepad.py --fake` | `PASS`, `acceptance_claim: false` |
| `scripts/accept_second_app.py --fake` | `PASS`, `acceptance_claim: false` |
| `scripts/accept_f1.py --fake` | `NOT_READY`: provider has no `focus_window`, `double_click_element`, `right_click_element`, `scroll_element`, `press_keys` |
| `scripts/accept_repair.py --fake` | `NOT_READY`: no `Ctrl+Alt+P` pick mode, no fresh approval for retry |
| Settings screenshots, 100% and 150% | regenerated, viewed, `0` changed pixels each; `--diagnose` reports Anton/Inter and 24x24 icons |
| `ONCE_REAL_DESKTOP=1 ... tests/test_smart_replay_real_desktop.py` | `1 passed in 11.71s`, re-ran `1 passed in 14.85s`, and on merged `abcde87` `1 passed in 16.22s`; Windows 11 build 10.0.26300.10075 (controlled local Qt window; A3, not G2/F1) |
| P0-05 L0 + L2 (PR #69, merged `6c3cda2`) | L0 `2 passed in 0.09s`; Calculator Standard → Scientific `1 passed in 3.48s`; Windows 11 build 10.0.26300.10075; resolution `RESOLVED` by `AUTOMATION_ID`, display 0 → 7; independent rerun still pending |
| P0-13 one-folder build | `python -m PyInstaller once.spec --noconfirm --clean` exit 0; `dist\Once\Once.exe --smoke-test --data-dir <temp>` exit 0 with isolated `logs`, `once.db`, `recordings`, `workflows`; 100% and 150% app-window captures viewed, fonts render correctly; named tests `2 passed in 2.06s`; suite `1181 passed, 6 skipped in 184.39s` |
| #74 fix integrated (PR #79, `2411c32`) | Targeted approval/policy tests `29 passed`; direct `DesktopApproval` construction raises `TypeError`; forged `object.__new__` approval refused; probes `REFUSED` / `0 network calls / 1 network call`; post-merge full suite `1186 passed, 6 skipped in 247.36s` |

No gate acceptance, demand interview or full external-application F1 tour has been performed. The
packaged build is verified for P0-13 only; it is not a release promise. The controlled-window A3
test and the narrow Calculator P0-05 replay are the only real-desktop runs so far.

## Gate status

| Gate | State | What is missing |
| --- | --- | --- |
| G0 | Prepared, not accepted | Collaborator confirmation |
| G1 | **Not called** | User 2's four-step review returned REQUEST CHANGES. The #74 fix is merged at `2411c32`; User 2 or the human owner must re-run the four steps on that merged revision and record exact output |
| G2 | Not called | Five F1 provider methods must be executable. The controlled-window A3 test and the narrow Calculator P0-05 replay pass, but no full external-application tour has been run |
| G3 | Not called | Repair loop and linked history |
| G4 | Not called | Second app without app-specific code |
| G5 | Not called | Go/no-go decision |

The author of a fix cannot be its independent reviewer. Owner probe runs do **not** satisfy G1.

### G1 re-review checklist on the merged revision

Current `pilot/integration` contains the fix at `2411c32`; later commits are docs-only. Run all
five steps on the current head and comment the exact commands/output on #50:

1. Read the diff from `684b9c0` through `2411c32` and say in one paragraph what the fallback path
   refuses and what it still allows.
2. Run the mechanical harness:
   `./.venv/Scripts/python.exe scripts/g1_review.py`
   It prints the HEAD, both probe verdicts, and the six named tests. Exit 0 means the mechanical
   checks passed; it is evidence, not gate acceptance.
3. `./.venv/Scripts/python.exe scripts/probe_policy_bypass.py` -> `REFUSED`, exit 0.
4. `./.venv/Scripts/python.exe scripts/probe_consent.py` -> `0 network calls / 1 network call`,
   exit 0.
5. Try `CLICK_UI_ELEMENT` on the fallback path, and `REPORT` followed by `TYPE_TEXT`; both must
   refuse before the report runs (the test asserts the progress callback never fires). #74: a
   hand-made `DesktopApproval` must raise `TypeError`; a forged `object.__new__` approval must be
   refused by `run_desktop_approved`; a factory approval must still run.

Do not change the guard to make the review pass. A failure is a result. The harness does not decide
G1; only the reviewer's written confirmation on #50 does.

## Who does what next

### User 2 (`@AzerNaouai`)

1. **G1 (#50 / #74):** the fix is merged at `2411c32` with your authorship preserved; PR #77 is
   closed as superseded. Re-run the five-step checklist above on current `pilot/integration`, starting
   with `./.venv/Scripts/python.exe scripts/g1_review.py`, and comment exact commands/output. Do not
   call G1 before that.
2. **Issue #53:** review the owner fixes — `engine/safety.py` table vs `PILOT_PLAN.md` §5.5, the `PRESS_KEYS` grammar, the flat `FOCUS_WINDOW` target, and the fail-closed dispatch. P0-08 stays Partial until this is answered.
3. **Defects #56, #57 and #60:** #56 is the unguarded smart-replay provider error; #57 is the missing `RawDraftAction.source_event` fallback; #60 is the missing reversible `PRESS_KEYS` class. All three have reproductions.
4. **Provider methods:** implement `focus_window`, `double_click_element`, `right_click_element`, `scroll_element`, `press_keys` in the desktop provider and dispatch, with tests. Done when the five kinds execute and `accept_f1.py` can leave `NOT_READY` (fake mode still means no gate).
5. **P0-05 (PR #69, merged `6c3cda2`):** independently rerun the two L0 tests and the opt-in Calculator test. The change is test-only; P0-05 stays Partial until you or the human owner confirm it.
6. **PR #61:** its UIA fix and opt-in test are already on `pilot/integration` via PR #62. Keep the draft open only for the real-desktop run, then close it rather than merging it to `main`.
7. **#71:** review the test-only timing fix merged as `5df5127` (0.5 s -> 2.0 s in the two timed-out-agent tests; assertions unchanged). It removes a Windows flake; no product code changed.

### User 3 (`@Hedi-Choukeni`)

1. **No open PR and no revision required for merged work:** `hedi-work` @ `1aa080a` is an ancestor of
   `pilot/integration`. The U3-10 consent dialog and U3-12 app-wide token check are already merged;
   the issue #41 checklist is stale and should be updated.
2. **Issue #44 is still blocked:** `ai/provider.py` has no mapping for `FOCUS_WINDOW`,
   `DOUBLE_CLICK_UI_ELEMENT`, `RIGHT_CLICK_UI_ELEMENT`, `SCROLL_UI_ELEMENT`, or `PRESS_KEYS` because
   the desktop provider lacks `focus_window`, `double_click_element`, `right_click_element`,
   `scroll_element`, and `press_keys`; #57/#60 also affect `classify_safety`.
3. **Unblocked-looking U3 UI work:** U3-6 (review page for new actions), U3-8 (repair panel), and
   U3-9 (history/evidence story) still have no dedicated tests/UI in the tree. Branch future work
   from `pilot/integration`. `recorder/` is owner-only for `pr-guards`; the owner integrates it
   through a review branch.

### User 1 / owner

1. G1 review returned REQUEST CHANGES on 2026-12-04. The #74 fix is merged at `2411c32`; ask User 2 to run `scripts/g1_review.py` and re-run the five-step checklist on current integration. Do not call G1 until the reviewer's written confirmation is on #50. Keep #56/#57/#60 visible to User 2; they are review items, not owner code.
2. After G1, the first `pilot/integration` -> `main` merge is allowed (pilot merges to `main` only at G1, G3, G5).
   - Pre-G1 audit (2026-12-06): `main` is an ancestor, 99 commits ahead, 73 additions / 39
     modifications / 0 deletions, no dependency or storage changes. The two settings captures
     (64,681 and 95,658 bytes) were viewed clean at 100% and 150%.
   - Branch protection requires a code-owner approval and the only code owner is the owner, so an
     owner-authored release PR cannot be self-approved. Ask User 2 or User 3 to open the
     `pilot/integration` -> `main` PR, then review and approve it as code owner. Do not admin-merge.
3. A3 is proven for the controlled window (`1 passed in 11.71s`, 2026-12-04). P0-05 has a narrow scripted Calculator L2 proof (PR #69) but stays Partial until User 2 or the human owner independently reruns it. The next proof is a full external application under G2, not a repeat of the controlled test.
4. P0-13 is recorded as Passed (L1 + L2): one-folder build, isolated `--data-dir` smoke test, and viewed 100%/150% captures. This is packaging evidence only; it does not call a gate.
5. After G2, run the independent F1 real-desktop tour and record L3 evidence. Do not record F1 evidence before G2.
6. On every merge, rerun the full suite and both probes; do not accept fake-mode output as real-desktop evidence.

### Human owner

- Can perform the #50 review instead of User 2, but must actually run the five-step checklist
  (including `scripts/g1_review.py`), read the diff, and record the exact output.
- The only person who ticks the Definition-of-Done boxes.

## Commands to resume

```bash
git fetch origin
git switch pilot/integration
git pull --ff-only
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe scripts/probe_policy_bypass.py
./.venv/Scripts/python.exe scripts/probe_consent.py
./.venv/Scripts/python.exe scripts/accept_f1.py --fake --scratch-root /tmp/opencode/acc_f1
./.venv/Scripts/python.exe scripts/accept_repair.py --fake --scratch-root /tmp/opencode/acc_repair
```

Then check the live state, because this table goes stale:

```bash
gh issue list --state open
gh pr list --state open
```

## Rules that must not be broken

- No direct commits to `main`. Publish through a branch and PR; no admin merge or bypass.
- Owner-only paths: `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `.github/`, `ui/styles/__init__.py`, `docs/ai_engineering_log.md`, `scripts/verify.ps1`, `scripts/check_log_append_only.py`.
- User 1 does not write engine, recorder or UI code. Owner-authored fixes must be disclosed and reviewed by someone else.
- A fake harness run always carries `acceptance_claim: false`. No real-desktop claim without a real run.
- A gate is not called early. No F1 evidence before G2; no repair evidence before G3.
- Do not weaken, delete or skip a failing test to get green.

## Open defects found while waiting

- **#56** — an unexpected smart-replay provider error escapes `WorkflowRunner.run`; the desktop/browser branches catch it, the smart-replay branch does not. Reproduction in the issue.
- **#57** — `classify_safety` reads `kind`, but `RawDraftAction` carries `source_event`, so every real draft action is `DESTRUCTIVE`. A Save click should be `REVERSIBLE` and a focus `READ_ONLY`. This blocks the #44 mapping from using the classifier as intended.
- **#60** — `classify_safety` has no reversible `PRESS_KEYS` class, so `ctrl+c` and `ctrl+end` are `DESTRUCTIVE`; only `delete`/`shift+delete` should be.

All three are User 2's lane and all have reproductions. They do not block G1 by themselves, but #57/#60 block P0-08 from being usable with real drafts.

## Known gaps / risks

- The five new step kinds cannot execute until the provider methods land; they fail closed with `INCONCLUSIVE`.
- Repair pick mode and retry approval do not exist, so `accept_repair.py` is `NOT_READY`.
- The opt-in smart-replay test passes against a controlled local Qt window (A3). No external
  application has been driven, so G2 and F1 remain unproven.
- No gate acceptance, packaged-build check or demand interview has been done.
- `tests/test_desktop_engine.py:174` emits a pre-existing `SyntaxWarning`; it is not a PR #52 regression.
- #71 (Windows agent-timeout flake) is fixed test-only in `5df5127`; User 2 should review the
  timing change. The product timeout path itself is unchanged.
- #74 (G1 HIGH finding): a hand-made `DesktopApproval` for a valid workflow still runs on
  `3fdf534`. User 2 reports a local patch; it must be pushed, reviewed, and the four G1 steps
  re-run before G1 can be called.
- Working tree noise that predates this work: `ui/pages/home.py` line endings; untracked `tasks/TASK-005.md`, `tasks/TASK-006.md`, `tmp/`.

## If work stops mid-step

Do not call a gate from partial work. Commit the documentation/evidence on a branch, open a PR into
`pilot/integration`, and leave the branch name and observed output in this file or in `DAILY_LOG.md`.
The next agent should start from the merged integration branch, not from an unmerged local branch.

## Update protocol (required)

After every meaningful PR/session, update before merge/handoff:
- this file (`HANDOFF.md`): date, head, gate/blocker, next actions, verification table;
- `docs_recovery/RESUME.md`: current-state block and head;
- `docs_recovery/EVIDENCE.md`: only when real evidence exists (no fake gate acceptance);
- `docs/STATE.md` / `docs/PLAN.md`: when capabilities/defects/plan status change;
- `docs_recovery/DAILY_LOG.md` and `docs/ai_engineering_log.md`: append-only.

Do not commit local-only scratch (`tmp/`, `shots/tmp/`) or unrelated worktree dirt
(`ui/pages/home.py`, `tasks/TASK-005.md`, `tasks/TASK-006.md` unless intentionally part of the PR).
