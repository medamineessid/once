# TASK-023 — retry/repair backend (overrides, start-at-step, linked repairs)

## Goal

Implement `PILOT_PLAN.md` §5.7 so U3-8 (repair panel) and U3-9 (linked
history) can call a real backend: a persisted target override, a retry that
starts at the failed step, a fresh approval gate for the updated target, and a
persisted failed-run → repair → retry link. The retry report must never claim a
prior step ran.

## Background

U3-8 and U3-9 are blocked because the tree has no `target_overrides` or
`repairs` tables, no `start_at_step_id`/`overrides` runner support, and no
`WorkflowService.retry_from_step`. The UI must not fake a retry.

This is engine/storage/controller work. The owner does not write it and will
integrate it through a review branch after the usual checks.

## Files allowed

- `storage/database.py` — append migration 2; never edit migration 1.
- `storage/overrides.py` — new: `OverrideStore`, `RepairStore`, records.
- `storage/workflows.py` — only to reuse the existing descriptor JSON helpers.
- `storage/history.py` — add `get_run(run_id)`.
- `engine/workflow.py` — `workflow_fingerprint`, `start_at_step_id`, `overrides`.
- `engine/replay.py` — pass the two new arguments through only.
- `controller/service.py` — `repair_step`, `save_override`, `retry_from_step`,
  `record_repair`, `list_repairs`.
- `tests/test_overrides.py` — new.
- `tests/test_repair.py` — new.
- `tests/test_migrations.py` — update the two hard-coded schema-version
  assertions and the failing-migration version (see “Existing tests” below).

Do not edit `ui/`, `recorder/`, `integrations/`, `engine/desktop.py`,
`docs/ai_engineering_log.md`, or any `docs_recovery/` file. Do not change the
desktop approval rules. Do not claim G2 or G3.

## Schema (migration 2)

Copy the two tables from `PILOT_PLAN.md` §5.7 exactly. `SCHEMA_VERSION` becomes
2 through the existing `MIGRATIONS` tuple. The existing migration runner already
backs up the database before upgrading; do not add a second backup.

Descriptor JSON must use the existing format in `storage/workflows.py`
(`surface`, `clues` with `kind`/`value`/`group`, `position_hint`). Move the two
private helpers to `storage/overrides.py` (or import them) and keep
`storage/workflows.py` behaviour unchanged. A corrupt stored descriptor is
ignored with a logged warning and is never applied.

## Fingerprint

Add `workflow_fingerprint(workflow: Workflow) -> str` to `engine/workflow.py`.
It is lowercase SHA-256 over canonical JSON of the ordered steps, UTF-8, with
`sort_keys=True`, `separators=(",", ":")`, and these step fields only:

`step_id`, `name`, `kind`, `message`, `target`, `max_attempts`,
`postcondition`, `timeout_seconds`, `descriptor`, `expected`, `safety`, `wait`.

Two workflows that differ only in step order or in any executed field must get
different fingerprints. A changed workflow invalidates its stored overrides.

## Runner

Extend `WorkflowRunner.run(..., start_at_step_id: str | None = None,
overrides: Mapping[str, StepDescriptor] | None = None)`.

- An unknown `start_at_step_id` raises `WorkflowValidationError` before any
  action.
- An override key that is not a step in the workflow raises the same error.
- An override for a step before `start_at_step_id` raises the same error: it
  would otherwise be silently ignored.
- Apply an override with `dataclasses.replace(step, descriptor=descriptor)`.
- Steps before the start are `SKIPPED` with exactly
  `Not repeated: completed in an earlier run.` They are never reported
  `SUCCEEDED`.
- Append `override_applied=<step_id>` to the executed step’s evidence. The
  repair row carries the opaque override id; the step id is the mapping key.
- The normal failure, cancellation, retry, postcondition, and final-status
  rules still apply. Prior `SKIPPED` steps must not turn a successful retry
  into `FAILED`.

Pass both arguments through `ReplayExecutor.execute` unchanged. Do not add
retry logic to the replay policy.

## Storage

`storage/overrides.py`:

```python
@dataclass(frozen=True)
class OverrideRecord:
    override_id: str
    workflow_id: str
    workflow_fingerprint: str
    step_id: str
    descriptor: StepDescriptor
    source: str          # "pick" or "manual"
    created_at: datetime

@dataclass(frozen=True)
class RepairRecord:
    repair_id: str
    workflow_id: str
    failed_run_id: str
    retry_run_id: str | None
    step_id: str
    override_id: str
    created_at: datetime
```

- `OverrideStore.put(workflow_id, fingerprint, step_id, descriptor, source) -> str`
  upserts on `(workflow_id, step_id)` and returns the override id.
