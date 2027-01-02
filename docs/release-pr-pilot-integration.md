# Release PR: `pilot/integration` -> `main`

Status: current
Last verified: 2026-12-09 · `origin/pilot/integration` @ `7d3c12e`
Owner: owner

This page is the release PR, prepared but not opened. It exists because the
repository does not let this branch release itself: `.github/CODEOWNERS` requires
an owner review on `engine/`, `integrations/`, `recorder/`, `storage/`,
`controller/`, `ui/`, `tests/` and `docs/STATE.md`, the owner is the only code
owner, and GitHub does not let an author approve their own PR. So a collaborator
authors the PR below, and the owner reviews and approves it. **Do not open it as
the owner, and do not admin-merge.**

## Copy-paste PR body

```markdown
## Summary

Release `pilot/integration` into `main`: the repair loop, the 2026-12-08 review
fixes, and the documentation that describes them.

- **Repair loop** (PR #109, merged into `pilot/integration` as `31d5b75`):
  saved repair targets, `workflow_fingerprint` scoping, retry from the failed
  step behind a fresh approval, linked repair history, the panel in
  `ui/pages/repair.py`, cancellable retry, retry ownership at close/navigation,
  and saved-target restore with a stale-target warning.
- **Review fixes from 2026-12-08** (PRs #101-#107): the #96 `Edit` fallback for
  the existing centre-click path, dialog fitting, V2/V4, the 960px row overflow
  (V11), the Home hero overlap (V6), V3/V7/V9, D5/D6 and the Activity list height
  (V12).
- **CI**: the suite now runs on pushes to `pilot/integration` as well as `main`
  and pull requests (`.github/workflows/tests.yml`, pinned by
  `tests/test_ci.py`).
- **Docs**: evidence rows for P0-06/07/10/11 now cite the owner-run tests that
  exist, the Settings acceptance-checker card says it runs the command the person
  configures, and the stale claims in `AGENTS.md`, `docs/known_limits.md` and
  `docs_recovery/ARCHITECTURE.md` are corrected.

## Evidence

- Diff: `<ahead>` commits ahead of `main` (`<base sha>`), `<files>` files,
  `<+x/-y>`, **0 deleted files**, no change to `requirements*.txt`,
  `pyproject.toml` or `once.spec`. (Fill from the commands below; the same diff
  measured on 2026-12-09 at `7d3c12e` was `0 94`, 138 files, `+10811/-867`.)
- CI on the head before this PR: the latest green integration-push run for the PR
  head (`<run id>`); `48359008328` (`7d3c12e`) was green at preparation time.
  `scripts/verify.ps1` runs `pytest -q`,
  `ruff check .`, `ruff format --check .`, `app.py --smoke-test`,
  `app.py --shell --smoke-test`, and the append-only engineering-log gate.
- Local full suite on this tree: `1381 passed, 6 skipped in 170.55s`, exit 0.
- Probes: `scripts/probe_policy_bypass.py` -> `REFUSED` (a mutating step is
  refused on the fallback path), `scripts/probe_consent.py` -> `0 network calls /
  1 network call`, both exit 0.
- App-window captures viewed 2026-12-09: Settings at 100% and 150% (`shots/tmp/`,
  not committed) with the new checker copy; `app.py --diagnose` reports
  Anton/Inter and 24x24 icons.

## Database migration (schema 2)

This release adds migration 2 to `storage/database.py`:

- `target_overrides` — the saved repair target for one step, keyed by
  `(workflow_id, step_id)` and carrying `workflow_fingerprint`, so a target stops
  applying when the workflow changes.
- `repairs` — the failed-run -> retry link that Activity shows.

On first open after the upgrade, an existing `once.db` is copied to
`once.db.v1.bak` before anything is written; if the copy fails, the app refuses
with "Nothing was changed". Migrations run inside `BEGIN IMMEDIATE` and roll back
on any error. An older build pointed at a schema-2 database refuses to open it
rather than downgrading it.

**Rollback is not `git revert`.** Reverting the code leaves the database at
schema 2, and the old build will refuse it. To go back, restore `once.db.v1.bak`
(or move the database aside and let the older build create a fresh one).

## Risk

- The repair loop and smart replay are **tests only**. G2-G5 are not called, and
  no real-desktop repair run exists. Merging to `main` does not change that and
  must not be described as a release-candidate proof.
- Issue #96 stays open until an independent person runs the Notepad `Edit` click;
  #102's fallback is merged but unverified on a real desktop.
- Windows-only, one-folder packaging only; no public distribution decision.

## Reviewer checklist (owner)

- [ ] `pytest -q` -> 1381 passed, 6 skipped on this head
- [ ] `ruff check .` and `ruff format --check .` clean
- [ ] `scripts/probe_policy_bypass.py` -> `REFUSED`; `scripts/probe_consent.py` ->
      `0 network calls / 1 network call`
- [ ] `python app.py --smoke-test` and `python app.py --shell --smoke-test` -> 0
- [ ] Read `storage/database.py::_migration_2` and agree the migration note above
- [ ] Confirm no gate is called and no real-desktop evidence is claimed
- [ ] Review `docs/STATE.md` (80-line limit) and the new
      `docs/repair-loop-next-plan.md`
```

## Checks the collaborator runs before opening the PR

Run these on a clean clone of `pilot/integration`, in PowerShell on Windows, and
paste the tails into the PR:

```powershell
git fetch origin
git rev-parse --short origin/main origin/pilot/integration
git rev-list --left-right --count origin/main...origin/pilot/integration
git diff --name-status origin/main...origin/pilot/integration | Select-String '^D'
git diff --stat origin/main...origin/pilot/integration | Select-Object -Last 1
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python scripts/probe_policy_bypass.py
python scripts/probe_consent.py
python app.py --smoke-test
python app.py --shell --smoke-test
```

Expected: `0 <n>` ahead/behind, no `^D` lines, `1381 passed, 6 skipped` (a few
more if tests were added since 2026-12-09), `REFUSED`, `0 network calls / 1
network call`, and two zero exits. `scripts/verify.ps1` runs the same gate as CI
if you prefer one command.

Then open the PR with `--base main --head pilot/integration`, using the body
above, and change nothing else. Fill the three placeholders first: the ahead
count, the file/diff totals, and the latest green run id. Do not paste the
figures from this page without re-running the commands — they move with every
commit, including the one that added this page.

## Merge conditions (repository settings checked 2026-12-09)

- `main` protection requires one approving review, a **code-owner** review, and
  the `CI` check; `pr-guards` also runs on every PR even though it is not a
  required context. All must be green on the PR head, and SonarCloud should
  report no new-code issues.
- Merge with a **merge commit**: `allow_merge_commit: true`,
  `allow_squash_merge: false`, `allow_rebase_merge: false` (GitHub API,
  2026-12-09).
- Do not close #96, do not call G2/G3, and do not force-push the branch as part
  of the release.
