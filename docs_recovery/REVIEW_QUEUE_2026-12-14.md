# Review queue — 2026-12-14

Status: current, 2026-12-14
Last verified: 2026-12-14 · heads from `git ls-remote`, targeted tests re-run today on each head
Owner: User 1 (owner). This is triage, not review: no review was posted, no PR was approved or
merged, and no gate was called.

Seven pull requests are open. The split follows from `.github/CODEOWNERS` and `pr-guards`: the owner
cannot approve their own PR, and a collaborator PR that touches an owner-only path fails
`pr-guards` by design.

| PR | Author | Head | What it does | Needs |
| --- | --- | --- | --- | --- |
| #111 | owner | `fa5a289` | UI audit harness, two UI fixes, gate-sprint docs | User 2 + User 3 review |
| #110 | owner | `6450975` | pilot closeout + feasibility docs | one collaborator review — but read the collision first |
| #112 | Hedi | `6f71c22` (`pilot/integration`) | release the repair loop to `main` | owner review; collaborator author |
| #113 | Hedi | `e2d27dd` | history rows via `dict(row)` (Sonar S6663) | owner review; `pr-guards` structural fail |
| #114 | Hedi | `8dd3e10` | U3 evidence refresh after the repair loop | owner review; one evidence overclaim |
| #115 | Hedi | `3140b80` | refuse an override the approval never saw | owner review; `pr-guards` structural fail |
| #116 | Hedi | `73dcd3b` | make migration 2 atomic | owner review; `pr-guards` structural fail |

## Owner-authored (need a collaborator's approval)

### #111 — the D1 blocker

Head `fa5a289`; CI, `pr-guards` and SonarCloud were green on `3ef6d21` and the only later commits
are docs/probes. `git diff --name-only 1ef35e1..HEAD` shows nothing under `engine/`, `controller/`,
`ui/`, `storage/`, `integrations/` or `tests/`, so the gate freeze `1ef35e1` is still exactly the
code under test. Reviews: **0**. Checklist: `docs/REVIEW_PR111.md`.

### #110 — pilot closeout docs, but it collides with the sprint

Head `6450975` (2026-12-09), 13 files. Two unique documents worth keeping
(`docs/feasibility-study.md`, `docs/pilot-review.md`), but as it stands it would:

- **overwrite `tasks/TASK-025.md`** with a different brief — the sprint already assigned that
  number to the G2 run (`docs_recovery/GATE_SPRINT_PLAN.md`), so the numbers now collide;
- **add a second G4 run sheet** (`docs/run-sheet-g4.md`) next to the sprint's
  `docs/RUN_SHEET_G4.md`;
- re-edit `README.md`, `docs/PLAN.md`, `docs/known_limits.md` and `docs/ai_engineering_log.md`,
  all of which the audit branch has moved past, so the merge would be a stale rewrite.

Cheapest route: salvage the two unique docs on a fresh branch off `feat/ui-audit-harness`, give the
task the next free number (TASK-027 or later), drop the duplicate G4 sheet and the stale rewrites,
then ask for the collaborator review. Closing it as superseded and keeping the two files is also
defensible.

## Collaborator-authored (need the owner's review)

All four are small and single-purpose. The three code PRs are green on CI and SonarCloud; the
`pr-guards` failure in each is the owner-only path rule, not a defect — see the last section.

### #116 — migration 2 atomicity

`storage/database.py` replaces `executescript` with one `execute` per statement, because
`executescript` commits the runner's `BEGIN IMMEDIATE` and would leave a partial schema on failure.
The new test is the right one: it patches the statement list so the second `CREATE` is invalid and
asserts that **neither** table exists afterwards and `user_version` stays at 1. That test fails on
the old code. Targeted run today: `tests/test_migrations.py tests/test_storage_safety.py` ->
`11 passed in 0.74s`.

### #115 — the override guard

`controller/service.py` adds `_validate_approved_overrides`, called in `run_desktop_approved`
immediately after `workflow_for_desktop_execution` and before the kill switch, the application
approval and the first action. It refuses an unknown step id and any descriptor that is not
identical to the approved one, so a caller cannot substitute a target the gate never saw. The retry
path also goes through this call. Targeted run today:
`tests/test_repair.py tests/test_controller_service.py` -> `22 passed in 2.22s`.

### #113 — Sonar S6663

`storage/history.py` reads each `sqlite3.Row` once into a `dict` instead of subscripting the row in
the constructor call. Behaviour-preserving; no query or schema change. Targeted run today:
`tests/test_history.py tests/test_storage_safety.py` -> `7 passed in 0.72s`.

### #114 — evidence refresh, with one overclaim

The U3 rows now match the merged repair loop and the page is careful about what is tests-only. One
sentence is not supported by the committed captures:

> `docs_recovery/evidence/u3-summary.md:53` — "the 2026-12-10 captures show the two buttons
> separated at both scales", and `:78` — "on 2026-12-10 (all six regenerated)".

Only **five** captures are in the PR; `shots/u3-evidence/consent-dialog-scale1.png` (the 100% one)
is byte-identical to the base, last committed on 2026-12-08 (`8751880`). Either regenerate that
capture or narrow both sentences to the 150% image. Fix is the author's; the claim, not the code,
is the problem.

Merge conflict: `docs_recovery/DAILY_LOG.md` appends at the end on both #111 and #114, so whichever
lands second must rebase — one commit, no content decision.

### #112 — the release PR

`pilot/integration` is `0` behind and `95` ahead of `main`, so it is a clean fast-forward (only
merge commits are enabled on `main`). It does **not** contain the audit branch. Sequencing that
saves a second release PR: merge #111 into `pilot/integration` first, then #112 releases the repair
loop and the audited UI together. If #112 lands first, #111 needs its own release PR afterwards.
The gate runs are unaffected either way: they check out `1ef35e1` detached.

## The `pr-guards` dead end

`OWNER_ONLY` covers `engine/`, `storage/`, `recorder/`, `controller/`, `integrations/`, `.github/`,
`ui/styles/__init__.py`, `docs/ai_engineering_log.md`, `scripts/verify.ps1` and
`scripts/check_log_append_only.py`. #113 (`storage/`), #115 (`controller/`) and #116 (`storage/`)
each touch one, so `pr-guards` must fail and there is no documented route to merge them. Three
options, none of them free:

1. **Port each diff onto an owner branch** (owner PRs skip the rule). Cost: code changes after the
   gate freeze, so `1ef35e1` would be replaced by a new frozen hash and the green CI would be
   re-earned. All three fixes are orthogonal to the UI audit, so this is mechanically easy.
2. **Relax `OWNER_ONLY`** to allow a reviewed collaborator fix, e.g. a `owner-reviewed` label.
   Cost: a policy change with its own test, in the middle of a freeze.
3. **Close them as declined** and record why in `docs/decisions.md`.

The owner decides; none of the three should happen silently during a gate sprint.

## What this page does not prove

- It does not review the code in the sense the round asks for: no line-by-line approval, and the
  `Task:` line in each PR body was not evaluated (that rule needs the PR body, which the local
  guard run does not have).
- No real desktop was touched; every result here is a targeted test run or a file comparison.
- CI status for #113/#115/#116 is the check-run result recorded earlier today; #114's check runs
  were not fetched before the API limit ran out, and the workflow badge reports CI passing on
  `feat/ui-audit-harness` without naming a commit.
