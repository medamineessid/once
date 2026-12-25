"""Read-only activity-history wiring tests (UI migration slice 2)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from controller.service import WorkflowService
from engine.desktop import approve_desktop_workflow
from engine.resolve.models import Clue, ClueKind, SafetyClass, Surface
from engine.workflow import (
    NOT_REPEATED_MESSAGE,
    StepDescriptor,
    StepKind,
    StepResolution,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowStatus,
    WorkflowStep,
)
from storage.database import connect
from storage.history import ExecutionHistory
from storage.overrides import RepairStores
from ui.components.formatting import human_timestamp
from ui.pages.activity import ActivityPage


@pytest.fixture
def app(qtbot):
    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    return application


def make_service(tmp_path: Path) -> WorkflowService:
    return WorkflowService(history=ExecutionHistory(connect(tmp_path / "history.db")))


def second_workflow() -> Workflow:
    return Workflow(
        workflow_id="demo-local-workflow-2",
        name="Second demo workflow",
        steps=(
            WorkflowStep(
                step_id="inspect-2",
                name="Inspect workflow",
                kind=StepKind.REPORT,
                message="Second workflow definition accepted.",
            ),
        ),
    )


def test_activity_page_lists_history_runs(qtbot, tmp_path):
    service = make_service(tmp_path)
    service.run_demo()
    service.run_demo()
    page = ActivityPage()
    qtbot.addWidget(page)

    page.set_service(service)

    assert page._history_list is not None
    assert page._history_list.count() == 2
    first_item = page._history_list.item(0)
    assert first_item is not None
    assert "demo-local-workflow" in first_item.text()


def test_details_label_matches_selected_run(qtbot, tmp_path):
    service = make_service(tmp_path)
    service.run_demo()
    service.run_workflow(second_workflow())
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(0)

    details = page._details_label.text()
    assert details.startswith("demo-local-workflow-2")
    # The run only reported, so it says so in plain language.
    assert "Observation only — nothing was performed" in details
    assert "Step 1: Note only" in details
    assert "inspect-2" not in details

    page._history_list.setCurrentRow(1)
    oldest_details = page._details_label.text()
    assert oldest_details != details
    assert oldest_details.startswith("demo-local-workflow")
    assert "demo-local-workflow-2" not in oldest_details
    assert "2 steps" in oldest_details


def test_empty_history_shows_placeholder(qtbot, tmp_path):
    service = make_service(tmp_path)
    page = ActivityPage()
    qtbot.addWidget(page)

    page.set_service(service)

    assert page._history_list is not None
    assert page._history_list.count() == 0
    assert page._details_label.text() == "Select a run to see details."


def test_set_service_none_clears_list(qtbot, tmp_path):
    service = make_service(tmp_path)
    service.run_demo()
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page.set_service(None)

    assert page._history_list is not None
    assert page._history_list.count() == 0


def test_refresh_picks_up_new_runs(qtbot, tmp_path):
    service = make_service(tmp_path)
    service.run_demo()
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    service.run_demo()
    page.refresh()

    assert page._history_list is not None
    assert page._history_list.count() == 2


def test_selection_change_clears_details_when_nothing_selected(qtbot, tmp_path):
    service = make_service(tmp_path)
    service.run_demo()
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(0)
    page._history_list.setCurrentRow(-1)

    assert page._details_label.text() == "Select a run to see details."


def test_shell_injects_service_into_activity_page(qtbot, tmp_path):
    from ui.shell import MainWindow

    service = make_service(tmp_path)
    window = MainWindow(service=service)
    qtbot.addWidget(window)

    assert window.activity_page._service is service


def test_run_row_shows_duration_failure_reason_and_run_again(qtbot, tmp_path):
    """Each history row answers: how long, why it stopped, and can I repeat it."""
    service = make_service(tmp_path)
    folder = tmp_path / "notes"
    folder.mkdir()
    failing = Workflow(
        workflow_id="save-a-note",
        name="Save a note",
        steps=(
            WorkflowStep(
                step_id="check-saved-file",
                name="Check the saved file",
                kind=StepKind.VERIFY_PATH_EXISTS,
                message="Check the saved file exists.",
                target=str(folder / "today.txt"),
            ),
        ),
    )
    run = service.run_workflow(failing, allowed_root=folder)
    assert run.status.value == "FAILED"

    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)
    row = page._history_list.itemWidget(page._history_list.item(0))

    caption = row._caption.text()
    assert "took " in caption
    assert "Stopped: " in caption
    # The internal attempt counter is not part of a user-facing reason.
    assert "attempt(s)" not in caption
    assert row.rerun_button.text() == "Run again"
    assert row.rerun_button.isEnabled() is True


def test_run_again_emits_the_workflow_id(qtbot, tmp_path):
    service = make_service(tmp_path)
    service.run_demo()
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)
    requested: list[str] = []
    page.rerun_requested.connect(requested.append)

    row = page._history_list.itemWidget(page._history_list.item(0))
    row.rerun_button.click()

    assert requested == ["demo-local-workflow"]


def test_the_run_list_is_as_tall_as_the_rows_it_holds(qtbot, tmp_path) -> None:
    """A fixed ROW_HEIGHT per run left a tall empty box under the last row."""
    service = make_service(tmp_path)
    for _ in range(3):
        service.run_demo()
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)
    page.resize(900, 700)
    page.show()
    qtbot.wait(30)

    measured = (
        sum(page._history_list.sizeHintForRow(index) for index in range(page._history_list.count()))
        + 2 * page._history_list.frameWidth()
    )
    assert page._history_list.height() == measured


# --- U3-9: history and evidence ------------------------------------------------

REPAIR_WORKFLOW_ID = "repair-story-7f3a"
MARKER_STEP_ID = "check-marker-1"
CLICK_STEP_ID = "click-old-control-2"
WINDOW = {"title": "Once demo"}
CLICK_TARGET = {
    "window": WINDOW,
    "element": {"class_name": "DemoEditClass", "control_type": "Edit"},
    "interaction": "invoke",
}


def descriptor(name: str, role: str | None = None) -> StepDescriptor:
    clues = [Clue(kind=ClueKind.NAME, value=name, group="element.name")]
    if role is not None:
        clues.append(Clue(kind=ClueKind.ROLE, value=role, group="element.role"))
    return StepDescriptor(surface=Surface.DESKTOP, clues=tuple(clues))


class FailingDesktop:
    """A fake provider that fails the click until its target is repaired."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail_click = True

    def click_element(self, target_json: str) -> StepResult:
        self.calls.append(target_json)
        if self.fail_click:
            return StepResult("", StepStatus.FAILED, "The control was not found.")
        return StepResult("", StepStatus.SUCCEEDED, "The element was clicked.")


