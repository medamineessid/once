"""My automations page wiring tests (P2 replaces blocking modals inline)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from engine.errors import OnceError, WorkflowValidationError
from engine.replay import ReplayPreview
from engine.workflow import (
    StepKind,
    Workflow,
    WorkflowRun,
    WorkflowStatus,
    WorkflowStep,
)
from ui.components.cards import Chip
from ui.pages.my_automations import MyAutomationsPage
from ui.strings import MY_NOT_RUN, MY_RUN_CONFIRM, MY_RUN_RUNNING


@pytest.fixture
def app(qtbot):
    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    return application


def make_workflow(workflow_id: str, name: str) -> Workflow:
    return Workflow(
        workflow_id=workflow_id,
        name=name,
        steps=(
            WorkflowStep(
                step_id="inspect",
                name="Inspect workflow",
                kind=StepKind.REPORT,
                message=f"{workflow_id} definition accepted.",
            ),
        ),
    )


def make_run(workflow: Workflow) -> WorkflowRun:
    now = datetime.now(UTC)
    return WorkflowRun(
        run_id="run-1",
        workflow_id=workflow.workflow_id,
        status=WorkflowStatus.SUCCEEDED,
        results=(),
        started_at=now,
        finished_at=now,
    )


class FakeService:
    """Record-keeping stand-in for WorkflowService in page tests only."""

    def __init__(self, workflows: dict[Path, Workflow]):
        self.workflows = dict(workflows)
        self.call_log: list[tuple[str, object]] = []
        self.release = Event()  # set to unblock a started run_workflow
        self.run_error: OnceError | None = None
        self.non_executable_workflows: set[str] = set()
        self.unreadable_ids: set[str] = set()
        self.unreadable_reasons: dict[str, str] = {}
        self.load_error: WorkflowValidationError | None = None
        self._first_run_started = Event()
        self.last_run_allowed_root: Path | None = None
        # Real WorkflowService interface: the shell's Settings page reads the
        # authorized root through the service, so the fake mirrors it.
        self._allowed_root: Path | None = None

    @property
    def allowed_root(self) -> Path | None:
        return self._allowed_root

    def set_allowed_root(self, root: Path | None) -> None:
        self._allowed_root = root

    def list_saved(self) -> tuple[Path, ...]:
        self.call_log.append(("list_saved", None))
        return tuple(sorted(self.workflows, key=lambda item: item.name.casefold()))

    def load(self, path: Path) -> Workflow:
        self.call_log.append(("load", path))
        if self.load_error is not None:
            raise self.load_error
        return self.workflows[path]

    def workflow_name(self, workflow_id: str) -> str | None:
        """Mirror WorkflowService.workflow_name: readable workflows by name."""
        self.call_log.append(("workflow_name", workflow_id))
        if workflow_id in self.unreadable_ids:
            return None
        workflow = self.workflows.get(Path(f"{workflow_id}.json"))
        if workflow is None:
            for path, candidate in self.workflows.items():
                if path.stem == workflow_id:
                    return candidate.name
        return None if workflow is None else workflow.name

    def unreadable_workflows(self) -> tuple[tuple[str, str], ...]:
        """Mirror WorkflowService.unreadable_workflows for the banner."""
        return tuple(
            (f"{workflow_id}.json", self.unreadable_reasons.get(workflow_id, "cannot be opened."))
            for workflow_id in sorted(self.unreadable_ids)
        )

    def preview_replay(self, workflow: Workflow) -> ReplayPreview:
        self.call_log.append(("preview", workflow))
        return ReplayPreview(
            workflow_id=workflow.workflow_id,
            steps=(f"Preview of {workflow.workflow_id}",),
            executable=workflow.workflow_id not in self.non_executable_workflows,
        )

    def run_workflow(self, workflow, allowed_root=None, cancel_check=None, progress_callback=None):
        self.call_log.append(("run", workflow))
        self.last_run_allowed_root = allowed_root
        self._first_run_started.set()
        if self.run_error is not None:
            raise self.run_error
        if not self.release.wait(2.0):  # bounded block controlled by the test
            raise OnceError("Automated test deadlock guard: run was never released.")
        return make_run(workflow)

    @property
    def first_run_started(self) -> Event:
        return self._first_run_started

    def history(self) -> tuple[WorkflowRun, ...]:
        return ()

    def run_calls(self) -> list[Workflow]:
        return [workflow for kind, workflow in self.call_log if kind == "run"]

    def preview_calls(self) -> list[Workflow]:
        return [workflow for kind, workflow in self.call_log if kind == "preview"]


def two_saved_workflows() -> dict[Path, Workflow]:
    alpha = make_workflow("alpha-workflow", "Alpha workflow")
    beta = make_workflow("beta-workflow", "Beta workflow")
    return {Path("alpha-workflow.json"): alpha, Path("beta-workflow.json"): beta}


def make_page(qtbot, service: FakeService) -> MyAutomationsPage:
    page = MyAutomationsPage()
    qtbot.addWidget(page)
    page.set_service(service)
    page.show()
    return page


def row_run_button(page, index: int = 0):
    """The visible Run control of one row (each row owns its own actions)."""
    return page._rows[index].run_button


def click_run(page, index: int = 0) -> None:
    """The Run control is an inline confirm: click to arm, click to confirm."""
    button = row_run_button(page, index)
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)


def test_page_lists_saved_automations(qtbot):
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)

    assert page._workflow_list.count() == 2
    assert page._workflow_list.item(0).text() == ""
    assert page._workflow_list.item(1).text() == ""
    assert page._workflow_list.item(0).data(Qt.UserRole) == Path("alpha-workflow.json")


def test_empty_state_shows_placeholder(qtbot):
    service = FakeService({})
    page = make_page(qtbot, service)

    assert page._workflow_list.count() == 0
    assert "No saved automations" in page._details_label.text()


# --- Saved rows (P2) ----------------------------------------------------------------


def test_rows_show_automation_name_and_actually_ran_status(qtbot):
    """Row widgets show the saved automation name plus the real last-run shape.

    Replacement (A1, logged as AD-017): the row title is the user-chosen
    name from the definition ('Alpha workflow'), which asserts more than
    the old file stem ('alpha-workflow').
    """
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)

    def row_at(index: int):
        item = page._workflow_list.item(index)
        return page._workflow_list.itemWidget(item)

    first = row_at(0)
    assert first._name_label.text() == "Alpha workflow"
    assert first.caption_text == MY_NOT_RUN
    assert first.findChildren(Chip) == []  # nothing to show before any run

    failed = WorkflowRun(
        run_id="run-latest",
        workflow_id="alpha-workflow",
        status=WorkflowStatus.FAILED,
        results=(),
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    service.history = lambda: (failed,)  # newest first, as the controller returns
    page.refresh()

    refreshed = row_at(0)
    assert "Failed" in refreshed.caption_text
    chips = refreshed.findChildren(Chip)
    assert len(chips) == 1
    assert chips[0].text() == "Failed"
    assert chips[0].property("chipKind") == "fail"


def test_selected_row_shows_one_readable_title_without_filename_overlap(qtbot):
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)

    page._workflow_list.setCurrentRow(0)

    row = page._workflow_list.itemWidget(page._workflow_list.item(0))
    assert row._name_label.text() == "Alpha workflow"
    assert page._workflow_list.item(0).text() == ""
    assert "Alpha workflow" in page._details_label.text()
    assert page._workflow_list.height() <= 320


def test_rows_lead_the_caption_with_the_saved_date(qtbot, tmp_path) -> None:
    """The saved-on date separates rows that share the same automation name."""
    alpha_path = tmp_path / "alpha-workflow.json"
    beta_path = tmp_path / "beta-workflow.json"
    alpha_path.write_text("{}", encoding="utf-8")
    beta_path.write_text("{}", encoding="utf-8")
    service = FakeService(
        {
            alpha_path: make_workflow("alpha-workflow", "Alpha workflow"),
            beta_path: make_workflow("beta-workflow", "Alpha workflow"),
        }
    )
    page = make_page(qtbot, service)

    first = page._workflow_list.itemWidget(page._workflow_list.item(0))
    assert first._name_label.text() == "Alpha workflow"
    assert first.caption_text.startswith("Saved 20")


def test_unreadable_file_shows_file_name_and_warning_never_crashes(qtbot) -> None:
    """A saved file that cannot be read profits from no special treatment:
    it stays listed under its own file name, a plain-language warning
    appears, and nothing raises (A1 safety requirement)."""
    service = FakeService(two_saved_workflows())
    service.unreadable_ids = {"alpha-workflow"}
    page = make_page(qtbot, service)

    first = page._workflow_list.itemWidget(page._workflow_list.item(0))
    second = page._workflow_list.itemWidget(page._workflow_list.item(1))
    assert first._name_label.text() == "alpha-workflow.json"
    assert second._name_label.text() == "Beta workflow"
    assert page._banner.isVisible()
    assert "could not be read" in page._banner.body_text


def test_every_row_fits_inside_the_list(qtbot):
    """A fixed list height used to clip the last automation off the bottom."""
    workflows = {
        Path(f"wf-{index}.json"): make_workflow(f"wf-{index}", f"Automation {index}")
        for index in range(4)
    }
    service = FakeService(workflows)
    page = make_page(qtbot, service)
    QTest.qWait(100)

    view = page._workflow_list
    last = view.visualItemRect(view.item(view.count() - 1))
    assert view.count() == 4
    assert last.bottom() < view.height(), (last, view.height())


def test_refresh_picks_up_newly_saved_automation(qtbot):
    service = FakeService({})
    page = make_page(qtbot, service)
    assert page._workflow_list.count() == 0

    service.workflows[Path("beta-workflow.json")] = make_workflow("beta-workflow", "Beta workflow")
    page.refresh()

    assert page._workflow_list.count() == 1
    assert page._workflow_list.item(0).text() == ""


def test_details_match_selected_automation(qtbot):
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)

    page._workflow_list.setCurrentRow(0)
    first_details = page._details_label.text()
    assert "Alpha workflow" in first_details
    assert "Note: Inspect workflow" in first_details
    assert "alpha-workflow definition accepted." in first_details
    assert "Alpha workflow (alpha-workflow)" not in first_details
    assert "REPORT" not in first_details

    page._workflow_list.setCurrentRow(1)
    second_details = page._details_label.text()
    assert second_details != first_details
    assert "Beta workflow" in second_details
    assert "alpha-workflow definition accepted." not in second_details


def test_live_progress_uses_plain_labels_not_ids_or_enum_names(qtbot):
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)
    page._details_label.setText("Running 'Alpha workflow'...")

    page._on_run_progress(
        SimpleNamespace(
            step_id="inspect-internal-id",
            status=SimpleNamespace(value="SUCCEEDED"),
            message="The step finished.",
            evidence=(),
        )
    )

    text = page._details_label.text()
    assert "Done — The step finished." in text
    assert "inspect-internal-id" not in text
    assert "SUCCEEDED" not in text


def test_open_uses_saved_path_and_shows_read_only_steps(qtbot):
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(1)
    emitted: list[Path] = []
    page.opened_workflow.connect(lambda path: emitted.append(path))

    page._open_selected()

    assert service.run_calls() == []
    assert service.preview_calls() == []
    assert ("load", Path("beta-workflow.json")) in service.call_log
    assert emitted == [Path("beta-workflow.json")]


def test_preview_shows_steps_and_never_calls_run(qtbot):
    service = FakeService(two_saved_workflows())
    service.non_executable_workflows = {"beta-workflow"}
    page = make_page(qtbot, service)

    page._workflow_list.setCurrentRow(0)
    page._preview_selected()
    details = page._details_label.text()
    assert "Preview of alpha-workflow" in details
    assert "Status: this replay can be executed." in details
    assert "cannot" not in details

    page._workflow_list.setCurrentRow(1)
    page._preview_selected()
    details = page._details_label.text()
    assert "Preview of beta-workflow" in details
    assert "unsupported" in details
    assert "cannot be executed" in details

    assert service.run_calls() == []
    assert len(service.preview_calls()) == 2


# --- InlineConfirm run gate (swaps for the old QMessageBox.question tests) ----------


def test_selection_load_error_shows_inline_no_modal(qtbot, monkeypatch):
    """Same-or-more as before: no modal can appear because the page no longer
    touches QMessageBox at all; the failure stays inline."""
    service = FakeService(two_saved_workflows())
    service.load_error = WorkflowValidationError("File is not a valid workflow.")
    page = make_page(qtbot, service)
    popped: list[bool] = []

    def fail_loudly(*args, **kwargs):
        popped.append(True)

    monkeypatch.setattr(QMessageBox, "warning", staticmethod(fail_loudly))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(fail_loudly))

    page._workflow_list.setCurrentRow(0)

    assert popped == []
    assert "File is not a valid workflow." in page._details_label.text()


def test_run_arm_only_click_starts_nothing(qtbot):
    """Swap test (2026-10-30) for test_run_without_confirmation_calls_nothing:
    the guard is now the real InlineConfirm control instead of a monkeypatched
    modal; one click arms and must not start anything."""
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(0)

    button = row_run_button(page, 0)
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)

    assert button.is_armed() is True
    assert button.text() == MY_RUN_CONFIRM
    assert service.run_calls() == []
    assert button.isEnabled() is True


def test_load_error_is_surfaced_and_runs_nothing(qtbot):
    """Swap test (2026-10-30) for the old warning-message-box variant: the
    load failure appears on the page banner, and nothing runs."""
    service = FakeService(two_saved_workflows())
    service.load_error = WorkflowValidationError("File is not a valid workflow.")
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(0)

    click_run(page)

    assert page._banner.isVisible()
    assert "File is not a valid workflow." in page._banner.body_text
    assert "File is not a valid workflow." in page._details_label.text()
    assert service.run_calls() == []
    assert row_run_button(page, 0).isEnabled() is True


def test_run_with_confirmation_calls_run_once_with_loaded_workflow(qtbot):
    """Swap test (2026-10-30): two real clicks of InlineConfirm now do what
    the monkeypatched Yes-answer did."""
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(0)
    button = row_run_button(page, 0)
    assert button.isEnabled() is True

    click_run(page)
    assert row_run_button(page, 0).isEnabled() is False
    assert row_run_button(page, 0).text() == MY_RUN_RUNNING
    service.release.set()
    qtbot.waitUntil(lambda: page._worker is None, timeout=5000)

    assert row_run_button(page, 0).isEnabled() is True
    assert row_run_button(page, 0).text() == "Run"
    assert service.run_calls() == [service.workflows[Path("alpha-workflow.json")]]


def test_run_button_stays_disabled_until_run_finishes(qtbot):
    """Swap test (2026-10-30): same guarantee, driven through inline clicks."""
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(0)

    click_run(page)
    assert page._preview_button.isEnabled() is False
    assert page._rows[0].open_button.isEnabled() is False
    service.release.set()
    qtbot.waitUntil(lambda: page._worker is None, timeout=5000)
    assert page._preview_button.isEnabled() is True
    assert page._rows[0].open_button.isEnabled() is True


def test_failing_run_shows_banner_error(qtbot):
    """Swap test (2026-10-30) for the old QMessageBox.warning variant."""
    service = FakeService(two_saved_workflows())
    service.run_error = OnceError("Controlled failure injection from the test.")
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(0)

    click_run(page)
    service.release.set()
    qtbot.waitUntil(lambda: page._worker is None, timeout=5000)

    assert page._banner.isVisible()
    assert "Controlled failure injection from the test." in page._banner.body_text
    assert "Controlled failure injection from the test." in page._details_label.text()
    assert row_run_button(page, 0).isEnabled() is True


def test_run_forwards_the_authorized_folder_to_the_worker(qtbot):
    service = FakeService(two_saved_workflows())
    authorized = Path("C:/authorized-folder")
    service.set_allowed_root(authorized)
    service.release.set()
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(0)

    click_run(page)
    qtbot.waitUntil(lambda: page._worker is None, timeout=5000)

    assert service.last_run_allowed_root == authorized


def test_run_shows_finished_run_status(qtbot):
    # A service whose run completes immediately exercises climb-down code paths.
    service = FakeService(two_saved_workflows())
    service.release.set()
    page = make_page(qtbot, service)
    page._workflow_list.setCurrentRow(0)

    click_run(page)
    qtbot.waitUntil(lambda: page._worker is None, timeout=5000)

    assert "Run Succeeded" in page._details_label.text()


def test_shell_injects_service_into_page(qtbot):
    from ui.shell import MainWindow

    window = MainWindow(service=FakeService({}))
    qtbot.addWidget(window)

    assert window.my_automations_page._service is window._service


def test_the_unreadable_banner_names_each_file_and_its_reason(qtbot) -> None:
    """V9: "some files could not be read" left the user nothing to act on."""
    service = FakeService(two_saved_workflows())
    service.unreadable_ids = {"alpha-workflow"}
    service.unreadable_reasons = {"alpha-workflow": "the file is not valid JSON."}
    page = make_page(qtbot, service)

    body = page._banner.body_text
    assert "alpha-workflow.json" in body
    assert "the file is not valid JSON." in body
    assert "beta-workflow.json" not in body


def test_the_toolbar_hides_while_nothing_is_saved(qtbot) -> None:
    """Preview and Clear drafts act on the list; with no rows they only erred."""
    empty = make_page(qtbot, FakeService({}))
    assert empty._toolbar.isHidden() is True

    filled = make_page(qtbot, FakeService(two_saved_workflows()))
    assert filled._toolbar.isHidden() is False


def test_a_finished_run_announces_that_history_changed(qtbot) -> None:
    """D6: Activity and Home must hear about a run started from this page."""
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)
    run = make_run(two_saved_workflows()[Path("alpha-workflow.json")])

    with qtbot.waitSignal(page.run_recorded, timeout=1000):
        page._on_run_finished(run)


def test_a_failed_run_shows_the_plain_message_not_an_error_prefix(qtbot) -> None:
    """D5: the details line read like a log line with a raw Error: prefix."""
    service = FakeService(two_saved_workflows())
    page = make_page(qtbot, service)

    page._on_run_failed("The automation file could not be read.")

    text = page._details_label.text()
    assert text == "The automation file could not be read."
    assert not text.startswith("Error:")
