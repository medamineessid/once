"""Retry from a failed step: fresh approval, skipped prior steps, linked history."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from controller.service import WorkflowService
from engine.desktop import DesktopApproval, approve_desktop_workflow
from engine.errors import WorkflowValidationError
from engine.resolve.models import Clue, ClueKind, SafetyClass, Surface
from engine.workflow import (
    NOT_REPEATED_MESSAGE,
    StepDescriptor,
    StepKind,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowStatus,
    WorkflowStep,
    workflow_fingerprint,
)
from storage.database import connect
from storage.history import ExecutionHistory
from storage.overrides import OverrideStore, RepairStore, RepairStores
from storage.workflows import load_workflow

WINDOW = {"title": "Once demo"}
CLICK_TARGET = {
    "window": WINDOW,
    "element": {"class_name": "DemoEditClass", "control_type": "Edit"},
    "interaction": "invoke",
}


def new_descriptor(name: str = "Save") -> StepDescriptor:
    """The target a person picks to replace one that no longer resolves."""
    return StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(kind=ClueKind.NAME, value=name, group="window"),),
    )


def element_descriptor(
    name: str = "Renamed",
    *,
    automation_id: str = "0",
    role: str = "ListItem",
) -> StepDescriptor:
    """A picked element as the real pick path describes it."""
    return StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(
            Clue(kind=ClueKind.NAME, value=name, group="element.name"),
            Clue(kind=ClueKind.AUTOMATION_ID, value=automation_id, group="element.id"),
            Clue(kind=ClueKind.ROLE, value=role, group="element.role"),
            Clue(kind=ClueKind.PROCESS, value="explorer.exe", group="element.process"),
        ),
    )


class FakeDesktop:
    """A fake provider that records calls and fails the click on demand."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail_click = True

    def click_element(self, target_json: str) -> StepResult:
        self.calls.append(target_json)
        if self.fail_click:
            return StepResult("", StepStatus.FAILED, "The control was not found.")
        return StepResult("", StepStatus.SUCCEEDED, "The element was clicked.")


def workflow(marker: Path) -> Workflow:
    """A two-step workflow whose second step fails until it is repaired."""
    return Workflow(
        "repair-flow",
        "Repair a changed control",
        (
            WorkflowStep(
                "check",
                "Check the marker file",
                StepKind.VERIFY_PATH_EXISTS,
                "The marker file exists.",
                target=str(marker),
            ),
            WorkflowStep(
                "click",
                "Open the saved file",
                StepKind.CLICK_UI_ELEMENT,
                "The element was clicked.",
                target=json.dumps(CLICK_TARGET),
                descriptor=new_descriptor("Old"),
                safety=SafetyClass.REVERSIBLE,
            ),
        ),
    )


def setup(tmp_path: Path) -> tuple[WorkflowService, sqlite3.Connection, FakeDesktop]:
    """A service with fake providers and a real migrated database."""
    connection = connect(tmp_path / "once.db")
    actions = FakeDesktop()
    service = WorkflowService(
        history=ExecutionHistory(connection),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=actions,
        window_inspector=lambda target: ("title=demo",),
        ui_element_inspector=lambda target: ("automation_id=x",),
        repair_stores=RepairStores.for_connection(connection),
    )
    return service, connection, actions


def failed_once(
    tmp_path: Path,
) -> tuple[WorkflowService, sqlite3.Connection, FakeDesktop, Workflow, object]:
    """Run the workflow once so its click step fails."""
    service, connection, actions = setup(tmp_path)
    flow = workflow(tmp_path / "marker.txt")
    (tmp_path / "marker.txt").write_text("marker", encoding="utf-8")
    run = service.run_desktop_approved(approve_desktop_workflow(flow), allowed_root=tmp_path)

    assert run.results[-1].status is StepStatus.FAILED
    assert actions.calls, "the fake provider must have been asked to click"
    return service, connection, actions, flow, run


