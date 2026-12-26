# TASK-041 — Balanced remaining lanes: G3 re-run, #143 cross-check, peer reviews

Lane: `gate` + `docs` · Difficulty: `normal` · Owner review required: `yes` ·
Label: `lane/gate`, `gate/g2`, `gate/g3` · Size: `M`

## Decision brief

The owner asked for a remaining-work split that is equal in difficulty, not only in count.
The plan is `docs_recovery/BALANCE_PLAN_2026-12-26.md`. Frozen code head: `ad54891`
(`docs_recovery/GATE_FREEZE.md`). No gate row moves; no `--fake` output is evidence.

1. **G3 re-run on `ad54891` is required before a release from this head, and it belongs to
   User 3.** After the 2026-12-22 G3 pass on `421070b`, the frozen head changed the repair
   approval path (`ce86190`/`61ad55f`), the modal dialogs (`9c62d49`) and the UI status
   comparisons (`c87bdf4`). G3's central step is "save, approve, retry" through the repair
   panel, so the old record does not cover the changed panel and approval flow. All those
   changes are owner-authored; User 3 did not author the repair panel or the retry backend.
   G3 stays **Passed 2026-12-22 on `421070b` only**; the owner reads the re-run record and
   records it in `EVIDENCE.md` before any row moves.
2. **User 3 does the issue #143 start-path cross-check on a clean Windows PC.** Only User 2 can
   post data from User 2's PC. A check on a second clean PC from `ad54891` tells "machine
   problem" from "head problem". It is not gate evidence and does not call G2.
3. **Peer reviews go both ways.** User 2 reviews PR #154 (history grouping; User 2 owns history
   data shapes). User 3 reviews `c87bdf4` (status enums in the UI; User 3 owns the UI). One
   verdict each per `docs/REVIEW_PROMPT.md`. A peer review is not a gate record.
4. **G2 stays with User 2.** User 2 is the only eligible runner (User 3 authored recorder/draft
   code in the recorded path).
5. **G4 stays withdrawn; PR #112 stays open (release DEFER); G5 sessions start only after the
   owner reads a G2 record.**

## The lanes

| Work | User 2 (`@AzerNaouai`) | User 3 (`@Hedi-Choukeni`) |
| --- | --- | --- |
| Real-desktop gate | G2 on `ad54891` (`docs/RUN_SHEET_G2.md` + `tasks/TASK-025.md`) | G3 re-run on `ad54891` (`docs/RUN_SHEET_G3.md` + `tasks/TASK-026.md`) |
| #143 | Own PC: exit code + `once.log` tail; use the G2 sheet start check | Clean-PC start check from `ad54891`; post exit code + log tail |
| Code | Peer review of PR #154 | Rebase PR #154; fix the `tasks/TASK-039.md` collision; answer the review |
| Peer review | PR #154 | `c87bdf4` |
| G5 | Recruit P1–P2; sessions after the G2 record is read | Recruit P3–P4; sessions after the G2 record is read |

The detailed steps for each item are in `docs_recovery/USER2_TASKS.md` and
`docs_recovery/USER3_TASKS.md`.

## Files allowed

- `docs_recovery/BALANCE_PLAN_2026-12-26.md`, `docs_recovery/USER2_TASKS.md`,
  `docs_recovery/USER3_TASKS.md`, `tasks/TASK-041.md`, `docs/RUN_SHEET_G3.md`,
  `docs_recovery/GATE_FREEZE.md`, `docs_recovery/HANDOFF.md`, `docs_recovery/RESUME.md`,
  `docs_recovery/NEXT_WINDOW_PLAN.md`, `docs_recovery/ACCELERATION_PLAN_2026-12-21.md`,
  `docs/defect-analysis.md`, `docs/STATE.md`, `docs/PLAN.md`, `docs/ai_engineering_log.md`,
  `docs_recovery/DAILY_LOG.md`.

## Files forbidden

- `engine/`, `storage/`, `controller/`, `integrations/`, `recorder/`, `ui/`, `app.py`
- `scripts/`, `.github/`
- Gate rows in `docs_recovery/HANDOFF.md` and `docs_recovery/EVIDENCE.md` stay with the owner;
  this brief does not change any gate result.

## Acceptance commands (run yourself)

```
QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest tests/test_gate_freeze_docs.py tests/test_docs_index.py tests/test_team_plan_docs.py -q
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs/ai_engineering_log.md
.venv/Scripts/python.exe scripts/check_log_append_only.py origin/pilot/integration docs_recovery/DAILY_LOG.md
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
```

Expected: guard tests pass; both append-only checks PASS; Ruff clean.

## Done when

- `BALANCE_PLAN_2026-12-26.md` is on the docs head and both task files list the same lanes.
- User 2 and User 3 each have one real-desktop gate item, one #143 item, one peer review and
  two G5 rows.
- The plan is announced on PR #112 with the new items and the G3 re-run decision.
- No code changed, no gate row moved, no freeze moved.
