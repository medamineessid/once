# U3 summary — recorder, review, repair, history

Status: current, 2026-12-08
Owner: User 3 (`@Hedi-Choukeni`)
Source of truth for the checklist: `docs_recovery/USER3_TASKS.md`

Published to the tree by TASK-022 on `pilot/u3-evidence-merge`, branched from `pilot/integration`
`582939f`. The task rows and merge statements below were checked against that head.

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
| U3-8 repair panel | Not done | Needs the retry backend (`WorkflowService.retry_from_step`, `approve_desktop_retry`), which does not exist yet |
| U3-9 history and evidence | Not done | Needs persisted repair/retry records and step resolution evidence; both are storage/engine work |
| U3-10 consent dialog | Done | `ui/dialogs/cloud_consent.py`; `tests/test_consent_ui.py` -> 18 passed with U3-7 |
| U3-11 real-desktop UI integration | Not done | Requires a live Windows desktop run; none was performed here |
| U3-12 screenshots, suite, handoff | Partial | Review, activity and consent captured and viewed; repair pending; full suite green on Windows CI; this page is the summary |

## Verification

- Windows CI on `pilot/u3-review` (`scripts/verify.ps1`, run `47673006862`):
  `1196 passed, 4 skipped, 1 warning in 246.49s`, Ruff clean, `ALL CHECKS PASSED`.
- Linux offscreen targeted group (review page, design, layout, UI text, docs, log guard,
  P0-05 harness): `94 passed`.
- `tests/test_pick_mode.py tests/test_consent_ui.py`: `18 passed`.
- The same targeted-shell failures seen on Linux reproduce on a clean `pilot/u3-events`
  worktree at `5d1084f` (Windows absolute paths, missing `pynput`, desktop preview policy),
  so they are environment issues, not U3 regressions.
- Re-validation on 2026-12-08 on `pilot/integration` `582939f`: `QT_SCALE_FACTOR=1 python
  scripts/capture_u3_evidence.py <temp dir>` exited 0 and wrote the three 100% captures
  (`960x900`, `1600x1000` and a `520x470` consent dialog). The 150% regeneration run was stopped
  before it finished, so the committed 150% captures are the 2026-12-06 originals and were not
  regenerated on this head.

## Width, fonts and contrast

- 960 px / 1600 px check: every shell page (home, my automations, activity, settings, review,
  create, editor) at 960x600 and 1600x1000 has no visible horizontal scrollbar and no visible child
  wider than the page. The window is resizable (`setMinimumSize(960, 600)`), not fixed at 1280.
- `app.py --diagnose`: hero in Anton 128 px, body in Inter 16 px, sidebar icons 24x24.
- `tests/test_contrast.py` and `tests/test_ui_text.py`: `33 passed`.

## Screenshots

All captures are app-window only and under 300 KB each.

- `shots/u3-review/review-960-scale1.png` and `-scale1-5.png`: review page at 960 px, 100% and
  150%; rows read as plain sentences and the include controls are inside the viewport.
- `shots/u3-review/review-960-scale1-bottom.png`: the bottom of the same page; the observation-only
  step shows its mark and has no include checkbox.
- `shots/u3-review/review-960-scale1-skipped.png`: one step unchecked; its chip says "Skipped"
  in place of "Will run".
- `shots/u3-review/review-1600-scale1.png` and `-scale1-5.png`: the same page at 1600 px.
- `shots/u3-evidence/activity-960-scale1.png` and `-scale1-5.png`: activity feed at 960 px with
  three finished runs; captions show time, duration and the failure reason.
- `shots/u3-evidence/activity-1600-scale1.png` and `-scale1-5.png`: the same feed at 1600 px.
- `shots/u3-evidence/consent-dialog-scale1.png` and `-scale1-5.png`: the cloud consent dialog; the
  default button is "Keep it local".

Viewed on 2026-12-06 (User 3) and again on 2026-12-08 (all six images opened): no clipped text, no
horizontal scrollbar at either width or scale, and no internal IDs or enum names in the visible
text.

One overlap is visible in the consent captures and was measured on 2026-12-08: the
`Keep it local` and `Send this recording for analysis.` buttons overlap vertically. At 100% the
first button ends at y=374 and the second starts at y=374 (1 px overlap); at 150% the dialog is
`520x355` logical pixels, the first button ends at y=334 and the second starts at y=312 (23 px
overlap). No `ui/` change was made here; a fix needs its own brief.

Reproduce with:

```
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 python scripts/capture_u3_review.py shots/u3-review
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 python scripts/capture_u3_review.py shots/u3-review
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 python scripts/capture_u3_evidence.py shots/u3-evidence
QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 python scripts/capture_u3_evidence.py shots/u3-evidence
```

## Not done, and why

- Repair and retry (U3-8/U3-9) need engine and storage contracts that are not on
  `pilot/integration`; building the panel without them would be dead UI.
- Live acceptance (U3-11) needs a person at a Windows desktop. The captures here were made with
  `QT_QPA_PLATFORM=offscreen`, so they cannot be a live run.
- The "Details" expander was not added because no main-text field needs hiding; internal IDs are
  never rendered.

## Gates

G2, G3 and G4 remain **not called**. The work above is L0 (tests) and L1 (viewed screenshots) only.

## Handoff

- Done in the tree: review page (PR #87), pick hotkey, consent dialog, mouse/keyboard/focus capture,
  event model v2, draft descriptions and step mapping (PR #85).
- Published to the tree by TASK-022: this summary, `scripts/capture_u3_evidence.py` and the six
  activity/consent captures under `shots/u3-evidence/`. Review and consent are captured; U3-8's
  repair page does not exist yet.
- Not done: repair panel (needs `WorkflowService.retry_from_step` and retry approval), linked
  repair/retry history (needs persisted repair records), live real-desktop integration.
- Boundary: UI only. No engine, storage, controller or dependency change is proposed here, and no
  gate (G2/G3/G4) is claimed.
