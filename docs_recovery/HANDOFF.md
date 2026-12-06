# Pilot handoff — state and next actions

Status: current, 2026-12-06
Last verified: 2026-12-06 against `pilot/integration` @ `a7f6d75` (run `git log -1 --oneline` for the live head)
Owner: User 1 (`@medamineessid`)
Use this file when picking the pilot up cold, or when another agent takes over. This is the live
handoff; update it in every meaningful PR/session (see "Update protocol").

## Where the code is

- `pilot/integration` contains the merges through PR #90 (release-PR pr-guards exemption, `3572c19`)
  and PR #85 (U3 #44 mapping + replay integration, merged as `a7f6d75`); run `git log -1 --oneline`
  for the live head rather than trusting a hash here. Head when verified: `a7f6d75`.
- PR #76 merged P0-13 packaging evidence and the `once.spec` fonts fix (`b4331ed`).
- PR #78 merged the stable resume handoff (`docs_recovery/RESUME.md`) as `3cf2e26`.
- **PR #79 merged** User 2's #74 fix (`20c1921`) via an owner review branch as `2411c32`. Commit
  author is preserved as `@AzerNaouai`; the owner wrote no engine/controller code and only resolved
  the append-only log conflict. Collaborator PR #77 is closed as superseded.
- PR #80 recorded the post-merge #79 evidence and the exact G1 re-review checklist.
- PR #81 added the mechanical G1 harness (`scripts/g1_review.py` + guard test) as `ff607e1`;
  post-merge harness exit 0 and full suite `1188 passed, 6 skipped in 654.61s`.
- PR #82 recorded the harness merge and the release audit as `4d7dcec`.
- Release PR #86 merged as `c0561d3` (`pilot/integration` -> `main`) on 2026-12-06 after code-owner approval; G1 passed and P0-03 passed. Integration then advanced via PR #88 (P0-05 rerun harness, `a13606a`), PR #89 (TASK-021 brief, `b5b068be`), PR #90 (release-PR pr-guards exemption, `6709b0f`), and PR #85 (U3 #44 mapping + replay integration, merged as `a7f6d75` after a green full-suite CI rerun on head `c142052`).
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
| `scripts/accept_f1.py --fake` | On the rebuilt #85 head: `PASS`, `acceptance_claim: false` (five kinds now execute in fake mode); no real-desktop acceptance claimed |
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
| G1 | **Passed 2026-12-06**; first release **merged as `c0561d3`** | User 2 independently reviewed `684b9c0..2411c32` on a clean `4d7dcec` tree and recorded PASS on #50; the #74 fix was independently reviewed by the owner before integration. P0-03 moves to Passed. The first `pilot/integration` -> `main` release PR (#86, head `ec1f214`) merged after owner approval as `c0561d3`; post-merge CI run `47676673792` -> success. Follow-ups: full suite on the rebuilt #85 head (`c142052`) pending; #85 open/ready but held; #87 (U3-6) awaiting User 3 rebase + TASK-021 task line; pr-guards release-PR exemption merged as `3572c19` (PR #90) |
| G2 | Not called | Five F1 provider methods must be executable. The controlled-window A3 test and the narrow Calculator P0-05 replay pass, but no full external-application tour has been run |
| G3 | Not called | Repair loop and linked history |
| G4 | Not called | Second app without app-specific code |
| G5 | Not called | Go/no-go decision |

The author of a fix cannot be its independent reviewer. G1 satisfied that rule both ways: User 2
reviewed User 1's policy code, and User 1 reviewed User 2's #74 fix.

### G1 review record (2026-12-06)

User 2 re-ran the policy review on a clean `4d7dcec` tree, comparing `684b9c0..2411c32`. The #50
comment reports harness exit 0, both probes green, six named tests passed, all 13 mutating kinds
refused, the mixed `REPORT` + `TYPE_TEXT` workflow refused before the report ran, and forged
approvals rejected. Owner decision: **G1 PASS**, P0-03 **Passed**. Full detail is in `EVIDENCE.md`.

