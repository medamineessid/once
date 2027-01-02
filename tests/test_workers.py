"""Tests for the Qt worker boundary around controller execution."""

from __future__ import annotations

import json

from PySide6.QtCore import QThread
from pytestqt.qtbot import QtBot

from controller.service import WorkflowService
from engine.workflow import StepKind, Workflow, WorkflowStep
from ui.workers import WorkflowWorker


def test_worker_emits_completed_workflow(qtbot: QtBot) -> None:
    workflow = Workflow(
        "worker",
        "Worker",
        (WorkflowStep("step", "Step", StepKind.REPORT, "Done"),),
    )
    worker = WorkflowWorker(WorkflowService(), workflow)
    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    with qtbot.waitSignal(worker.finished, timeout=2000) as signal:
        thread.start()
    # The only step is a report, so the run observed and performed nothing.
    assert signal.args[0].status.value == "OBSERVATION_ONLY"
    thread.quit()
    thread.wait()


def test_worker_can_record_history_from_worker_thread(qtbot: QtBot, tmp_path) -> None:
    service = WorkflowService.for_app_data(tmp_path / "app-data")
    workflow = Workflow(
        "worker-history",
        "Worker history",
        (WorkflowStep("step", "Step", StepKind.REPORT, "Done"),),
    )
    worker = WorkflowWorker(service, workflow)
    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    with qtbot.waitSignal(worker.finished, timeout=2000):
        thread.start()
    thread.quit()
    thread.wait()

    assert service.history()[0].workflow_id == "worker-history"
    service.close()


def test_worker_emits_failure_for_invalid_workflow(qtbot: QtBot) -> None:
    workflow = Workflow(
        "worker",
        "Worker",
        (WorkflowStep("", "Invalid", StepKind.REPORT, "Invalid"),),
    )
    worker = WorkflowWorker(WorkflowService(), workflow)
    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    with qtbot.waitSignal(worker.failed, timeout=2000) as signal:
        thread.start()
    assert "workflow step needs an ID" in signal.args[0]
    thread.quit()
    thread.wait()


def test_worker_passes_allowed_root_to_the_fallback_run(qtbot: QtBot, tmp_path) -> None:
    marker = tmp_path / "marker.txt"
    marker.write_text("marker", encoding="utf-8")
    workflow = Workflow(
        "worker-path",
        "Worker path",
        (
            WorkflowStep(
                "check",
                "Check the marker",
                StepKind.INSPECT_PATH,
                "Path inspected.",
                target=str(marker),
            ),
        ),
    )
    worker = WorkflowWorker(WorkflowService(), workflow, allowed_root=tmp_path)
    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    with qtbot.waitSignal(worker.finished, timeout=2000) as signal:
        thread.start()
    thread.quit()
    thread.wait()

    assert signal.args[0].results[0].status.value == "VERIFIED"


def test_worker_refuses_mutating_workflow_without_approval(qtbot: QtBot) -> None:
    """P0-03: the UI worker cannot run a desktop mutation through the fallback."""
    workflow = Workflow(
        "worker-mutation",
        "Mutation without approval",
        (
            WorkflowStep(
                "type",
                "Type into a window",
                StepKind.TYPE_TEXT,
                "Text entered.",
                target=json.dumps(
                    {
                        "window": {"title": "Once worker test", "class_name": "WorkerWindow"},
                        "element": {"class_name": "Edit", "control_type": "Edit"},
                        "text": "must not be typed",
                    }
                ),
            ),
        ),
    )
    worker = WorkflowWorker(WorkflowService(), workflow)
    thread = QThread()
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    with qtbot.waitSignal(worker.failed, timeout=2000) as signal:
        thread.start()
    assert "approval" in signal.args[0]
    thread.quit()
    thread.wait()
