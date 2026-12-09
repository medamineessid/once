# Pilot closeout: what comes next

Status: current
Last verified: 2026-12-09 · `pilot/integration` @ `6f71c22`
Owner: owner

PR #109 is merged and the repair stack is on `pilot/integration` with CI on its
own pushes. The remaining work is evidence, owner decisions, a release PR, and
the unresolved A5 scope—not more repair-loop implementation. The 8–10
working-day proposal is in `docs/PLAN.md`; it is conditional on reviewer and
Windows-desktop availability.

## Where it stands (measured, not remembered)

- `origin/pilot/integration` is `56d732a`; PR #109 merged as `31d5b75` on
  2026-12-09. `origin/main` is still `c0561d3`.
- The repair loop — migration 2, saved targets, `workflow_fingerprint`, retry
  from the failed step, the panel in `ui/pages/repair.py`, close/navigation
  ownership, saved-target restore — is **tests only**. `docs_recovery/EVIDENCE.md`
  now records P0-06/07/10/11 as Partial on owner-run tests, with no L3.
- CI runs on pushes to `pilot/integration` (`.github/workflows/tests.yml`,
  `8ce8d6d`); the push run for `56d732a` passed.

## Ordered steps

| # | Step | Needs | Done when | State |
| --- | --- | --- | --- | --- |
| S1 | Keep the published state honest: heads, next actions and the evidence rows match the merged tree | nothing beyond this repository | Header dates and "what next" text on this branch agree with `git log`, and no page says the stack is local-only or unmerged | **Done 2026-12-09** |
| S2 | Owner ruling: is the smart-replay switch allowed to stay global? | Owner decision (scope) | Either the switch stays global and `AGENTS.md` says so, or it becomes per-application with a test for a never-seen app | **Open** — needs the owner |
| S3 | How the Settings "Acceptance checker" is described | Nothing more for the copy; removal still an owner ruling | The card names that it runs a command the person configures, and a person has looked at the capture | **Copy done 2026-12-09** (`ui/pages/settings.py`, 100%/150% captures viewed); whether the feature ships at all is still the owner's call |
| S4 | G3: the repair loop on a real desktop | An independent person who did not author the repair panel/backend, a Windows PC, `docs/RUN_SHEET_G3.md` | A failed step is repaired, freshly approved and retried with linked history, and the evidence template is completed | **Not started** — tests only; owner authored PR #109 and cannot be the independent runner |
| S5 | G2: external replay and the Notepad `Edit` fallback | An independent person who did not author PR #102, a Windows PC, `docs/RUN_SHEET_G2.md` | The run sheet is completed; issue #96 is closed only after the actual click and refusal checks pass | **Not started** — #102 was owner-authored; User 2 or User 3 are potential runners after authorship confirmation |
| S6 | A release PR to `main` | A collaborator author and the owner's approval | PR green and merged; `main` moves off `c0561d3` | **Prepared 2026-12-09** — body, migration note and checks are in `docs/release-pr-pilot-integration.md`; still needs a collaborator author and the owner's approval |
| S7 | G4: second application through generic UI Automation | Real Windows run of `scripts/accept_second_app.py`, independent repeat, `docs/run-sheet-g4.md` | Calculator reports 15, closes only the launched app, and no app-specific engine code is required | **Not started** — run sheet prepared; fake mode is not evidence |
| S8 | G5: go/no-go and demand signal | Gate records and up to five short user interviews | `docs/pilot-review.md` records all gates, interview sample size, limits and a dated decision | **Not started** — no interview results found |
| S9 | A5: Chrome tab/result identity | Owner scope decision; owner-only implementation and tests if required | Changed tab/result order resolves to the intended site or fails closed; otherwise the exact demo scope is narrowed in writing | **Not started** — sized L; no effort estimate is supported by repository evidence |

S2, S3 and S9 require owner scope decisions; do not infer them from code. The
owner-authored commits for the repair panel/backend and PR #102 mean the owner
cannot satisfy the independence rule for G2 or G3. User 2 and User 3 are
potential independent runners, subject to confirming no authorship of the
relevant changes and having their own Windows desktop. Reconfirm this when
assigning the runs.

`TASK-014` is limited to deterministic scenario fixtures. It does not implement
the A5 Chrome tab-selection behavior. No fixed person-day estimate is assigned
to A5; decide whether it is mandatory before committing the 10-day date.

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