- `OverrideStore.get(workflow_id, fingerprint, step_id) -> OverrideRecord | None`
  returns `None` when the fingerprint differs (stale), and logs at info level.
- `OverrideStore.delete(workflow_id, step_id) -> bool`.
- `OverrideStore.list_for_workflow(workflow_id) -> tuple[OverrideRecord, ...]`.
- `RepairStore.create(...) -> str`, `get(repair_id)`,
  `list_for_workflow(workflow_id)`, and
  `list_for_run(run_id)` (match either `failed_run_id` or `retry_run_id`).
- Reject `source` values other than `pick`/`manual`; reject an empty
  descriptor or an empty clue list with `WorkflowValidationError`.

`ExecutionHistory.get_run(run_id) -> HistoryRecord | None` reuses the existing
`list_runs` row mapping and reads only the requested run.

## Controller

- `repair_step(workflow, step_id, descriptor) -> Workflow`: return a new
  workflow (same `workflow_id`, no mutation) with the descriptor replaced;
  validate the result and raise `WorkflowValidationError` for an unknown step.
- `save_override(workflow, step_id, descriptor, source) -> str`: apply the
  descriptor first, compute the fingerprint over the **updated** workflow, then
  persist. This is the fingerprint the retry will recompute.
- `retry_from_step(approval, *, failed_run_id, step_id, override_id) ->
  WorkflowRun`:
  1. `workflow_for_desktop_execution(approval)` only; a forged or stale
     approval is refused.
  2. Load the override by id. Require the same `workflow_id`, the same
     fingerprint as the approved workflow, and the requested `step_id`.
  3. Require the approved step’s descriptor to equal the stored descriptor, so
     the target the user approved is exactly the target that runs.
  4. Require `history.get_run(failed_run_id)` to exist, belong to the same
     workflow id, and contain `step_id` with status `FAILED`. A successful or
     unrelated run is refused.
  5. Run through the existing `run_desktop_approved` path with
     `start_at_step_id=step_id` and `overrides={step_id: descriptor}`, so the
     kill switch, approval re-check, cleanup, and history persistence stay in
     one place. Add the two keyword-only parameters there with defaults; do not
     duplicate that logic.
  6. After the retry run exists (pass or fail), write the repair row with
     `retry_run_id=run.run_id` and return the run.
- `record_repair(*, workflow_id, failed_run_id, retry_run_id, step_id,
  override_id) -> str`: refuse when the retry run is not in history.
- `list_repairs(workflow_id) -> tuple[RepairRecord, ...]` for U3-9.

A retry without a gate-issued approval for the updated workflow must be
refused. The service must never call `approve_desktop_workflow` on the user’s
behalf; the UI obtains the fresh approval after showing the new target. This is
the safe reading of “fresh approval” and keeps the approval gate explicit.

## Existing tests

`tests/test_migrations.py` currently hard-codes version 1 and appends a
failing migration labelled 2. Update it or CI will fail:

- fresh database asserts `database.SCHEMA_VERSION` (now 2);
- legacy upgrade asserts `database.SCHEMA_VERSION`;
- the failing-migration test uses the next free version (3) and expects
  `user_version` to stay at 2 after rollback;
- add `test_migration_2_creates_overrides_and_repairs` and assert the pre-v2
  backup exists.

## Tests (exact names; fake providers only)

`tests/test_overrides.py`:

- `test_override_round_trips_across_a_restart`
- `test_a_changed_workflow_fingerprint_invalidates_the_override`
- `test_a_corrupt_override_is_ignored_not_applied`
- `test_delete_removes_only_the_selected_step`
- `test_an_unknown_source_is_rejected`

`tests/test_repair.py`:

- `test_retry_starts_at_the_failed_step`
- `test_prior_steps_are_marked_not_repeated`
- `test_prior_steps_are_not_reported_as_succeeded`
- `test_retry_requires_a_fresh_approval`
- `test_retry_refuses_a_stale_override`
- `test_retry_refuses_a_run_that_did_not_fail_at_that_step`
- `test_retry_refuses_an_override_for_a_different_workflow`
- `test_override_evidence_names_the_step`
- `test_history_links_failed_repair_and_retry`
- `test_retry_survives_a_restart`

Use a fake desktop action provider that records calls; no test may move the
real mouse or type into a real window.

## Acceptance and evidence

- All named tests pass.
- `ruff format .`, `ruff check .`, `pytest -q` pass.
- Paste a JSON run report showing the prior steps `SKIPPED` with the exact
  message and the retry step carrying `override_applied=<step_id>`.
- Paste the migration test line and the `PRAGMA user_version` value.
- No gate is called. No real-desktop run is needed.