def repair_workflow(marker: Path) -> Workflow:
    return Workflow(
        REPAIR_WORKFLOW_ID,
        "Open the saved report",
        (
            WorkflowStep(
                MARKER_STEP_ID,
                "Check the marker file",
                StepKind.VERIFY_PATH_EXISTS,
                "The marker file exists.",
                target=str(marker),
            ),
            WorkflowStep(
                CLICK_STEP_ID,
                "Open the saved file",
                StepKind.CLICK_UI_ELEMENT,
                "The element was clicked.",
                target=json.dumps(CLICK_TARGET),
                descriptor=descriptor("Old"),
                safety=SafetyClass.REVERSIBLE,
            ),
        ),
    )


def build_repair_story(
    tmp_path: Path,
) -> tuple[WorkflowService, Workflow, object, object, str]:
    """Create one failed run, its repair, and the linked retry."""
    connection = connect(tmp_path / "once.db")
    actions = FailingDesktop()
    service = WorkflowService(
        history=ExecutionHistory(connection),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=actions,
        window_inspector=lambda target: ("title=demo",),
        ui_element_inspector=lambda target: ("automation_id=x",),
        repair_stores=RepairStores.for_connection(connection),
    )
    marker = tmp_path / "marker.txt"
    marker.write_text("marker", encoding="utf-8")
    flow = repair_workflow(marker)
    service.save(flow)
    failed = service.run_desktop_approved(approve_desktop_workflow(flow), allowed_root=tmp_path)
    assert failed.status is WorkflowStatus.FAILED
    replacement = descriptor("Save", "Button")
    override_id = service.save_override(flow, CLICK_STEP_ID, replacement)
    updated = service.repair_step(flow, CLICK_STEP_ID, replacement)
    actions.fail_click = False
    retry = service.retry_from_step(
        approve_desktop_workflow(updated),
        failed_run_id=failed.run_id,
        step_id=CLICK_STEP_ID,
        override_id=override_id,
    )
    assert retry.status is WorkflowStatus.SUCCEEDED
    return service, flow, failed, retry, override_id