def repaired(
    tmp_path: Path,
) -> tuple[WorkflowService, sqlite3.Connection, FakeDesktop, Workflow, object, str]:
    """Fail once, save and approve a new target, then retry from that step."""
    service, connection, actions, flow, failed = failed_once(tmp_path)
    updated = service.repair_step(flow, "click", new_descriptor())
    override_id = service.save_override(flow, "click", new_descriptor())
    approval = approve_desktop_workflow(updated)
    actions.fail_click = False
    run = service.retry_from_step(
        approval,
        failed_run_id=failed.run_id,
        step_id="click",
        override_id=override_id,
    )
    return service, connection, actions, updated, run, override_id


def test_repair_rebuilds_the_declared_target_for_the_saved_control(tmp_path: Path) -> None:
    service, _connection, _actions = setup(tmp_path)
    flow = workflow(tmp_path / "marker.txt")
    descriptor = element_descriptor()

    updated = service.repair_step(flow, "click", descriptor)

    target = json.loads(updated.steps[1].target or "{}")
    assert target["element"] == {
        "automation_id": "0",
        "control_type": "ListItem",
        "name": "Renamed",
    }
    assert target["window"] == CLICK_TARGET["window"]
    assert target["interaction"] == "invoke"


def test_retry_gives_the_provider_the_picked_target_without_smart_replay(
    tmp_path: Path,
) -> None:
    service, _connection, actions, flow, failed = failed_once(tmp_path)
    assert service.smart_replay_enabled is False
    descriptor = element_descriptor()
    override_id = service.save_override(flow, "click", descriptor)
    approval = approve_desktop_workflow(service.repair_step(flow, "click", descriptor))
    actions.fail_click = False

    run = service.retry_from_step(
        approval,
        failed_run_id=failed.run_id,
        step_id="click",
        override_id=override_id,
    )

    assert run.status is WorkflowStatus.SUCCEEDED
    sent = json.loads(actions.calls[-1])
    assert sent["element"]["name"] == "Renamed"
    assert sent["element"]["control_type"] == "ListItem"


def test_retry_starts_at_the_failed_step(tmp_path: Path) -> None:
    _, _, actions, _, run, _ = repaired(tmp_path)

    assert tuple(result.step_id for result in run.results) == ("check", "click")
    assert run.results[1].status is StepStatus.SUCCEEDED
    assert len(actions.calls) == 2


def test_prior_steps_are_marked_not_repeated(tmp_path: Path) -> None:
    _, _, _, _, run, _ = repaired(tmp_path)

    assert run.results[0].status is StepStatus.SKIPPED
    assert run.results[0].message == NOT_REPEATED_MESSAGE


def test_prior_steps_are_not_reported_as_succeeded(tmp_path: Path) -> None:
    _, _, _, _, run, _ = repaired(tmp_path)

    assert run.results[0].status is not StepStatus.SUCCEEDED
    assert run.results[0].status is not StepStatus.VERIFIED


def test_retry_requires_a_fresh_approval(tmp_path: Path) -> None:
    service, _, _, flow, failed = failed_once(tmp_path)
    override_id = service.save_override(flow, "click", new_descriptor())
    forged = object.__new__(DesktopApproval)

    with pytest.raises(WorkflowValidationError, match="approval"):
        service.retry_from_step(
            forged,
            failed_run_id=failed.run_id,
            step_id="click",
            override_id=override_id,
        )


def test_retry_refuses_a_stale_override(tmp_path: Path) -> None:
    service, _, _, flow, failed = failed_once(tmp_path)
    override_id = service.save_override(flow, "click", new_descriptor("Old"))
    changed = service.repair_step(flow, "click", new_descriptor("New"))
    approval = approve_desktop_workflow(changed)

    with pytest.raises(WorkflowValidationError, match="out of date"):
        service.retry_from_step(
            approval,
            failed_run_id=failed.run_id,
            step_id="click",
            override_id=override_id,
        )


