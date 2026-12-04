"""The fallback run path refuses desktop mutations without an approval.

P0-03: no desktop mutation may run without a `DesktopApproval` produced by
`engine.desktop.approve_desktop_workflow`. The fallback path must refuse, not
silently run the step, and it must refuse before any earlier step runs.
"""

from __future__ import annotations

import json

import pytest

from controller.service import WorkflowService
from engine.errors import WorkflowValidationError
from engine.workflow import StepKind, StepStatus, Workflow, WorkflowStatus, WorkflowStep

TYPE_TARGET = json.dumps(
    {
        "window": {"title": "Once policy test", "class_name": "PolicyWindow"},
        "element": {"class_name": "Edit", "control_type": "Edit"},
        "text": "must not be typed",
    }
)
CLICK_TARGET = json.dumps(
    {
        "window": {"title": "Once policy test", "class_name": "PolicyWindow"},
        "element": {"automation_id": "save", "control_type": "Button"},
    }
)


class _RecordingDesktopActions:
    """A provider that records any call and fails the test if one arrives."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def type_text(self, _target_json: str) -> None:
        self.calls.append("TYPE_TEXT")
        raise AssertionError("a mutating step reached the desktop provider")

    def click_element(self, _target_json: str) -> None:
        self.calls.append("CLICK_UI_ELEMENT")
        raise AssertionError("a mutating step reached the desktop provider")


def _service(actions: _RecordingDesktopActions | None = None) -> WorkflowService:
    return WorkflowService(desktop_actions=actions or _RecordingDesktopActions())


def test_run_workflow_refuses_type_text() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow(
        "policy-type",
        "Type without approval",
        (
            WorkflowStep(
                "type",
                "Type into a window",
                StepKind.TYPE_TEXT,
                "Text entered.",
                target=TYPE_TARGET,
            ),
        ),
    )

    with pytest.raises(WorkflowValidationError, match="approval"):
        _service(actions).run_workflow(workflow)

    assert actions.calls == []


def test_run_workflow_refuses_click_ui_element() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow(
        "policy-click",
        "Click without approval",
        (
            WorkflowStep(
                "click",
                "Click a button",
                StepKind.CLICK_UI_ELEMENT,
                "Button clicked.",
                target=CLICK_TARGET,
            ),
        ),
    )

    with pytest.raises(WorkflowValidationError, match="approval"):
        _service(actions).run_workflow(workflow)

    assert actions.calls == []


def test_run_workflow_refuses_before_any_earlier_step_runs() -> None:
    """A mutation anywhere in the workflow refuses the whole run up front."""
    actions = _RecordingDesktopActions()
    completed_steps: list[str] = []
    workflow = Workflow(
        "policy-mixed",
        "Report then type",
        (
            WorkflowStep("report", "Record an observation", StepKind.REPORT, "Observed."),
            WorkflowStep(
                "type",
                "Type into a window",
                StepKind.TYPE_TEXT,
                "Text entered.",
                target=TYPE_TARGET,
            ),
        ),
    )

    with pytest.raises(WorkflowValidationError, match="approval"):
        _service(actions).run_workflow(
            workflow,
            progress_callback=lambda result: completed_steps.append(result.step_id),
        )

    assert actions.calls == []
    assert completed_steps == []


def test_read_only_workflow_still_runs() -> None:
    """The refusal is narrow: inspection and reporting remain runnable."""
    service = _service()
    workflow = Workflow(
        "policy-report",
        "Read-only control",
        (WorkflowStep("report", "Record an observation", StepKind.REPORT, "Observed."),),
    )

    run = service.run_workflow(workflow)

    assert run.status is WorkflowStatus.OBSERVATION_ONLY
    assert run.results[0].status is StepStatus.OBSERVED
