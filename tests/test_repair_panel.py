"""The repair panel: show the failed step, save a picked target, retry that step.

The panel never performs desktop actions itself. These tests inject a fake
pick service (so no real pointer or UI Automation is used) and drive the real
controller against fake desktop adapters and a migrated SQLite database.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from pathlib import Path
from threading import Event

import pytest
from PySide6.QtCore import Qt, QThread

from controller.pick import PickResult
from controller.service import WorkflowService
from engine.desktop import approve_desktop_workflow
from engine.resolve.models import Clue, ClueKind, SafetyClass, Surface
from engine.workflow import (
    NOT_REPEATED_MESSAGE,
    StepDescriptor,
    StepKind,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowStep,
)
from storage.database import connect
from storage.history import ExecutionHistory
from storage.overrides import RepairStores
from ui.pages.repair import RepairPage
from ui.shell import MainWindow, ShellPages
from ui.strings import (
    REPAIR_BUSY_TITLE,
    REPAIR_NO_FAILURE_TITLE,
    REPAIR_SAVED_TARGET_TITLE,
    REPAIR_STALE_TARGET_TITLE,
)
from ui.workers import RepairRetryWorker


@pytest.fixture(autouse=True)
def _qt_application(qapp):
    """Every page needs a live QApplication, not only the tests that use qtbot."""
    return qapp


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


class FakeDesktop:
    """A fake provider that fails the click until the target is repaired."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail_click = True

    def click_element(self, target_json: str) -> StepResult:
        self.calls.append(target_json)
        if self.fail_click:
            return StepResult("", StepStatus.FAILED, "The control was not found.")
        return StepResult("", StepStatus.SUCCEEDED, "The element was clicked.")


class FakePickService:
    """Records start/stop and converts every outcome to the scripted target."""

    def __init__(self, result: PickResult) -> None:
        self.result = result
        self.started = 0
        self.stopped = 0

    def start(self) -> None:
        self.started += 1

    def stop(self) -> None:
        self.stopped += 1

    @property
    def active(self) -> bool:
        return self.started > self.stopped

    def convert(self, outcome: object) -> PickResult:
        del outcome  # the fake target is scripted by the test
        return self.result


class PickFactory:
    """The factory shape the page expects, keeping the callback for the test."""

    def __init__(self, result: PickResult) -> None:
        self.service = FakePickService(result)
        self.on_pick = None

    def __call__(self, on_pick):
        self.on_pick = on_pick
        return self.service

    def pick(self) -> None:
        """Deliver one outcome exactly as the pointer thread would."""
        assert self.on_pick is not None, "the page must start pointing first"
        self.on_pick(object())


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
                target=json.dumps(
                    {
                        "window": WINDOW,
                        "element": {"name": "marker.txt", "control_type": "ListItem"},
                        "interaction": "invoke",
                    }
                ),
                descriptor=new_descriptor("Old"),
                safety=SafetyClass.REVERSIBLE,
            ),
        ),
    )


def service_with_history(
    tmp_path: Path,
) -> tuple[WorkflowService, sqlite3.Connection, FakeDesktop, Workflow, object]:
    """Run the workflow once with fake adapters so its click step fails."""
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
    (tmp_path / "marker.txt").write_text("marker", encoding="utf-8")
    flow = workflow(tmp_path / "marker.txt")
    run = service.run_desktop_approved(approve_desktop_workflow(flow), allowed_root=tmp_path)
    assert run.results[-1].status is StepStatus.FAILED
    return service, connection, actions, flow, run


def open_panel(
    service: WorkflowService,
    flow: Workflow,
    run: object,
    factory: PickFactory,
) -> RepairPage:
    """Build a page already showing the failed step."""
    page = RepairPage(pick_factory=factory)
    page.set_service(service)
    assert page.open_for(flow, run) is True
    return page


