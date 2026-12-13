# Review PR #111 — 30 minutes, two reviewers

Status: active, 2026-12-13 · **frozen head `1ef35e1`** (CI, `pr-guards`, SonarCloud green;
`1395 passed, 6 skipped` locally)
Owner: User 1 · Reviewers: User 2 (backend/audit half), User 3 (UI half)

PR #111 is `feat/ui-audit-harness` → `pilot/integration`. It contains the
trustworthy UI audit, two real UI fixes, the tests for both, and the gate-sprint
docs. Your review is the D1 step that lets the gates run: the runs are made on
the **frozen hash**, and if a review comment changes code, the hash changes and
the gates run again on the new one.

Review the behaviour, not the style. Ruff and pytest are already green; a
comment is only worth blocking on if it is a defect, a safety problem, or a
claim the code does not support. If you find one, REQUEST CHANGES with the file
and line; the owner fixes it once and re-asks.

## Both reviewers, 5 minutes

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
- [ ] The details heading reads "Review draft" and is not clipped at 100% or
      150%. Open Automations → any saved row → check the title at both scales.
- [ ] The six captures match what you see when you open the app at the same
      scale. They are app-window only.
- [ ] `pytest -q tests/test_parameters.py` — expect 27 passed.
- [ ] Anything visible that a person would call broken? Say it plainly; a
      REQUEST CHANGES with one screenshot path is enough.

## What happens after you approve

The owner moves to the runs. G2 (User 2) and G3 (User 3) start from
`1ef35e1`; neither waits for the other. Post the run record verbatim, then one
daily line on PR #111: done / next / blocker.

If you cannot run your sheet on D1, say so in the same comment by 12:00 — the
slot goes to any other independent person rather than slipping the day.
