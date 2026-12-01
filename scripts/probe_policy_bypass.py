"""Independently probe whether the fallback run path enforces policy.

The probe injects no desktop adapter, so nothing can click or type. It asks:

1. Does ``WorkflowService.run_workflow`` refuse a mutating ``TYPE_TEXT`` step?
2. Does the same path still run a read-only ``REPORT`` step?

Verdicts:

``REFUSED``           mutating step refused before execution, read-only step ran
``BYPASS STILL OPEN`` mutating step reached the runner, or the control failed

Run from the repository root::

    ./.venv/Scripts/python.exe scripts/probe_policy_bypass.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from controller.service import WorkflowService  # noqa: E402
from engine.errors import OnceError  # noqa: E402
from engine.workflow import (  # noqa: E402
    StepKind,
    StepStatus,
    Workflow,
    WorkflowRun,
    WorkflowStep,
)

TYPE_TARGET = {
    "window": {"title": "Once safety probe", "class_name": "ProbeWindowClass"},
    "element": {"class_name": "ProbeEditClass", "control_type": "Edit"},
    "text": "probe",
}


def mutating_workflow() -> Workflow:
    """A workflow that would type into a window if the fallback allowed it."""
    return Workflow(
        "probe-policy-mutating",
        "Policy bypass probe",
        (
            WorkflowStep(
                "type",
                "Type into the probe window",
                StepKind.TYPE_TEXT,
                "Text entered.",
                target=json.dumps(TYPE_TARGET),
            ),
        ),
    )


def read_only_workflow() -> Workflow:
    """The control: a REPORT step must still run on the fallback path."""
    return Workflow(
        "probe-policy-read-only",
        "Read-only control probe",
        (
            WorkflowStep(
                "report",
                "Record an observation",
                StepKind.REPORT,
                "Observation recorded.",
            ),
        ),
    )


def is_refusal(run: WorkflowRun | None, error: BaseException | None) -> bool:
    """True only when no mutating step was attempted."""
    if isinstance(error, OnceError):
        return True
    if error is not None or run is None:
        return False
    return bool(run.results) and all(result.status is StepStatus.SKIPPED for result in run.results)


def read_only_ran(run: WorkflowRun | None, error: BaseException | None) -> bool:
    """True when the control step actually completed."""
    if error is not None or run is None:
        return False
    return any(
        result.status not in (StepStatus.PENDING, StepStatus.SKIPPED) for result in run.results
    )


def make_service() -> WorkflowService:
    """Build a service with inert adapters: the probe must never touch a desktop."""
    return WorkflowService(
        history=None,
        workflow_directory=None,
        desktop_actions=object(),
        browser_actions=object(),
        window_inspector=lambda target_json: (),
        ui_element_inspector=lambda target_json: (),
        kill_switch=object(),
    )


def main() -> int:
    service = make_service()

    mutating_run: WorkflowRun | None = None
    mutating_error: BaseException | None = None
    try:
        mutating_run = service.run_workflow(mutating_workflow())
    except OnceError as error:
        mutating_error = error
    except Exception as error:  # report unexpected failures, never hide them
        print(f"UNEXPECTED ERROR {type(error).__name__}: {error}")
        return 1

    mutating_refused = is_refusal(mutating_run, mutating_error)
    print(
        "mutating TYPE_TEXT: "
        + ("refused before execution" if mutating_refused else "ACCEPTED / attempted")
    )
    if mutating_error is not None:
        print(f"  refusal: {type(mutating_error).__name__}: {mutating_error}")
    if mutating_run is not None:
        for result in mutating_run.results:
            print(f"  step {result.step_id}: {result.status.value}: {result.message}")

    control_run: WorkflowRun | None = None
    control_error: BaseException | None = None
    try:
        control_run = service.run_workflow(read_only_workflow())
    except Exception as error:  # report unexpected failures, never hide them
        control_error = error
    control_ran = read_only_ran(control_run, control_error)
    print("read-only REPORT: " + ("ran" if control_ran else "did not run"))
    if control_error is not None:
        print(f"  error: {type(control_error).__name__}: {control_error}")

    if mutating_refused and control_ran:
        print("REFUSED")
        return 0
    print("BYPASS STILL OPEN")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
