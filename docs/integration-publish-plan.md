# Plan — publish the 14 unpushed integration commits

Status: current
Last verified: 2026-12-09 · pre-flight on `origin/pilot/integration` @ `5008f39`, local
`pilot/integration` @ `43c0a40`
Owner: User 1 (`@medamineessid`)

## The defect

The repair stack was built as 14 commits on the local `pilot/integration` branch. The branch was
pushed once as `pilot/repair-loop` (the reviewed PR branch, 16 commits) but the local integration
branch itself was never pushed, so `origin/pilot/integration` stayed at `5008f39` (PR #108).

Two consequences:

1. Anyone who runs `git switch pilot/integration && git pull --ff-only` — the resume command in
   `docs_recovery/RESUME.md` — gets a tree without the repair loop: no migration 2, no
   `engine/workflow.py` fingerprint/`start_at_step_id`, no `ui/pages/repair.py`, no
   `storage/overrides.py`. Their tests pass and the feature they were told about is absent.
2. The repair loop exists on the remote only inside an unmerged PR branch, so the integration
   branch is not the truth it claims to be.

## Scope

In: make `origin/pilot/integration` contain the 14 commits; verify; record the fix.

Out: merging PR #109 (it stays open for independent review), touching `main`, rewriting history,
force-pushing, changing any code, and any real-desktop action.

## Pre-flight (read-only checks, all run before the push)

| Check | Command | Result |
| --- | --- | --- |
| The push is a fast-forward | `git merge-base --is-ancestor origin/pilot/integration pilot/integration` | exit 0 — `5008f39` is an ancestor of `43c0a40` |
| Nothing upstream is lost | `git rev-list --left-right --count origin/pilot/integration...pilot/integration` | `0	14` — nothing on the remote is missing locally |
| Branch rules allow it | `gh api repos/medamineessid/once/branches/pilot/integration/protection`, `.../rulesets` | "Branch not protected", `[]` |
| No published artefacts | file list of `5008f39..43c0a40` filtered for `*.db`, `*.env`, `*.exe`, `*.dll`, `.venv/`, `__pycache__`, `tmp/`, `build/`, `dist/` | none |
| No secrets in added lines | `git diff -U0` filtered for `api_key`, `secret`, `token`, `password`, `PRIVATE KEY` | only documentation text about the password-field refusal |
| Captures within the 300 KB rule | `ls -l shots/repair/` | 8 files, 39,593–102,098 bytes, all previously viewed by the author |
| The tree was verified on the pushed branch | PR #109 full suite at `3e9ad63` (which contains all 14) | `1381 passed, 6 skipped`; CI run `48179437654` pass |

## Steps

1. `git push origin pilot/integration` — plain fast-forward, no `--force`, no `--force-with-lease`.
2. Verify the remote: `git fetch origin`, remote head equals `43c0a40`, and
   `git rev-list --left-right --count origin/pilot/integration...pilot/integration` is `0	0`.
3. Verify the PR that was unaffected: `gh pr view 109` — it must stay open and green, and its
   delta must shrink to its own commits (`ad40b84`, `3e9ad63`, plus this record).
4. Record the result: this file, `docs/ai_engineering_log.md` (append-only entry),
   `docs_recovery/DAILY_LOG.md`, and the heads in `docs_recovery/HANDOFF.md` +
   `docs_recovery/RESUME.md`.

## Acceptance criteria

- `origin/pilot/integration` is `43c0a40` and a fresh `git switch pilot/integration && git pull
  --ff-only` contains `ui/pages/repair.py` and migration 2.
- No commit is lost on either side: the remote had no commit that the local branch lacked.
- PR #109 is still open, still green, and its real delta is only its own commits.
- Docs name the real head; `pytest tests/test_governance_docs.py tests/test_docs_index.py` stays
  green and `docs/STATE.md` stays within its 80-line limit.

## Risks and rollback

- **Risk:** a teammate has local commits on `pilot/integration` cut from `5008f39`. Mitigation:
  the push is a fast-forward, so their next `git pull --ff-only` moves them forward without a
  merge or a conflict; anyone who branched separately rebases or merges as usual.
- **Risk:** CI on the integration branch fails on the pushed head. Mitigation: the same tree was
  already green as PR #109 head `3e9ad63`; if CI fails, investigate before doing anything else — do
  not rewrite the branch.
- **Rollback:** none by history rewrite. If a commit must go, use `git revert` (a new commit), never
  `git push --force` on a shared branch.

## Alternatives rejected

- **Merge PR #109 instead.** Lands all 16 commits at once, but it merges an owner-authored PR that
  is waiting for the independent code-owner review, which is a policy decision the owner has not
  taken yet. The 14-commit gap does not need that decision.
- **Force-push `origin/pilot/integration` or rebase it.** Unnecessary (the push is already a
  fast-forward) and forbidden on a shared branch.
- **Recreate the 14 commits on a new branch and PR them.** Duplicates history and makes the
  integration branch diverge from the local one; the commits are already reviewed as part of the
  PR #109 stack.

## Execution record

Run 2026-12-09 from the repository root, working tree at `pilot/repair-loop` (`3e9ad63`, clean apart
from two untracked task briefs).

### 1. Push (the fix)

```
$ git push origin pilot/integration
To https://github.com/medamineessid/once.git
   5008f39..43c0a40  pilot/integration -> pilot/integration
```

Exit 0, no `--force`, no rejected ref. The arrow form (`5008f39..43c0a40`) is git reporting a
fast-forward; a rewrite would have needed `+` and `--force`.

### 2. Remote state after the push

```
$ git fetch origin && git log -1 --format='%h %ad %s' --date=short origin/pilot/integration
43c0a40 2026-12-08 docs: record the restored repair target and stale warning
$ git rev-list --left-right --count origin/pilot/integration...pilot/integration
0	0
$ git rev-list --left-right --count origin/pilot/integration...origin/pilot/repair-loop
0	2
$ git rev-list --left-right --count origin/main...origin/pilot/integration
0	83
```

`0	0` means the remote and the local integration branch are identical. `0	2` is the two
review commits (`ad40b84`, `3e9ad63`) that stay on `pilot/repair-loop` for PR #109. `0	83` is the
integration branch's lead over `main`; before the push it was `0	69`.

Confirmed from GitHub's own API rather than the local clone:

```
$ gh api repos/medamineessid/once/branches/pilot/integration --jq '{name,sha:.commit.sha}'
{"name":"pilot/integration","sha":"43c0a40bc881e6b428423eb564ec8615ebedfca0"}
$ gh api repos/medamineessid/once/compare/43c0a40...3e9ad63 --jq '{status,ahead_by,total_commits,files:(.files|length)}'
{"ahead_by":2,"behind_by":0,"files":12,"status":"ahead","total_commits":2}
```

### 3. Effect on PR #109

```
$ gh pr view 109 --json state,mergeStateStatus
{"state":"OPEN","mergeStateStatus":"CLEAN"}
$ git log --oneline origin/pilot/integration..origin/pilot/repair-loop
2184fa8 docs: record publishing the 14 integration commits
3e9ad63 docs: record the Sonar remediation and PR #109 state
ad40b84 refactor: group repair stores and pointer input to clear Sonar S107
$ git diff --stat origin/pilot/integration...origin/pilot/repair-loop | tail -1
14 files changed, 344 insertions(+), 66 deletions(-)
$ gh api repos/medamineessid/once/compare/43c0a40...2184fa8 --jq '{ahead_by,total_commits,files:(.files|length)}'
{"ahead_by":3,"behind_by":0,"files":14,"status":"ahead","total_commits":3}
```

The PR stayed open, green and mergeable, as intended, and its real delta is now three commits.
GitHub's **cached** PR view, however, kept reporting base `5008f39`, 17 commits and 45 files —
after the push, after a second push to the PR branch (`3e9ad63..2184fa8`, CI run `48241472592`
pass in 4m58s, SonarCloud pass, pr-guards pass) and after editing the PR body. It had not
recomputed ~10 minutes after the base moved, while the branch API and both the server-side and
local compares agreed. The stale display does not affect the merge: `43c0a40` is an ancestor of
`2184fa8`. Closing and reopening the PR is the usual way to force the recompute; that was not
done, because it is a visible action on a PR that is waiting for a code-owner review.

### 4. What the push did not run

`gh run list --branch pilot/integration` shows no new run: the last one on that branch is
`47663149538` (`ec1f214`, 2026-12-06). `.github/workflows/tests.yml` triggers on `push` to `main`
and on `pull_request` only, so a push to `pilot/integration` runs no CI. The evidence for this tree
is therefore PR #109's green checks — on `3e9ad63` (CI run `48179437654`) and on the documentation
head `2184fa8` (CI run `48241472592`, 4m58s; SonarCloud pass 38s; pr-guards pass 13s) — plus the
local full suite (`1381 passed, 6 skipped`), not a run on the integration branch itself.

## Outcome

Resolved. `origin/pilot/integration` is `43c0a40` and contains the whole repair stack: migration 2,
the saved-target store, retry from the failed step, the repair panel, the covered-point click
refusal, the cancellable retry, live-retry ownership, and saved-target restore after restart. A
cold `git switch pilot/integration && git pull --ff-only` now gets the code `RESUME.md` describes.
No commit was lost on either side, no history was rewritten, nothing was merged, and `main` is
untouched.

Gap left open, deliberately: a push to `pilot/integration` still runs no CI, so the branch's own
head is not independently checked. Changing `.github/workflows/tests.yml` is a separate change with
its own review, and is not part of this fix.

## Follow-up, later the same day (2026-12-09)

Three follow-ups were requested after the push and are done:

1. **CI now runs on this branch.** `.github/workflows/tests.yml` lists `branches: [ main,
   pilot/integration ]` under `push` (`8ce8d6d`), and `tests/test_ci.py` pins both names instead of
   `main` alone. Verified by the merge commit's own push run: `48245596926` on `31d5b75`, event
   `push`, conclusion `success` (6m18s).
2. **PR #109's diff was recomputed.** Closing and reopening the PR moved its base from `5008f39` to
   `43c0a40`: `commits: 5`, `changed_files: 16`, `+366/-68` — the stale base had survived three
   pushes and a body edit. Reopening also started a fresh pull-request run `48244558890`, which
   passed (CI 7m26s, SonarCloud, pr-guards).
3. **PR #109 is merged.** `gh pr merge 109 --merge` created `31d5b75` ("Merge pull request #109
   from medamineessid/pilot/repair-loop"). It merged into `pilot/integration` only: `main` is
   untouched at `c0561d3`, and a release PR still needs an independent code-owner review.

This supersedes two lines above, which described the original scope: "Out: merging PR #109", and the
"Gap left open" note about CI, which is now closed.

## What this does not prove

Publishing commits proves nothing about the product. The repair loop remains **tests only**:
`accept_repair.py --fake` reports `PASS` with `acceptance_claim: false`, and G2/G3 stay **not
called** — no real pick, click, approval or retry-from-step has been performed on a real desktop.