def test_retry_refuses_a_run_that_did_not_fail_at_that_step(tmp_path: Path) -> None:
    service, _, actions, flow, _ = failed_once(tmp_path)
    updated = service.repair_step(flow, "click", new_descriptor())
    override_id = service.save_override(flow, "click", new_descriptor())
    approval = approve_desktop_workflow(updated)
    actions.fail_click = False
    succeeded = service.run_desktop_approved(approve_desktop_workflow(flow), allowed_root=tmp_path)

    with pytest.raises(WorkflowValidationError, match="did not fail"):
        service.retry_from_step(
            approval,
            failed_run_id=succeeded.run_id,
            step_id="click",
            override_id=override_id,
        )


def test_retry_refuses_an_override_for_a_different_workflow(tmp_path: Path) -> None:
    service, _, _, flow, failed = failed_once(tmp_path)
    other = Workflow("other-flow", "Another workflow", flow.steps)
    override_id = service.save_override(other, "click", new_descriptor())
    approval = approve_desktop_workflow(service.repair_step(flow, "click", new_descriptor()))

    with pytest.raises(WorkflowValidationError, match="different workflow"):
        service.retry_from_step(
            approval,
            failed_run_id=failed.run_id,
            step_id="click",
            override_id=override_id,
        )


def test_run_desktop_approved_refuses_an_override_the_approval_never_saw(
    tmp_path: Path,
) -> None:
    """A direct caller cannot swap an approved target after the gate."""
    service, _, actions = setup(tmp_path)
    flow = workflow(tmp_path / "marker.txt")
    (tmp_path / "marker.txt").write_text("marker", encoding="utf-8")
    approval = approve_desktop_workflow(flow)
    actions.fail_click = False
    unapproved = new_descriptor("Unapproved")
    missing = new_descriptor()

    with pytest.raises(WorkflowValidationError, match="not part of the approved workflow"):
        service.run_desktop_approved(
            approval,
            allowed_root=tmp_path,
            overrides={"click": unapproved},
        )

    with pytest.raises(WorkflowValidationError, match="not part of this workflow"):
        service.run_desktop_approved(
            approval,
            allowed_root=tmp_path,
            overrides={"missing": missing},
        )

    assert actions.calls == []


def test_override_evidence_names_the_step(tmp_path: Path) -> None:
    _, connection, _, updated, run, _ = repaired(tmp_path)

    assert "override_applied=click" in run.results[1].evidence
    persisted = ExecutionHistory(connection).get_run(run.run_id)
    assert persisted is not None
    assert "override_applied=click" in persisted.run.results[1].evidence
    assert workflow_fingerprint(updated) != workflow_fingerprint(workflow(tmp_path / "marker.txt"))


def test_retry_verifies_a_path_step_inside_the_authorized_folder(tmp_path: Path) -> None:
    """A retry after the repaired step needs the authorized folder, and uses it."""
    service, _, actions = setup(tmp_path)
    marker = tmp_path / "marker.txt"
    marker.write_text("marker", encoding="utf-8")
    flow = Workflow(
        "verify-after-repair",
        "Click, then verify",
        (
            WorkflowStep(
                "click",
                "Open the saved file",
                StepKind.CLICK_UI_ELEMENT,
                "The element was clicked.",
                target=json.dumps(CLICK_TARGET),
                descriptor=new_descriptor("Old"),
                safety=SafetyClass.REVERSIBLE,
            ),
            WorkflowStep(
                "verify",
                "Check the marker file",
                StepKind.VERIFY_PATH_EXISTS,
                "The marker file exists.",
                target=str(marker),
            ),
        ),
    )
    failed = service.run_desktop_approved(approve_desktop_workflow(flow), allowed_root=tmp_path)
    override_id = service.save_override(flow, "click", new_descriptor())
    approval = approve_desktop_workflow(service.repair_step(flow, "click", new_descriptor()))
    actions.fail_click = False

    retry = service.retry_from_step(
        approval,
        failed_run_id=failed.run_id,
        step_id="click",
        override_id=override_id,
        allowed_root=tmp_path,
    )

    assert retry.results[1].status is StepStatus.VERIFIED
    assert f"path={marker}" in retry.results[1].evidence