def test_the_panel_shows_the_failed_step_and_the_reason(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    page = open_panel(service, flow, run, PickFactory(PickResult(new_descriptor())))

    assert page.selected_step_id == "click"
    assert page.failed_run_id == run.run_id
    step_text = page._step_label.text()
    assert "Open the saved file" in step_text
    assert "The control was not found" in step_text


def test_the_panel_shows_the_saved_target_it_will_replace(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    page = open_panel(service, flow, run, PickFactory(PickResult(new_descriptor())))

    assert "Name: Old" in page._target_label.text()


def test_a_run_that_did_not_fail_offers_nothing_to_repair(tmp_path: Path) -> None:
    service, _connection, actions, flow, _failed = service_with_history(tmp_path)
    actions.fail_click = False
    succeeded = service.run_desktop_approved(approve_desktop_workflow(flow), allowed_root=tmp_path)
    page = RepairPage(pick_factory=PickFactory(PickResult(new_descriptor())))
    page.set_service(service)

    assert page.open_for(flow, succeeded) is False
    assert page.selected_step_id is None
    assert page._content.isHidden() is True
    assert page._banner.title_text == REPAIR_NO_FAILURE_TITLE
    assert page._banner.isHidden() is False


def test_a_picked_control_is_shown_before_it_is_saved(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(new_descriptor("Save")))
    page = open_panel(service, flow, run, factory)

    page._start_pick()
    factory.pick()

    assert "Name: Save" in page._target_label.text()
    assert page._save_button.isEnabled() is True
    assert page.saved_override_id is None
    assert service.list_overrides(flow.workflow_id) == ()


def test_saving_the_target_persists_it_for_that_step_only(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(new_descriptor("Save")))
    page = open_panel(service, flow, run, factory)

    page._start_pick()
    factory.pick()
    page._save_target()

    records = service.list_overrides(flow.workflow_id)
    assert len(records) == 1
    assert records[0].step_id == "click"
    assert page.saved_override_id == records[0].override_id
    assert page._retry_button.isEnabled() is True
    assert page._save_button.isEnabled() is False


def test_a_saved_target_is_restored_when_the_panel_reopens(tmp_path: Path) -> None:
    """A saved target survives leaving the panel and is offered without a re-pick."""
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(new_descriptor("Save")))
    first = open_panel(service, flow, run, factory)
    first._start_pick()
    factory.pick()
    first._save_target()
    saved_id = first.saved_override_id

    second = open_panel(service, flow, run, PickFactory(PickResult(new_descriptor("Other"))))

    assert second.saved_override_id == saved_id
    assert second._retry_button.isEnabled() is True
    assert second._save_button.isEnabled() is False
    assert "Name: Save" in second._target_label.text()
    assert second._banner.title_text == REPAIR_SAVED_TARGET_TITLE


def test_a_saved_target_is_not_restored_after_the_workflow_changes(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(new_descriptor("Save")))
    first = open_panel(service, flow, run, factory)
    first._start_pick()
    factory.pick()
    first._save_target()
    changed = replace(
        flow,
        steps=(replace(flow.steps[0], name="Check again"), flow.steps[1]),
    )

    assert first.open_for(changed, run) is True

    assert first.saved_override_id is None
    assert first._retry_button.isEnabled() is False
    assert "Name: Old" in first._target_label.text()
    assert first._banner.title_text == REPAIR_STALE_TARGET_TITLE


def test_a_refused_pick_is_shown_and_saves_nothing(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(None, "That is Once's own window."))
    page = open_panel(service, flow, run, factory)

    page._start_pick()
    factory.pick()

    assert "That is Once's own window." in page._banner.body_text
    assert page._save_button.isEnabled() is False
    assert service.list_overrides(flow.workflow_id) == ()


def test_retry_is_refused_until_a_target_is_saved(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    page = open_panel(service, flow, run, PickFactory(PickResult(new_descriptor())))

    page._start_pick()
    page._approve_and_retry()

    assert page._thread is None
    assert page.saved_override_id is None


def test_closing_the_panel_stops_pointing(tmp_path: Path) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(new_descriptor()))
    page = open_panel(service, flow, run, factory)

    page._start_pick()
    assert factory.service.active is True
    page.close_panel()

    assert factory.service.stopped >= 1
    assert factory.service.active is False


def test_the_retry_marks_prior_steps_not_repeated(tmp_path: Path, qtbot) -> None:
    service, _connection, actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(new_descriptor("Save")))
    page = open_panel(service, flow, run, factory)
    qtbot.addWidget(page)

    page._start_pick()
    factory.pick()
    page._save_target()
    actions.fail_click = False

    with qtbot.waitSignal(page.retry_finished, timeout=15000) as blocker:
        page._approve_and_retry()
    retry = blocker.args[0]

    assert retry.results[0].status is StepStatus.SKIPPED
    assert retry.results[0].message == NOT_REPEATED_MESSAGE
    assert retry.results[1].status is StepStatus.SUCCEEDED
    assert "override_applied=click" in retry.results[1].evidence
    assert "Not repeated" in page._results_label.text()
    assert "Open the saved file" in page._history_label.text()
    qtbot.waitUntil(lambda: page._thread is None, timeout=5000)


