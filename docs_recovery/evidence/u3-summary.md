# U3 summary — recorder, review, repair, history

Status: current, 2026-12-10
Owner: User 3 (`@Hedi-Choukeni`)
Source of truth for the checklist: `docs_recovery/USER3_TASKS.md`

Checked against `pilot/integration` @ `6f71c22` on 2026-12-10. The repair backend and panel are
merged (PR #109, `31d5b75`), so the U3-8/U3-9 rows below replace the 2026-12-08 "blocked on a
missing backend" text. The D7/D8 checkboxes in `USER3_TASKS.md` still show the pre-repair text;
this page reflects the merged tree.

This page records what is implemented, tested and viewed for each User 3 task, and what is
explicitly not done. It is evidence, not a gate: no gate is called here, and nothing in this page
claims a live Windows desktop acceptance that was not run.

## Task status

| Task | Status | Evidence |
| --- | --- | --- |
| U3-1 baseline | Done | Issue #41 checklist; baseline findings in `docs/ai_engineering_log.md` (2026-11-30) |
| U3-2 event model + schema v2 | Done | PR #43; `tests/test_recording_service.py`, `tests/test_recorder.py` |
| U3-3 mouse capture | Done | Commit `01508bc`; recorder tests |
| U3-4 keyboard and focus capture | Done | Commit `01508bc`; recorder tests |
| U3-5 drafts and step mapping | Done | Descriptions in `recorder/drafts.py`; `ai/provider.py` mapping merged via PR #85 (`a7f6d75`) |
| U3-6 review page | Done | PR #87 (`d63e691`); `tests/test_review_page.py` -> 6 passed; `shots/u3-review/` viewed at 100%/150% and 960/1600 |
| U3-7 pick hotkey | Done | `integrations/pick_mode.py`, `controller/pick.py`; `tests/test_pick_mode.py` -> 18 passed with U3-10 |
| U3-8 repair panel | Done (core flow) | `ui/pages/repair.py`, migration 2 and `retry_from_step` (PR #109, `31d5b75`); `tests/test_repair_panel.py` 18 tests, `tests/test_repair.py` 15 tests; `shots/repair/` viewed at 100%/150% and 728 px; `scripts/accept_repair.py --fake` -> `PASS`, `acceptance_claim: false`. Tests only; no real-desktop repair. |
| U3-9 history and evidence | Partial | Activity shows the failed run, its reason and a Repair action; the panel shows the recorded repairs, and the failed/retry link is persisted in the `repairs` table. Missing: one grouped failed -> repair -> retry story in Activity, old -> new target text, plain-language resolution evidence, and the four D8-named tests. |
| U3-10 consent dialog | Done | `ui/dialogs/cloud_consent.py`; `tests/test_consent_ui.py` -> 18 passed with U3-7 |
| U3-11 real-desktop UI integration | Not done | Requires the full GUI flow on a live Windows desktop (G2/G3 evidence); none was performed here |
| U3-12 screenshots, suite, handoff | Done | Review, repair, activity and consent captures at 100%/150% viewed; `--diagnose`; contrast tests; Windows CI `1383 passed, 4 skipped`; this summary and handoff |

## Verification

- Windows CI on the release head `6f71c22` (`scripts/verify.ps1`, run `48362616126`,
  2026-12-09): `1383 passed, 4 skipped in 249.84s`, Ruff clean, `ALL CHECKS PASSED`.
- `tests/test_repair_panel.py` (18) and `tests/test_repair.py` (15) run in that suite; they need
  `pynput` and a Windows desktop, so they are not run on this Linux offscreen host.
- `tests/test_pick_mode.py tests/test_consent_ui.py`: `18 passed` (recorded 2026-12-06).
- `tests/test_contrast.py tests/test_ui_text.py`: `33 passed` on 2026-12-10.
- `app.py --diagnose` on 2026-12-10: Anton 128 px hero, Inter 16 px body, 24x24 sidebar icons.
- Capture regeneration on 2026-12-10: `QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1` and `=1.5`
  `python scripts/capture_u3_evidence.py shots/u3-evidence` exited 0; five captures were
  rewritten (activity at 960/1600 at 100%/150% and the consent dialog at 150%) and viewed. The
  100% consent capture is unchanged from 2026-12-08 (still viewed on 2026-12-10).

## Width, fonts and contrast

- 960 px / 1600 px check: every shell page (home, my automations, activity, settings, review,
  create, editor) at 960x600 and 1600x1000 has no visible horizontal scrollbar and no visible child
  wider than the page. The window is resizable (`setMinimumSize(960, 600)`), not fixed at 1280.
- `app.py --diagnose`: hero in Anton 128 px, body in Inter 16 px, sidebar icons 24x24.
- `tests/test_contrast.py` and `tests/test_ui_text.py`: `33 passed` on 2026-12-10.
- Consent dialog: the 2026-12-10 150% capture shows the two buttons separated (8 logical px
  between them in the offscreen layout). The 2026-12-08 150% overlap does not reproduce after
  the dialog-fit change; the captures are 520x458 px at 100% and 780x584 px at 150%.

## Screenshots

All captures are app-window only and under 300 KB each.

- `shots/u3-review/review-960-scale1.png` and `-scale1-5.png`: review page at 960 px, 100% and
  150%; rows read as plain sentences and the include controls are inside the viewport.
- `shots/u3-review/review-960-scale1-bottom.png`: the bottom of the same page; the observation-only
  step shows its mark and has no include checkbox.
- `shots/u3-review/review-960-scale1-skipped.png`: one step unchecked; its chip says "Skipped"
  in place of "Will run".
- `shots/u3-review/review-1600-scale1.png` and `-scale1-5.png`: the same page at 1600 px.
- `shots/u3-evidence/activity-960-scale1.png` and `-scale1-5.png`: activity feed at 960 px,
  regenerated 2026-12-10; the failed run shows its reason and the `Repair` action.
- `shots/u3-evidence/activity-1600-scale1.png` and `-scale1-5.png`: the same feed at 1600 px.
- `shots/u3-evidence/consent-dialog-scale1.png` and `-scale1-5.png`: the cloud consent dialog;
  the 150% image was regenerated 2026-12-10, the 100% image is unchanged from 2026-12-08; the
  default is "Keep it local" and the two buttons no longer overlap.
- `shots/repair/repair-empty-100.png` and `-150.png`, `repair-picked.png` and `-150.png`,
  `repair-retried.png` and `-150.png`, plus the 728 px narrow captures: the repair panel before a
  pick, after a pick, and after a retry; viewed 2026-12-08 with no clipping and correct Anton/Inter
  text.

Viewed on 2026-12-06 and 2026-12-08 (review and repair), and on 2026-12-10 (the five regenerated
activity/consent images; the 100% consent capture is unchanged from 2026-12-08): no clipped text,
no horizontal scrollbar at either width or scale, and no internal IDs or enum names in the
visible text.

Reproduce with:

```
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 python scripts/capture_u3_review.py shots/u3-review
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 python scripts/capture_u3_review.py shots/u3-review
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 python scripts/capture_u3_evidence.py shots/u3-evidence
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 python scripts/capture_u3_evidence.py shots/u3-evidence
```

## Not done, and why

- U3-9's grouped story: Activity still lists runs one by one. It does not yet show "failed at step
  N -> repaired on <date>, old target -> new target -> retried, result" as one group, and it does
  not render the resolution evidence in plain language ("found by name and role", "the name
  changed", "you chose this target"). The `repairs` table already stores the failed/retry link, so
  the remaining work is presentation, not storage. The four D8-named tests are not present.
- The repair panel does not list the resolver's other matches; the brief asked for that. It shows
  the failed step, the reason, the saved target and the pick/approve/retry flow. Treat the
  alternatives list as a gap, not a hidden success.
- Live acceptance (U3-11) needs a person at a Windows desktop. The captures here were made with
  `QT_QPA_PLATFORM=offscreen`, and `accept_repair.py --fake` uses inert adapters
  (`acceptance_claim: false`), so none of this is a real pick, click or retry.
- The "Details" expander was not added because no main-text field needs hiding; internal IDs are
  never rendered.

## Gates

G2, G3 and G4 remain **not called**. The work above is L0 (tests) and L1 (viewed screenshots) only.

## Handoff

- Done in the tree: review page (PR #87), pick hotkey, consent dialog, mouse/keyboard/focus capture,
  event model v2, draft descriptions and step mapping (PR #85), and the repair backend + panel
  (PR #109).
- Partial: U3-9's linked story in Activity. The failed-run -> repair -> retry link is persisted and
  the panel reads it; the grouped presentation and resolution evidence are not built.
- Not done: live real-desktop integration (U3-11) and any gate (G2/G3/G4).
- Boundary: this update changes evidence text, the capture script output and the regenerated
  captures only. No `ui/`, `engine/`, `storage/`, `controller/` or `recorder/` change is proposed
  here.