def test_a_cancelled_retry_is_reported_and_still_linked(tmp_path: Path) -> None:
    """Stopping a retry is a real outcome, not a silent success or a lost link."""
    service, _, actions, flow, failed = failed_once(tmp_path)
    override_id = service.save_override(flow, "click", new_descriptor())
    approval = approve_desktop_workflow(service.repair_step(flow, "click", new_descriptor()))
    actions.fail_click = False
    calls_before = len(actions.calls)

    run = service.retry_from_step(
        approval,
        failed_run_id=failed.run_id,
        step_id="click",
        override_id=override_id,
        cancel_check=lambda: True,
    )

    assert run.status is WorkflowStatus.CANCELLED
    assert run.results[1].status is StepStatus.SKIPPED
    assert "cancelled" in run.results[1].message.casefold()
    assert len(actions.calls) == calls_before, "a cancelled retry must not act"
    repairs = service.list_repairs(flow.workflow_id)
    assert len(repairs) == 1
    assert repairs[0].retry_run_id == run.run_id


def test_history_links_failed_repair_and_retry(tmp_path: Path) -> None:
    _, connection, _, updated, run, override_id = repaired(tmp_path)
    service = WorkflowService(
        history=ExecutionHistory(connection),
        repair_stores=RepairStores.for_connection(connection),
    )

    repairs = service.list_repairs(updated.workflow_id)

    assert len(repairs) == 1
    assert repairs[0].override_id == override_id
    assert repairs[0].step_id == "click"
    assert repairs[0].failed_run_id != run.run_id
    assert repairs[0].retry_run_id == run.run_id
    assert ExecutionHistory(connection).get_run(repairs[0].failed_run_id) is not None


def test_a_saved_target_is_found_after_a_restart(tmp_path: Path) -> None:
    service, connection, _actions, flow, _failed = failed_once(tmp_path)
    descriptor = new_descriptor("Saved")
    override_id = service.save_override(flow, "click", descriptor)
    service.save(flow)
    connection.close()

    reopened = connect(tmp_path / "once.db")
    restarted = WorkflowService(
        history=ExecutionHistory(reopened),
        repair_stores=RepairStores.for_connection(reopened),
    )
    # Activity reloads the workflow from disk after a restart; the descriptor
    # that was picked is not in that file, only in SQLite.
    reloaded = load_workflow(tmp_path / "workflows" / "repair-flow.json")
    found = restarted.saved_override_for_step(reloaded, "click")

    assert found is not None
    assert found.override_id == override_id
    assert found.descriptor == descriptor
    reopened.close()


def test_a_saved_target_is_not_found_after_the_workflow_changes(tmp_path: Path) -> None:
    service, _connection, _actions, flow, _failed = failed_once(tmp_path)
    service.save_override(flow, "click", new_descriptor("Saved"))
    changed = replace(
        flow,
        steps=(replace(flow.steps[0], name="Check again"), flow.steps[1]),
    )

    assert service.saved_override_for_step(changed, "click") is None


def test_the_real_app_data_service_exposes_repair_storage(tmp_path: Path) -> None:
    service = WorkflowService.for_app_data(tmp_path / "app")
    flow = workflow(tmp_path / "marker.txt")

    assert service.list_repairs(flow.workflow_id) == ()
    override_id = service.save_override(flow, "click", new_descriptor())

    assert service.list_overrides(flow.workflow_id)[0].override_id == override_id


def test_retry_survives_a_restart(tmp_path: Path) -> None:
    _, connection, _, updated, run, override_id = repaired(tmp_path)
    fingerprint = workflow_fingerprint(updated)
    connection.close()

    reopened = connect(tmp_path / "once.db")
    record = OverrideStore(reopened).get(updated.workflow_id, fingerprint, "click")
    repairs = RepairStore(reopened).list_for_run(run.run_id)

    assert record is not None
    assert record.override_id == override_id
    assert repairs
    assert repairs[0].retry_run_id == run.run_id
    assert ExecutionHistory(reopened).get_run(run.run_id) is not None
    reopened.close()