def test_a_failed_retry_is_shown_as_failed_not_as_repaired(tmp_path: Path, qtbot) -> None:
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    factory = PickFactory(PickResult(new_descriptor("Save")))
    page = open_panel(service, flow, run, factory)
    qtbot.addWidget(page)

    page._start_pick()
    factory.pick()
    page._save_target()

    with qtbot.waitSignal(page.retry_finished, timeout=15000) as blocker:
        page._approve_and_retry()
    retry = blocker.args[0]

    assert retry.results[-1].status is StepStatus.FAILED
    history = page._history_label.text()
    assert "Open the saved file" in history
    assert "Failed" in history
    assert "was repaired" not in history
    qtbot.waitUntil(lambda: page._thread is None, timeout=5000)


def test_activity_repair_opens_the_panel_for_the_failed_run(tmp_path: Path, qtbot) -> None:
    """The Activity action reaches the page through the shell, not by hand."""
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    service.save(flow)
    window = MainWindow(service=service)
    qtbot.addWidget(window)
    window.activity_page.refresh()

    row = window.activity_page._history_list.itemWidget(window.activity_page._history_list.item(0))
    assert row.repair_button.isVisibleTo(window.activity_page) is True
    qtbot.mouseClick(row.repair_button, Qt.MouseButton.LeftButton)

    assert window.workspace.currentWidget() is window.repair_page
    assert window.repair_page.selected_step_id == "click"
    assert window.repair_page.failed_run_id == run.run_id


def test_activity_repair_does_not_replace_a_running_retry(tmp_path: Path, qtbot) -> None:
    """A live retry owns the panel until it finishes or is stopped."""
    service, _connection, _actions, flow, run = service_with_history(tmp_path)
    service.save(flow)
    window = MainWindow(service=service)
    qtbot.addWidget(window)
    window._open_repair(run)
    selected = window.repair_page.selected_step_id

    class RunningWorker:
        def cancel(self) -> None:
            pass

    window.repair_page._worker = RunningWorker()
    window._open_repair(run)

    assert window.workspace.currentWidget() is window.repair_page
    assert window.repair_page.selected_step_id == selected
    assert window.banner.title_text == REPAIR_BUSY_TITLE
    window.repair_page._worker = None


def test_a_run_without_a_failed_step_hides_the_activity_repair_action(
    tmp_path: Path, qtbot
) -> None:
    """Repair is only offered where there is a step to replace."""
    service, _connection, actions, flow, _failed = service_with_history(tmp_path)
    actions.fail_click = False
    service.run_desktop_approved(approve_desktop_workflow(flow), allowed_root=tmp_path)
    service.save(flow)
    window = MainWindow(service=service)
    qtbot.addWidget(window)
    window.activity_page.refresh()

    row = window.activity_page._history_list.itemWidget(window.activity_page._history_list.item(0))

    assert row.repair_button.isVisible() is False


def test_the_repair_worker_carries_a_cancel_check() -> None:
    """Stopping a retry must reach the engine, not just the button."""
    seen: dict[str, object] = {}

    class RecordingService:
        def retry_from_step(self, _approval, **kwargs):
            seen.update(kwargs)
            seen["cancelled_now"] = kwargs["cancel_check"]()
            return object()

    worker = RepairRetryWorker(
        RecordingService(),
        object(),
        failed_run_id="run-1",
        step_id="click",
        override_id="override-1",
    )
    worker.cancel()
    worker.run()

    assert seen["cancelled_now"] is True
    assert seen["step_id"] == "click"


def test_closing_the_window_cancels_and_joins_a_live_retry(qtbot) -> None:
    """A retry still running at window close must be stopped, then joined."""
    stopped = Event()

    class BlockingWorker:
        def cancel(self) -> None:
            stopped.set()

    class BlockingThread(QThread):
        def run(self) -> None:
            stopped.wait(5)

    page = RepairPage()
    qtbot.addWidget(page)
    thread = BlockingThread()
    page._worker = BlockingWorker()
    page._thread = thread
    thread.start()
    qtbot.waitUntil(thread.isRunning, timeout=2000)

    page.shutdown()
    cancelled = stopped.is_set()
    stopped.set()
    thread.wait(2000)

    assert cancelled is True
    assert thread.isRunning() is False
    assert page.worker is None


def test_the_shell_stop_reaches_a_live_repair_retry(qtbot) -> None:
    """The footer Stop must include the repair retry, like every other run."""

    class StubWorker:
        def __init__(self) -> None:
            self.cancelled = 0

        def cancel(self) -> None:
            self.cancelled += 1

    window = MainWindow()
    qtbot.addWidget(window)
    stub = StubWorker()
    window.repair_page._worker = stub

    window._stop_active_run()

    assert stub.cancelled == 1
    window.close()


def test_the_repair_page_keeps_activity_highlighted(qtbot) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    window._show_page(ShellPages.REPAIR)

    assert window.workspace.currentIndex() == ShellPages.REPAIR
    assert window.sidebar.is_on(ShellPages.ACTIVITY)
    window.close()