def _row_for(page: ActivityPage, run_id: str) -> int:
    return next(
        index for index, run in enumerate(page._runs) if getattr(run, "run_id", None) == run_id
    )


def _main_texts(page: ActivityPage) -> list[str]:
    """Every user-readable string except the collapsed raw Details panel."""
    texts: list[str] = []
    for label in page.findChildren(QLabel):
        if label is page._raw_details_label:
            continue
        texts.append(label.text())
        texts.append(label.toolTip())
    for button in page.findChildren(QPushButton):
        texts.append(button.text())
    assert page._history_list is not None
    for row in range(page._history_list.count()):
        item = page._history_list.item(row)
        if item is not None:
            texts.append(item.text())
            texts.append(item.toolTip())
    return [text for text in texts if text and text.strip()]


def test_history_groups_failed_repair_and_retry(qtbot, tmp_path):
    service, flow, failed, retry, _override_id = build_repair_story(tmp_path)
    service.run_demo()
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(_row_for(page, failed.run_id))

    assert page._story_container.isHidden() is False
    story = page._story_label.text()
    assert "Failed at step 2" in story
    assert "Open the saved file" in story
    assert "The control was not found" in story
    repair = service.list_repairs(flow.workflow_id)[0]
    repaired_when = human_timestamp(repair.created_at)
    expected_repaired = (
        f"Repaired {repaired_when}"
        if repaired_when.startswith("today")
        else f"Repaired on {repaired_when}"
    )
    assert expected_repaired in story
    assert "Old target → new target" in story
    assert "Retried from step 2 — Succeeded." in story
    assert "Step 1 was not repeated." in story
    assert set(page._story_link_buttons) == {failed.run_id, retry.run_id}
    assert page._story_link_buttons[failed.run_id].text() == "View failed run steps"
    assert page._story_link_buttons[retry.run_id].text() == "View retry run steps"

    # Selecting the retry shows the same story, and the links open each run's steps.
    page._history_list.setCurrentRow(_row_for(page, retry.run_id))
    assert page._story_label.text() == story
    page._story_link_buttons[failed.run_id].click()
    assert page._history_list.currentRow() == _row_for(page, failed.run_id)
    assert "Step 2: Failed" in page._details_label.text()
    page._story_link_buttons[retry.run_id].click()
    assert page._history_list.currentRow() == _row_for(page, retry.run_id)
    assert "Step 1: Skipped" in page._details_label.text()
    assert "Step 2: Done" in page._details_label.text()

    # A run that is not part of a repair does not show the story.
    demo_run = next(
        run for run in page._runs if getattr(run, "workflow_id", "") == "demo-local-workflow"
    )
    page._history_list.setCurrentRow(_row_for(page, demo_run.run_id))
    assert page._story_container.isHidden() is True
    assert page._story_label.text() == ""
    assert page._story_link_buttons == {}


def test_repair_shows_old_and_new_target(qtbot, tmp_path):
    service, _flow, failed, _retry, _override_id = build_repair_story(tmp_path)
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(_row_for(page, failed.run_id))

    story = page._story_label.text()
    assert 'Old target → new target: Name: "Old" → Name: "Save" · Role: "Button".' in story
    assert "Found by name and role." in story
    assert 'The name changed from "Old" to "Save".' in story
    assert "You chose this target." in story
    for internal in ("NAME", "ROLE", "AUTOMATION_ID", "CLICK_UI_ELEMENT", "{", "}"):
        assert internal not in story


