# TASK-038 — Defect analysis page and the pattern scan

Lane: `docs + tooling` · Difficulty: `small` · Owner review required: `yes` ·
Label: `lane/owner` · Size: `S`

## Goal

1. Record why the documented defects happened, what check stops each cause, and
   how to search for the ones not found yet: `docs/defect-analysis.md`, listed
   in `docs/README.md`.
2. Ship the cheapest mechanical part of that search:
   `scripts/scan_defect_patterns.py` reads the tree and reports the code
   patterns behind each cause. It is read-only, uses the standard library only,
   and makes no network call.
3. Keep the closed gap row closed by a test: no modal `QMessageBox` outside
   `app.py` startup handling.

## Files allowed

- `docs/defect-analysis.md`, `docs/README.md`
- `scripts/scan_defect_patterns.py`, `tests/test_defect_scan.py`
- `docs/ai_engineering_log.md`, `tasks/TASK-038.md`

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `recorder/`, `ui/`,
  `app.py` (no product change in this task)
- `docs/STATE.md` (line limit), `docs/PLAN.md`

## Acceptance commands

```
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest tests/test_defect_scan.py tests/test_docs_index.py -q
.venv/Scripts/python.exe scripts/scan_defect_patterns.py
.venv/Scripts/ruff.exe check .
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs/ai_engineering_log.md
```

## Done when

- The scan finds each of the seven patterns in a sample tree, refuses an unknown
  rule name, and reports `0` modal boxes outside startup on this repository.
- The analysis page states its counts, names its sources, and says that no tool
  in its table was installed.
- No gate moves and no product behaviour changes.
