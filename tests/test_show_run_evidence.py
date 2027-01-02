"""The read-only run evidence helper prints ids, steps and evidence honestly."""

from __future__ import annotations

from datetime import UTC, datetime

from engine.workflow import (
    StepResult,
    StepStatus,
    WorkflowRun,
    WorkflowStatus,
)
from scripts.show_run_evidence import read_recent_runs
from storage.database import connect
from storage.history import ExecutionHistory


def _run(tmp_path) -> WorkflowRun:
    connection = connect(tmp_path / "once.db")
    now = datetime.now(UTC)
    run = WorkflowRun(
        run_id="run-1",
        workflow_id="repair-flow",
        status=WorkflowStatus.SUCCEEDED,
        results=(
            StepResult("check", StepStatus.SKIPPED, "Not repeated: completed in an earlier run."),
            StepResult(
                "click",
                StepStatus.SUCCEEDED,
                "The element was clicked.",
                evidence=("override_applied=click",),
            ),
        ),
        started_at=now,
        finished_at=now,
    )
    ExecutionHistory(connection).record(run)
    connection.close()
    return run


def test_recent_runs_include_step_evidence(tmp_path) -> None:
    _run(tmp_path)

    runs = read_recent_runs(tmp_path / "once.db", 5)

    assert len(runs) == 1
    assert runs[0]["run_id"] == "run-1"
    steps = runs[0]["steps"]
    assert steps[0]["status"] == "SKIPPED"  # type: ignore[index]
    assert steps[1]["evidence"] == ["override_applied=click"]  # type: ignore[index]


def test_recent_runs_are_limited_to_the_newest(tmp_path) -> None:
    _run(tmp_path)

    runs = read_recent_runs(tmp_path / "once.db", 1)

    assert len(runs) == 1
    assert runs[0]["steps"][1]["step_id"] == "click"  # type: ignore[index]