The first `pilot/integration` -> `main` release merged as `c0561d3` on 2026-12-06 (PR #86, head
`ec1f214`, owner-approved merge, no admin). The next pilot step is the full-suite re-verification of
the rebuilt U3 integration (#85 head `c142052`), then merge #85 into `pilot/integration`, then have
User 3 rebase #87 (U3-6) onto the current integration head.

## Who does what next

### User 2 (`@AzerNaouai`)

1. **Release PR (first `pilot/integration` -> `main`):** G1 passed, so the first release is allowed.
   Because the owner is the only code owner, please open the release PR from `pilot/integration` to
   `main` with no extra changes, then leave it for owner review. Do not merge it. A branch at the
   same commit is fine if GitHub will not let you use `pilot/integration` directly.
2. **Issue #53:** review the owner fixes — `engine/safety.py` table vs `PILOT_PLAN.md` §5.5, the `PRESS_KEYS` grammar, the flat `FOCUS_WINDOW` target, and the fail-closed dispatch. P0-08 stays Partial until this is answered.
3. **Defects #56, #57 and #60:** #56 is the unguarded smart-replay provider error; #57 is the missing `RawDraftAction.source_event` fallback; #60 is the missing reversible `PRESS_KEYS` class. All three have reproductions.
4. **Provider methods:** implement `focus_window`, `double_click_element`, `right_click_element`, `scroll_element`, `press_keys` in the desktop provider and dispatch, with tests. Done when the five kinds execute and `accept_f1.py` can leave `NOT_READY` (fake mode still means no gate).
5. **P0-05 (PR #69, merged `6c3cda2`):** independently rerun the two L0 tests and the opt-in Calculator test. `set ONCE_REAL_DESKTOP=1` then `./.venv/Scripts/python.exe scripts/p0_05_review.py` runs both and refuses to pass if the L2 test was skipped. The change is test-only; P0-05 stays Partial until you or the human owner confirm it.
6. **PR #61:** closed as superseded on 2026-12-06. Its UIA fix and opt-in test are already on `pilot/integration`; its only unique commit edited the owner-only append-only log. Do not reopen it or merge it to `main`.
7. **#71:** review the test-only timing fix merged as `5df5127` (0.5 s -> 2.0 s in the two timed-out-agent tests; assertions unchanged). It removes a Windows flake; no product code changed.

### User 3 (`@Hedi-Choukeni`)

1. **No open PR and no revision required for merged work:** `hedi-work` @ `1aa080a` is an ancestor of
   `pilot/integration`. The U3-10 consent dialog and U3-12 app-wide token check are already merged;
   the issue #41 checklist is stale and should be updated.
2. Issue #44 is now integrated on the rebuilt owner-integration branch
   (`pilot/u1-integrate-u3-events`, head `c142052`): recorded events map to `FOCUS_WINDOW`,
   double/right-click, bounded scroll, and key presses; the five provider methods dispatch in
   `engine/workflow.py` with fail-closed behaviour; the fake `accept_f1.py --fake` now reports
   `gate: G2`, `status: PASS`, `acceptance_claim: false` with all five steps SUCCEEDED. The G2 gate
   is **not called** and no real-desktop acceptance is claimed. User 3 should rebase `pilot/u3-review`
   (head `338bc83`) onto the current `pilot/integration` head and re-run `pr-guards`.
3. **Unblocked-looking U3 UI work:** U3-6 (review page for new actions), U3-8 (repair panel), and
   U3-9 (history/evidence story) still have no dedicated tests/UI in the tree. Branch future work
   from `pilot/integration`. `recorder/` is owner-only for `pr-guards`; the owner integrates it
   through a review branch.

### User 1 / owner

1. G1 is **Passed** (2026-12-06). Record it, close #50 and #74, and keep #53/#56/#57/#60 visible to User 2; those are the next engine review/fix items, not owner code.
2. The first `pilot/integration` -> `main` release merged as `c0561d3` on 2026-12-06 (PR #86, head
   `ec1f214`, owner-approved merge, no admin). The owner should keep the release scope frozen until
   the first release PR (#86) merged — it has now merged, so scope may be revisited only through a
   new, separately reviewed change.
   - Release audit (2026-12-06): `main` is an ancestor and was 99 commits behind at audit time,
     with 73 additions / 39 modifications / 0 deletions and no dependency or storage changes. The
     two settings captures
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
- **Full-suite hang / CI fatal crash (2026-12-06, blocking PR #85):** the local full `pytest -q` run
  hangs at `tests/test_activity_page.py::test_activity_page_lists_history_runs` (Qt widget
  construction) and reproduces at the same test; the PR #85 full-suite CI job then ended with a fatal
  crash (exit `-1073740791`). Full suite was green on a clean integration head via CI for PR #89
  (run `47687521112`: `1196 passed, 4 skipped, 1 warning`). A CI rerun of the #85 full-suite job
  (`47687623344`) on head `c142052` — **green: `1196 passed, 4 skipped, 1 warning`**, all checks
  passed — and PR #85 merged as `a7f6d75`. The hang itself remains a local-sandbox limitation
  (`docs/known_limits.md`); the blocker is resolved for CI evidence.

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
