# Review PR #111 — 30 minutes, two reviewers

Status: completed 2026-12-17 · PR #111 merged as `fed15d9` into `pilot/integration`. User 3
(`@Hedi-Choukeni`) APPROVED the UI half on `fea2d6c`; User 2's audit half was not reviewed before
merge. The two doc corrections from that review are applied below; the audit-half checklist is
kept for a follow-up review.
Owner: User 1 · Reviewers: User 2 (backend/audit half), User 3 (UI half)

PR #111 is `feat/ui-audit-harness` → `pilot/integration`. It contains the
trustworthy UI audit, two real UI fixes, the tests for both, and the gate-sprint
docs. When this review ran (2026-12-13/17), the reviewed code head was `1ef35e1`;
the PR was merged on 2026-12-17 after later docs-only commits.

Review the behaviour, not the style. Ruff and pytest are already green; a
comment is only worth blocking on if it is a defect, a safety problem, or a
claim the code does not support. If you find one, REQUEST CHANGES with the file
and line; the owner fixes it once and re-asks.

## Both reviewers, 5 minutes (historical review state at `1ef35e1`)

```bash
git fetch origin && git switch --detach 1ef35e1
.venv/Scripts/python.exe -m pytest -q -x
```

Expect `1395 passed, 6 skipped`. The skips are the real-desktop opt-in test and
the symlink test; neither is a failure.

Then read the PR description and answer one question: does it claim anything
that needs a real desktop, when only tests were run? It must say "tests only".

## User 2 — audit half (15 minutes)

Files: `scripts/ui_audit.py`, `scripts/ui_spec.py`, `tests/test_ui_audit.py`,
`scripts/capture_ui_defects.py`.

- [ ] **A measurement you can trust.** The audit re-runs itself per scale so
      `QT_SCALE_FACTOR` really applies (`--in-process`), and a single-scale run
      exits 1 on findings. Check that both are true and that the report names
      its `platform`.
- [ ] **Hidden pages are skipped.** Only the current `QStackedWidget` page is
      measured; otherwise every hidden page reports "clipped" and hides real
      findings. `tests/test_ui_audit.py` has a case for it.
- [ ] **The tolerance is measured, not an excuse.** `CLIP_TOLERANCE` allows
      cropping by the measured band for the title; `pageTitle` is not
      allowlisted wholesale. Confirm a title that loses letters still fails.
- [ ] **No user value reaches a path or a child argument.** The scale from
      `--scale` is mapped to a constant before any path join or `subprocess`
      call: `_checked_scale`.
- [ ] **One fixture builder.** `capture_ui_defects.py` imports
      `tests.ui_fixtures.build_ui_fixtures` instead of copying it.
- [ ] Run it yourself:

```bash
.venv/Scripts/python.exe scripts/ui_audit.py --scale 100 --offscreen
```

Expect `"findings": 0`, exit 0. Then run it once without `--scale` if you have
five minutes: three scales on the real Windows platform, also 0.

## User 3 — UI half (15 minutes)

Files: `ui/components/parameter_dialog.py`, `ui/styles/__init__.py`,
`ui/strings.py`, `shots/ui-audit-2026-12-13/`.

- [ ] The parameter dialog's OK/Cancel are the shared `ActionButton`, not
      ad-hoc `QPushButton`s; the fields use `parameterField`; the dialog has a
      440px minimum width. Open it and try one long value.
- [ ] The saved-row details heading reads "Automation details" (and the draft
      review page reads "Review draft"); both are unclipped at 100% and 150%.
- [ ] The six captures match what you see when you open the app at the same
      scale. They are app-window only.
- [ ] `pytest -q tests/test_parameters.py` — expect 5 passed.
- [ ] Anything visible that a person would call broken? Say it plainly; a
      REQUEST CHANGES with one screenshot path is enough.

## What happens after you approve

The owner moves to the runs. The next-window G2, G3 and G4 runs start from the
re-frozen head `fed15d9`; none waits for another. Post the run record verbatim,
then one daily line: done / next / blocker.

Review notes from 2026-12-17: the Linux/WSL offscreen audit `findings: 7` at 100%
was re-checked on Windows — `scripts/ui_audit.py --scale 100 --offscreen` reports
`findings: 0`, exit 0 (owner check) — so it was an offscreen sampling artifact,
not a regression. The audit-half checklist above was not signed by User 2 before
the merge; a follow-up review is welcome and any finding goes in a new PR.
