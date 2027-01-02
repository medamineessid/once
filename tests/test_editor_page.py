"""Acceptance coverage for creating an automation in the shell editor.

A1 replacement (logged as AD-018): the old single test asserted that a row
showed the internal workflow id (`automation-<uuid>`); it now types a user
name into the editor header, saves, opens into review, runs, and checks My
automations, Activity, and the review page all show the chosen name.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from PySide6.QtCore import Qt

from controller.service import WorkflowService
from engine.desktop import DesktopApproval, confirmed_destructive_steps
from engine.resolve.models import SafetyClass
from engine.workflow import (
    StepKind,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowRun,
    WorkflowStatus,
    WorkflowStep,
)
from ui.shell import MainWindow, ShellPages


def _make_window(qtbot, tmp_path) -> MainWindow:
    window = MainWindow(service=WorkflowService.for_app_data(tmp_path))
    qtbot.addWidget(window)
    window.show()
    return window


def _create_and_rename(window: MainWindow, qtbot, name: str) -> None:
    """Create a one-step automation and rename it through the editor header."""
    window._show_create_automation()
    qtbot.mouseClick(window.create_automation_page._scratch_button, Qt.MouseButton.LeftButton)
    assert window.workspace.currentWidget() is window.editor_page

    qtbot.mouseClick(window.editor_page._add_button, Qt.MouseButton.LeftButton)
    assert len(window.editor_page._session.workflow().steps) == 1

    name_input = window.editor_page._name_input
    name_input.setFocus()
    name_input.clear()
    qtbot.keyClicks(name_input, name)
    qtbot.keyClick(name_input, Qt.Key_Return)
    assert window.editor_page._session.workflow().name == name


def test_create_rename_save_lists_opens_runs_and_activity_shows_name(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    _create_and_rename(window, qtbot, "My test automation")
    qtbot.mouseClick(window.editor_page._save_button, Qt.MouseButton.LeftButton)

    assert window.workspace.currentIndex() == ShellPages.MY_AUTOMATIONS
    assert window.my_automations_page._workflow_list.count() == 1
    row = window.my_automations_page._workflow_list.itemWidget(
        window.my_automations_page._workflow_list.item(0)
    )
    assert row._name_label.text() == "My test automation"

    window.my_automations_page._workflow_list.setCurrentRow(0)
    qtbot.mouseClick(window.my_automations_page._rows[0].open_button, Qt.MouseButton.LeftButton)
    assert window.workspace.currentWidget() is window.review_page
    assert window.review_page._goal_label.text() == "My test automation"

    window._show_page_automations()
    window.my_automations_page._workflow_list.setCurrentRow(0)
    qtbot.mouseClick(window.my_automations_page._rows[0].run_button, Qt.MouseButton.LeftButton)
    qtbot.wait(50)
    qtbot.mouseClick(window.my_automations_page._rows[0].run_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: (
            "Run Observation only — nothing was performed"
            in window.my_automations_page._details_label.text()
        ),
        timeout=5000,
    )
    window._show_page_activity()
    assert window.activity_page._history_list.count() == 1
    first_activity = window.activity_page._history_list.itemWidget(
        window.activity_page._history_list.item(0)
    )
    assert first_activity is not None
    assert "My test automation" in first_activity._name_label.text()


def test_editor_rename_is_undoable_and_updates_the_field(qtbot, tmp_path) -> None:
    """The rename is a controller edit operation: Undo/Redo reverse it and
    the header field always reflects the current session name."""
    window = _make_window(qtbot, tmp_path)
    _create_and_rename(window, qtbot, "My test automation")

    qtbot.mouseClick(window.editor_page._undo_button, Qt.MouseButton.LeftButton)
    assert window.editor_page._session.workflow().name == "New automation"
    assert window.editor_page._name_input.text() == "New automation"

    qtbot.mouseClick(window.editor_page._redo_button, Qt.MouseButton.LeftButton)
    assert window.editor_page._session.workflow().name == "My test automation"
    assert window.editor_page._name_input.text() == "My test automation"


def test_clearing_the_name_keeps_previous_name_and_warns_inline(qtbot, tmp_path) -> None:
    """An empty name is never accepted: the previous name is preserved
    (modal-free inline warning) and nothing is renamed."""
    window = _make_window(qtbot, tmp_path)
    _create_and_rename(window, qtbot, "My test automation")

    name_input = window.editor_page._name_input
    name_input.setFocus()
    name_input.clear()
    qtbot.keyClick(name_input, Qt.Key_Return)

    assert window.editor_page._session.workflow().name == "My test automation"
    assert name_input.text() == "My test automation"
    assert window.editor_page._banner.isVisible()
    assert "needs a name" in window.editor_page._banner.body_text


def test_editor_actions_have_visible_button_styles(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    window._show_editor()

    assert window.editor_page._add_button.objectName() == "primaryActionButton"
    assert window.editor_page._undo_button.objectName() == "secondaryActionButton"
    assert window.editor_page._redo_button.objectName() == "secondaryActionButton"
    assert window.editor_page._save_button.objectName() == "primaryActionButton"
    assert window.editor_page._run_button.objectName() == "primaryActionButton"


def test_editor_run_forwards_the_authorized_folder(qtbot, tmp_path) -> None:
    """A path check run from the editor uses the folder chosen in Settings."""
    marker = tmp_path / "marker.txt"
    marker.write_text("marker", encoding="utf-8")
    window = _make_window(qtbot, tmp_path)
    window._service.set_allowed_root(tmp_path)
    workflow = Workflow(
        "editor-path-check",
        "Check the marker",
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
    window._service.save(workflow)
    window.editor_page.open_workflow(workflow)
    window._show_page(ShellPages.EDITOR)

    qtbot.mouseClick(window.editor_page._run_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window._editor_thread is None, timeout=10_000)

    runs = window._service.history()
    assert runs
    assert runs[0].results[0].status is StepStatus.VERIFIED


def test_editor_run_requires_a_saved_definition(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    window._show_editor()
    qtbot.mouseClick(window.editor_page._add_button, Qt.MouseButton.LeftButton)

    qtbot.mouseClick(window.editor_page._run_button, Qt.MouseButton.LeftButton)

    assert window.editor_page._banner.isVisible()
    assert window.editor_page._banner.title_text == "Save before running"
    assert window._editor_thread is None


def test_saved_editor_definition_runs_and_refreshes_activity(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    _create_and_rename(window, qtbot, "Run from editor")
    qtbot.mouseClick(window.editor_page._save_button, Qt.MouseButton.LeftButton)
    saved_path = window._service.list_saved()[0]
    workflow = window._service.load(saved_path)
    window.editor_page.open_workflow(workflow)
    window._show_page(ShellPages.EDITOR)

    qtbot.mouseClick(window.editor_page._run_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window._editor_thread is None, timeout=10_000)

    # The default automation only reports, so the honest banner is neutral.
    assert "Observation only" in window.editor_page._banner.body_text
    assert len(window._service.history()) == 1
    window._show_page_activity()
    assert window.activity_page._history_list.count() == 1


def test_editor_shows_existing_desktop_approval_gate(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    workflow = Workflow(
        "desktop-workflow",
        "Desktop task",
        (
            WorkflowStep(
                "step-1",
                "Type a value",
                StepKind.TYPE_TEXT,
                "Type a value",
                target=(
                    '{"window":{"title":"Notepad"},"element":{"class_name":"Edit"},"text":"value"}'
                ),
            ),
        ),
    )
    window.editor_page.open_workflow(workflow)
    window._show_page(ShellPages.EDITOR)

    qtbot.mouseClick(window.editor_page._run_button, Qt.MouseButton.LeftButton)

    assert window.editor_page._approval_panel.isVisible()
    assert "type text" in window.editor_page._approval_details.text().lower()
    assert "TYPE_TEXT" not in window.editor_page._approval_details.text()
    assert window._editor_thread is None


def test_editor_shows_step_result_and_evidence_in_inspector(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    window._show_editor()
    qtbot.mouseClick(window.editor_page._add_button, Qt.MouseButton.LeftButton)
    window.editor_page._canvas.select_node("step-1")

    result = StepResult(
        "step-1",
        StepStatus.SUCCEEDED,
        "The report was created.",
        ("rows=3", "redacted=true"),
    )
    window.editor_page.show_step_result(result)

    assert window.editor_page._canvas.nodes["step-1"].status == "SUCCEEDED"
    assert "Run status: SUCCEEDED" in window.editor_page._inspector.summary_text
    assert "redacted=true" in window.editor_page._inspector.summary_text


def test_editor_cancel_button_requests_run_cancellation(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    window._show_editor()
    requests: list[bool] = []
    window.editor_page.cancel_run_requested.connect(lambda: requests.append(True))
    window.editor_page.set_running(True)

    qtbot.mouseClick(window.editor_page._cancel_button, Qt.MouseButton.LeftButton)

    assert window.editor_page._cancel_button.text() == "Cancel run"
    assert requests == [True]


def test_empty_editor_add_step_button_creates_an_editable_node(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    window._show_editor()

    assert len(window.editor_page._session.workflow().steps) == 0
    qtbot.mouseClick(window.editor_page._add_button, Qt.MouseButton.LeftButton)

    assert len(window.editor_page._session.workflow().steps) == 1
    assert "New step" in window.editor_page._steps_list.item(0).text()
    window.editor_page._canvas.select_node("step-1")
    assert "New step" in window.editor_page._inspector.summary_text


def test_moved_node_is_saved_as_presentation_metadata(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    _create_and_rename(window, qtbot, "Positioned automation")
    node = window.editor_page._canvas.nodes["step-1"]
    node.setPos(321.0, 123.0)

    qtbot.mouseClick(window.editor_page._save_button, Qt.MouseButton.LeftButton)

    loaded = window._service.load_layout(window.editor_page._session.workflow().workflow_id)
    assert loaded.record is not None
    assert loaded.record.node_positions["step-1"] == (321.0, 123.0)


def test_unsaved_bar_can_stay_then_discard_definition_changes(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    _create_and_rename(window, qtbot, "Unsaved automation")

    assert window.editor_page._dirty_panel.isVisible()
    stay = next(
        button
        for button in window.editor_page._dirty_panel.findChildren(
            type(window.editor_page._save_button)
        )
        if button.text() == "Stay"
    )
    qtbot.mouseClick(stay, Qt.MouseButton.LeftButton)
    assert not window.editor_page._dirty_panel.isVisible()

    qtbot.mouseClick(window.editor_page._add_button, Qt.MouseButton.LeftButton)
    assert window.editor_page._dirty_panel.isVisible()
    discard = next(
        button
        for button in window.editor_page._dirty_panel.findChildren(
            type(window.editor_page._save_button)
        )
        if button.text() == "Discard"
    )
    qtbot.mouseClick(discard, Qt.MouseButton.LeftButton)

    assert window.editor_page._session.workflow().name == "New automation"
    assert len(window.editor_page._session.workflow().steps) == 0
    assert not window.editor_page._dirty_panel.isVisible()


def test_editor_shortcuts_undo_outside_text_fields_but_not_inside_them(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    _create_and_rename(window, qtbot, "Shortcut automation")
    assert window.editor_page._session.workflow().name == "Shortcut automation"

    name_input = window.editor_page._name_input
    name_input.setFocus()
    qtbot.keyClick(name_input, Qt.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert window.editor_page._session.workflow().name == "Shortcut automation"

    window.editor_page._canvas.setFocus()
    qtbot.keyClick(window.editor_page._canvas, Qt.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert window.editor_page._session.workflow().name == "New automation"


def test_editor_asks_for_confirmation_before_running_a_destructive_step(qtbot, tmp_path) -> None:
    from ui.pages.editor import EditorPage

    page = EditorPage()
    qtbot.addWidget(page)
    workflow = Workflow(
        "close-task",
        "Close task",
        (
            WorkflowStep(
                "close",
                "Close Notepad",
                StepKind.CLOSE_APPLICATION,
                "Close Notepad.",
                target=json.dumps({"executable": r"C:\Program Files\Example\app.exe"}),
                safety=SafetyClass.DESTRUCTIVE,
            ),
        ),
    )
    page.open_workflow(workflow)

    qtbot.mouseClick(page._run_button, Qt.MouseButton.LeftButton)

    assert page._approval_panel.isVisibleTo(page)
    assert page._approve_run_button.isEnabled() is False
    check = page._destructive_checks["close"]
    assert "Close Notepad" in check.text()
    check.setChecked(True)
    assert page._approve_run_button.isEnabled() is True

    emitted: list[object] = []
    page.run_requested.connect(emitted.append)
    page._approve_and_run()

    assert len(emitted) == 1
    approval = emitted[0]
    assert isinstance(approval, DesktopApproval)
    assert confirmed_destructive_steps(approval) == frozenset({"close"})


def test_editor_failure_banner_names_the_failed_step(qtbot, tmp_path) -> None:
    window = _make_window(qtbot, tmp_path)
    workflow = Workflow(
        "close-task",
        "Close task",
        (
            WorkflowStep(
                "close",
                "Close Notepad",
                StepKind.CLOSE_APPLICATION,
                "Close Notepad.",
                target=json.dumps({"executable": r"C:\Program Files\Example\app.exe"}),
                safety=SafetyClass.DESTRUCTIVE,
            ),
        ),
    )
    window._editor_workflow = workflow
    run = WorkflowRun(
        run_id="run-1",
        workflow_id="close-task",
        status=WorkflowStatus.FAILED,
        results=(
            StepResult(
                "close",
                StepStatus.FAILED,
                "This step can delete or change data, so Once stopped before performing it.",
            ),
        ),
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )

    window._on_editor_finished(run)

    body = window.editor_page._banner.body_text
    assert "Close Notepad" in body
    assert "delete or change data" in body
    assert "Status: FAILED" in body