def test_no_internal_ids_in_visible_text(qtbot, tmp_path):
    service, flow, failed, retry, override_id = build_repair_story(tmp_path)
    repair = service.list_repairs(flow.workflow_id)[0]
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    internal = (
        failed.run_id,
        retry.run_id,
        override_id,
        repair.repair_id,
        CLICK_STEP_ID,
        MARKER_STEP_ID,
        flow.workflow_id,
        "FAILED",
        "SUCCEEDED",
        "SKIPPED",
        "VERIFY_PATH_EXISTS",
        "CLICK_UI_ELEMENT",
        "override_applied",
        "{",
        "}",
        '"control_type"',
    )
    for row in range(page._history_list.count()):
        page._history_list.setCurrentRow(row)
        main_text = "\n".join(_main_texts(page))
        assert main_text
        for marker in internal:
            assert marker not in main_text, f"{marker!r} leaked into main text:\n{main_text}"

    assert page._details_toggle.text() == "Details"
    assert page._details_toggle.isChecked() is False
    assert page._raw_details_label.isHidden() is True

    page._details_toggle.click()
    assert page._details_toggle.text() == "Hide details"
    assert page._raw_details_label.isHidden() is False
    raw = page._raw_details_label.text()
    assert failed.run_id in raw
    assert retry.run_id in raw
    assert CLICK_STEP_ID in raw
    assert MARKER_STEP_ID in raw
    assert "FAILED" in raw
    assert "SUCCEEDED" in raw
    assert override_id in raw

    page._details_toggle.click()
    assert page._raw_details_label.isHidden() is True


def test_retry_steps_show_not_repeated_for_prior_steps(qtbot, tmp_path):
    service, _flow, _failed, retry, _override_id = build_repair_story(tmp_path)
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(_row_for(page, retry.run_id))

    details = page._details_label.text()
    assert f"Step 1: Skipped — {NOT_REPEATED_MESSAGE}" in details
    assert "Step 2: Done — The element was clicked." in details
    assert "Step 1: Done" not in details
    assert "Step 1: Succeeded" not in details
    story = page._story_label.text()
    assert "Retried from step 2 — Succeeded." in story
    assert "Step 1 was not repeated." in story


def test_repair_story_stays_honest_when_a_run_is_deleted(qtbot, tmp_path):
    service, _flow, failed, retry, _override_id = build_repair_story(tmp_path)
    service.delete_run(failed.run_id)
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(_row_for(page, retry.run_id))

    story = page._story_label.text()
    assert "The failed run is no longer in your history." in story
    assert "Retried from step 2 — Succeeded." in story
    assert failed.run_id not in story
    assert set(page._story_link_buttons) == {retry.run_id}
    assert "Old target → new target" in story


def test_story_is_honest_when_the_saved_workflow_file_is_gone(qtbot, tmp_path):
    service, _flow, failed, _retry, _override_id = build_repair_story(tmp_path)
    for saved in (tmp_path / "workflows").glob("*.json"):
        saved.unlink()
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(_row_for(page, failed.run_id))

    story = page._story_label.text()
    assert "The earlier target is not saved" in story
    assert 'Name: "Save"' in story
    assert "Found by name and role." in story
    assert "You chose this target." in story
    assert "The name changed" not in story


def test_story_uses_a_recorded_resolution_in_plain_language(qtbot, tmp_path, monkeypatch):
    service, _flow, _failed, retry, _override_id = build_repair_story(tmp_path)
    resolution = StepResolution(
        decision="RESOLVED",
        strategy=("NAME", "ROLE"),
        confidence=60,
        alternatives=(),
        differed=('NAME: recorded "Old", found "Save"', "ROLE: not found"),
        explanation="One clear match.",
    )
    results = tuple(
        replace(result, resolution=resolution) if result.step_id == CLICK_STEP_ID else result
        for result in retry.results
    )
    adjusted = replace(retry, results=results)
    original_history = service.history
    monkeypatch.setattr(
        service,
        "history",
        lambda: tuple(
            adjusted if item.run_id == retry.run_id else item for item in original_history()
        ),
    )
    page = ActivityPage()
    qtbot.addWidget(page)
    page.set_service(service)

    page._history_list.setCurrentRow(_row_for(page, retry.run_id))

    story = page._story_label.text()
    assert "Found by name and role." in story
    assert 'The name changed from "Old" to "Save".' in story
    assert "The role was not found on the control." in story
    assert "You chose this target." in story
    for internal in ("NAME", "ROLE", "RESOLVED", "StepResolution"):
        assert internal not in story
