# Repair loop: what comes next

Status: current
Last verified: 2026-12-09 · `origin/pilot/integration` @ `56d732a`
Owner: owner

PR #109 is merged and the repair stack is on `pilot/integration` with CI on its
own pushes. That changes what is left: no repair code is owed, only evidence and
two scope rulings. This page is the ordered plan from here, so the next person
does not have to reconstruct it from the log.

## Where it stands (measured, not remembered)

- `origin/pilot/integration` is `56d732a`; PR #109 merged as `31d5b75` on
  2026-12-09. `origin/main` is still `c0561d3`.
- The repair loop — migration 2, saved targets, `workflow_fingerprint`, retry
  from the failed step, the panel in `ui/pages/repair.py`, close/navigation
  ownership, saved-target restore — is **tests only**. `docs_recovery/EVIDENCE.md`
  now records P0-06/07/10/11 as Partial on owner-run tests, with no L3.
- CI runs on pushes to `pilot/integration` (`.github/workflows/tests.yml`,
  `8ce8d6d`); the push run for `56d732a` passed.

## Steps

| # | Step | Needs | Done when | State |
| --- | --- | --- | --- | --- |
| S1 | Keep the published state honest: heads, next actions and the evidence rows match the merged tree | nothing beyond this repository | Header dates and "what next" text on this branch agree with `git log`, and no page says the stack is local-only or unmerged | **Done 2026-12-09** |
| S2 | Owner ruling: is the smart-replay switch allowed to stay global? | Owner decision (scope) | Either the switch stays global and `AGENTS.md` says so, or it becomes per-application with a test for a never-seen app | **Open** — needs the owner |
| S3 | How the Settings "Acceptance checker" is described | Nothing more for the copy; removal still an owner ruling | The card names that it runs a command the person configures, and a person has looked at the capture | **Copy done 2026-12-09** (`ui/pages/settings.py`, 100%/150% captures viewed); whether the feature ships at all is still the owner's call |
| S4 | G3: the repair loop on a real desktop | A person, a Windows PC, `docs/RUN_SHEET_G3.md` | A failed step is repaired, freshly approved and retried with linked history, and `docs/evidence/TEMPLATE.md` is completed with captures | **Not started** — tests only |
| S5 | An independent Notepad `Edit` run | An independent person (not the author of #102) | Issue #96 closes with a dated capture; only then may the owner decide whether G2 can be called | **Not started** |
| S6 | A release PR to `main` | A collaborator author and the owner's approval | PR green and merged; `main` moves off `c0561d3` | **Prepared 2026-12-09** — body, migration note and checks are in `docs/release-pr-pilot-integration.md`; still needs a collaborator author and the owner's approval |

S2 and S3 are questions, not build tasks: neither is answered by code in this
repository, and guessing either way would change the product's safety story.

## What this session actually did

- S1: corrected `docs_recovery/HANDOFF.md` (it still said the repair stack was
  local-only and needed publishing), `docs_recovery/RESUME.md` (99 -> 91 commits
  ahead; "first `main` release" -> "`main` was released once as `c0561d3`"),
  two closed UI-defect rows in `docs/gaps-and-risks.md`, and the stale heads in
  `docs/STATE.md`, `docs/PLAN.md`, `docs/README.md`.
- Recorded S2 and S3 as gaps with the code locations that would decide them, so
  they cannot be lost between sessions.
- No behaviour changed, no gate was called, nothing ran on a real desktop.

## S6 readiness, measured 2026-12-09

- `git rev-list --left-right --count origin/main...origin/pilot/integration` -> `0 91`;
  `git diff --stat` -> `134 files changed, 10691 insertions(+), 859 deletions(-)`;
  `git diff --name-status | grep -c '^D'` -> `0` deleted files.
- No dependency change: `requirements.txt`, `requirements-dev.txt`, `pyproject.toml` and `once.spec`
  are untouched by the diff. The diff **does** add migration 2 (`storage/database.py`,
  `storage/overrides.py`), so the release notes must mention the schema upgrade and its automatic
  pre-migration backup.
- Local full suite: `1381 passed, 6 skipped in 170.55s`, exit 0.
- `scripts/probe_policy_bypass.py` -> `REFUSED`, exit 0; `scripts/probe_consent.py` ->
  `0 network calls / 1 network call`, exit 0.
- `app.py --diagnose` -> Anton/Inter families reported, 24x24 sidebar icons.

What is still missing for S6 is a person: the PR must be authored by a collaborator and approved by
 the code owner. Nothing in the repository blocks it.

## Out of scope here

Writing new repair features, changing the resolver policy, calling G2 or G3 from
a fake harness, and touching `main` without a reviewed release PR.
