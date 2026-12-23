# TASK-031 — Correct smart replay UIA window selector for Issue #65

Lane: `tests` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/tests` · Size: `S`

## Goal

Fix the opt-in smart-replay acceptance test's window selector so it targets
the controlled Qt test window by title instead of by the incorrect
`class_name: "ReplaySurface"`. `class_name` is matched against the native UIA
window class (integrations/uia_targeting.py:117), which is not the Python
QWidget subclass name `ReplaySurface`. The helper sets both the window title
and the accessible name to `TITLE` (tests/scenarios/real_desktop_surface.py:16-17),
and `window_matches` compares `info.name` against `title`
(integrations/uia_targeting.py:103-108), so `{"window": {"title": TITLE}}`
is the correct selector.

## Files allowed

- `tests/test_smart_replay_real_desktop.py`
- `tasks/TASK-031.md` (this brief)

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `ui/`
- `.github/`, `scripts/`, `docs/`

## Acceptance commands (run yourself)

```bash
python -m pytest -q tests/test_uia_adapter.py tests/test_smart_replay.py --deselect tests/test_smart_replay_real_desktop.py
ruff check .
ruff format --check .
git diff --check
```

## Screenshots

none — no UI change.

## Out of scope

- Real Windows desktop validation of `tests/test_smart_replay_real_desktop.py`
  (requires `ONCE_REAL_DESKTOP=1` and an interactive Windows session; not
  performed here — see "Real Windows desktop validation: pending").
- Product code changes to `integrations/uia_targeting.py`,
  `integrations/uia_adapter.py`, or any other engine/integration module.
- Modifying the selector logic beyond the single field change from
  `class_name: "ReplaySurface"` to `title: TITLE`.

## Notes

- Independent code review of the selector change: PASS.
- Targeted non-desktop tests: 58 passed, 2 skipped.
- Ruff format: PASS; ruff check: PASS; `git diff --check`: PASS.
- Only `tests/test_smart_replay_real_desktop.py` was changed in PR #145.
- Real Windows desktop validation remains pending and is not claimed here.
