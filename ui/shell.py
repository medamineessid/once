"""Once application shell: sidebar, page workspace, banner, and status footer."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import override

from PySide6.QtCore import QSize, Qt, QThread, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ai.models import AnalysisRequest, ProviderDraft
from controller.cloud_consent import analyze_with_consent, configured_cloud_provider
from controller.recording import RecordingService
from controller.service import WorkflowService
from controller.verifier_config import VerifierConfig
from engine.desktop import DesktopApproval
from engine.errors import OnceError
from engine.workflow import StepStatus, Workflow, WorkflowStatus
from recorder.drafts import build_raw_draft
from ui.components.banner import SEVERITY_SUCCESS, SEVERITY_WARNING, Banner
from ui.components.footer import (
    FOOTER_ATTENTION,
    FOOTER_READY,
    FOOTER_RUNNING,
    StatusFooter,
)
from ui.components.formatting import clean_step_message
from ui.components.pick_one_dialog import PickChoice, PickOneDialog
from ui.components.sidebar_item import SidebarItem
from ui.components.spacer import Spacer
from ui.dialogs.cloud_consent import CloudConsentDialog
from ui.fonts import load_fonts
from ui.motion import fade_slide
from ui.pages import (
    ActivityPage,
    CreateAutomationPage,
    EditorPage,
    HomePage,
    MyAutomationsPage,
    RepairPage,
    ReviewPage,
    SettingsPage,
)
from ui.pages.run_report import RunReport, RunReportPage
from ui.strings import (
    ANALYSIS_LOCAL_BODY,
    ANALYSIS_LOCAL_TITLE,
    APP_TITLE,
    CREATE_RECORDING_ACTIVE,
    CREATE_RECORDING_SAVED,
    DEMO_FAILED_TITLE,
    DEMO_FINISHED_BODY,
    DEMO_FINISHED_TITLE,
    DEMO_STOPPED_TITLE,
    EDITOR_RUN,
    EDITOR_RUN_CANCELLED,
    EDITOR_RUN_FAILED,
    EDITOR_RUN_OBSERVED,
    EDITOR_RUN_STARTED,
    EDITOR_RUN_SUCCEEDED,
    PICK_ONE_SELECTED_BODY,
    PICK_ONE_SELECTED_TITLE,
    RECORDING_SAVED_NEXT,
    REPAIR_BUSY_BODY,
    REPAIR_BUSY_TITLE,
    RUN_CANCELLED_MESSAGE,
    SIDEBAR_ACTIVITY,
    SIDEBAR_AUTOMATIONS,
    SIDEBAR_HOME,
    SIDEBAR_SETTINGS,
)
from ui.styles import SIDEBAR_WIDTH, SPACING_LG, SPACING_MD, apply_theme
from ui.workers import WorkflowWorker, cancel_and_join

logger = logging.getLogger(__name__)


class ShellPages:
    HOME = 0
    MY_AUTOMATIONS = 1
    ACTIVITY = 2
    SETTINGS = 3
    REVIEW = 4
    CREATE = 5  # stacked page without a sidebar entry; sidebar shows nothing checked
    EDITOR = 6
    REPAIR = 7  # opened from Activity; the Activity sidebar entry stays highlighted
    RUN_REPORT = 8  # opened from Activity; the Activity sidebar entry stays highlighted

    @classmethod
    def all(cls):
        return [
            (SIDEBAR_HOME, cls.HOME, "home_page"),
            (SIDEBAR_AUTOMATIONS, cls.MY_AUTOMATIONS, "my_automations_page"),
            (SIDEBAR_ACTIVITY, cls.ACTIVITY, "activity_page"),
            (SIDEBAR_SETTINGS, cls.SETTINGS, "settings_page"),
        ]


class SidebarButton(SidebarItem):
    """Named alias kept for the shell tests: a painted sidebar row."""

    clicked_custom = Signal()

    def __init__(self, text: str, object_name: str, icon_name: str, parent=None):
        super().__init__(text, object_name, icon_name, parent)
        self.clicked.connect(self.clicked_custom.emit)


class Sidebar(QToolBar):
    homeClicked = Signal()  # noqa: N815
    automationsClicked = Signal()  # noqa: N815
    activityClicked = Signal()  # noqa: N815
    settingsClicked = Signal()  # noqa: N815

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setOrientation(Qt.Orientation.Vertical)
        self.setIconSize(QSize(24, 24))
        self.setMovable(False)
        self.setFloatable(False)
        logo = QLabel("ONCE")
        logo.setObjectName("onceLogo")
        self.addWidget(logo)
        self.addWidget(Spacer())
        self._home_button = SidebarButton(SIDEBAR_HOME, "sidebarHomeButton", "house", parent=None)
        self._home_button.clicked_custom.connect(self.homeClicked.emit)
        self.addWidget(self._home_button)
        self._automations_button = SidebarButton(
            SIDEBAR_AUTOMATIONS,
            "sidebarAutomationsButton",
            "arrows-down-up",
            parent=None,
        )
        self._automations_button.clicked_custom.connect(self.automationsClicked.emit)
        self.addWidget(self._automations_button)
        self._activity_button = SidebarButton(
            SIDEBAR_ACTIVITY, "sidebarActivityButton", "pulse", parent=None
        )
        self._activity_button.clicked_custom.connect(self.activityClicked.emit)
        self.addWidget(self._activity_button)
        self._settings_button = SidebarButton(
            SIDEBAR_SETTINGS, "sidebarSettingsButton", "sliders", parent=None
        )
        self._settings_button.clicked_custom.connect(self.settingsClicked.emit)
        self.addWidget(self._settings_button)
        for button in (
            self._home_button,
            self._automations_button,
            self._activity_button,
            self._settings_button,
        ):
            button.setAutoRepeat(False)
        self.addWidget(Spacer())
        footer = QLabel("LOCAL · OFFLINE BY DEFAULT")
        footer.setObjectName("sidebarFooter")
        self.addWidget(footer)

    def set_checked(self, page: ShellPages) -> None:
        self._home_button.setChecked(page == ShellPages.HOME)
        self._automations_button.setChecked(
            page in (ShellPages.MY_AUTOMATIONS, ShellPages.REVIEW, ShellPages.EDITOR)
        )
        self._activity_button.setChecked(
            page in (ShellPages.ACTIVITY, ShellPages.REPAIR, ShellPages.RUN_REPORT)
        )
        self._settings_button.setChecked(page == ShellPages.SETTINGS)
        for btn in (
            self._home_button,
            self._automations_button,
            self._activity_button,
            self._settings_button,
        ):
            if btn.hasFocus() and not btn.isChecked():
                btn.clearFocus()

    def is_on(self, page: ShellPages) -> bool:
        return (
            (page == ShellPages.HOME and self._home_button.isChecked())
            or (page == ShellPages.MY_AUTOMATIONS and self._automations_button.isChecked())
            or (page == ShellPages.ACTIVITY and self._activity_button.isChecked())
            or (page == ShellPages.SETTINGS and self._settings_button.isChecked())
        )


class MainWindow(QMainWindow):
    """Native PySide6 shell for Once."""

    pick_one_selected = Signal(int)

    def __init__(
        self,
        service: WorkflowService | None = None,
        recording_service: RecordingService | None = None,
        verifier_config: VerifierConfig | None = None,
        verifier_note: str | None = None,
        app_data_dir: Path | None = None,
    ) -> None:
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setMinimumSize(960, 600)
        self.resize(1280, 820)
        self._service = service or WorkflowService()
        self._recording_service = recording_service
        self._verifier_config = verifier_config
        self._verifier_note = verifier_note
        self._app_data_dir = app_data_dir
        self._demo_worker = None
        self._demo_thread: QThread | None = None
        self._editor_worker: WorkflowWorker | None = None
        self._editor_thread: QThread | None = None
        self._editor_workflow: Workflow | None = None
        self._pick_one_dialog: PickOneDialog | None = None
        # Register the bundled faces before styling, so display metrics use
        # Anton/Inter rather than a wider system fallback.
        load_fonts()
        apply_theme(self)
        self.sidebar = Sidebar(self)
        self.status_footer = StatusFooter(self)
        self.status_footer.setContentsMargins(SPACING_LG, 4, SPACING_LG, 4)
        self.workspace = QStackedWidget(self)
        self.home_page = HomePage(self)
        self.my_automations_page = MyAutomationsPage(self)
        self.activity_page = ActivityPage(self)
        self.settings_page = SettingsPage(self)
        self.review_page = ReviewPage(self)
        self.create_automation_page = CreateAutomationPage(self)
        self.editor_page = EditorPage(self)
        self.repair_page = RepairPage(self, pick_factory=self._build_pick_service)
        self.run_report_page = RunReportPage(self)
        self.workspace.addWidget(self.home_page)
        self.workspace.addWidget(self.my_automations_page)
        self.workspace.addWidget(self.activity_page)
        self.workspace.addWidget(self.settings_page)
        self.workspace.addWidget(self.review_page)
        self.workspace.addWidget(self.create_automation_page)
        self.workspace.addWidget(self.editor_page)
        self.workspace.addWidget(self.repair_page)
        self.workspace.addWidget(self.run_report_page)
        self.home_page.set_service(self._service)
        self.activity_page.set_service(self._service)
        self.my_automations_page.set_service(self._service)
        self.settings_page.set_service(self._service)
        self.editor_page.set_service(self._service)
        self.review_page.set_service(self._service)
        self.repair_page.set_service(self._service)
        self.settings_page.configure(
            app_data_dir=self._app_data_dir, verifier_config=self._verifier_config
        )
        # Layout: flush-left full-height sidebar; workspace column with the
        # non-modal banner above it and the run status under the sidebar.
        central = QWidget(self)
        central_layout = QHBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)
        side_panel = QWidget(self)
        side_panel.setObjectName("sidePanel")
        side_layout = QVBoxLayout(side_panel)
        side_layout.setContentsMargins(0, 0, 0, SPACING_MD)
        side_layout.setSpacing(0)
        side_layout.addWidget(self.sidebar, stretch=1)
        side_layout.addWidget(self.status_footer)
        side_panel.setFixedWidth(SIDEBAR_WIDTH)
        main_panel = QWidget(self)
        main_panel.setObjectName("mainPanel")
        main_layout = QVBoxLayout(main_panel)
        main_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        main_layout.setSpacing(SPACING_MD)
        self.banner = Banner(self)
        main_layout.addWidget(self.banner)
        main_layout.addWidget(self.workspace)
        central_layout.addWidget(side_panel)
        central_layout.addWidget(main_panel, stretch=1)
        self.setCentralWidget(central)
        self.sidebar.homeClicked.connect(self._show_page_home)
        self.sidebar.automationsClicked.connect(self._show_page_automations)
        self.sidebar.activityClicked.connect(self._show_page_activity)
        self.sidebar.settingsClicked.connect(self._show_page_settings)
        self._install_page_shortcuts()
        self.home_page.manual_requested.connect(self._show_editor)
        self.home_page.record_requested.connect(self._show_recording)
        self.home_page.view_run_requested.connect(self._show_run_details)
        self.my_automations_page.created_automation.connect(self._show_create_automation)
        self.my_automations_page.opened_workflow.connect(self._open_workflow)
        self.create_automation_page.task_entered.connect(self._handle_task_entered)
        self.create_automation_page.editor_requested.connect(self._show_editor)
        self.create_automation_page.record_requested.connect(self._start_recording)
        self.create_automation_page.stop_record_requested.connect(self._stop_recording)
        self.create_automation_page.cancelled.connect(self._show_page_home)
        self.editor_page.saved.connect(self._editor_saved)
        self.editor_page.run_requested.connect(self._run_from_editor)
        self.editor_page.cancel_run_requested.connect(self._cancel_editor_run)
        self.editor_page.cancelled.connect(self._show_create_automation)
        self.review_page.cancelled.connect(self._on_review_cancelled)
        self.review_page.approved.connect(self._open_approved_draft)
        self.review_page.edit_requested.connect(self._open_review_workflow_editor)
        self.review_page.run_requested.connect(self._run_from_editor)
        self.review_page.automation_deleted.connect(self._on_automation_deleted)
        self.activity_page.rerun_requested.connect(self._rerun_from_activity)
        self.activity_page.repair_requested.connect(self._open_repair)
        self.repair_page.cancelled.connect(self._show_page_activity)
        self.repair_page.retry_finished.connect(self._repair_retry_finished)
        self.my_automations_page.run_state_changed.connect(self._on_page_run_state)
        self.my_automations_page.run_recorded.connect(self._refresh_history_views)
        self.status_footer.stop_requested.connect(self._stop_active_run)
        self._finalise_initial_state()
        self._show_page(ShellPages.HOME)

    def _install_page_shortcuts(self) -> None:
        """Ctrl+1..4 switch pages. Ctrl+N is deliberately NOT bound (P4)."""
        bindings = {
            "Ctrl+1": self._show_page_home,
            "Ctrl+2": self._show_page_automations,
            "Ctrl+3": self._show_page_activity,
            "Ctrl+4": self._show_page_settings,
        }
        self._page_shortcuts: dict[str, QShortcut] = {}
        for sequence, handler in bindings.items():
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(handler)
            self._page_shortcuts[sequence] = shortcut

    def _show_page(self, page: ShellPages) -> None:
        self.workspace.setCurrentIndex(page)
        self.sidebar.set_checked(page)
        self._current_page = page
        # One page transition for every navigation path: 260ms fade + 16px rise,
        # instantly skipped when Windows animations are turned off.
        fade_slide(self.workspace.currentWidget())

    def _show_page_home(self) -> None:
        self._show_page(ShellPages.HOME)
        self.home_page.refresh()
        self.home_page.reveal()

    def _show_page_automations(self) -> None:
        self._show_page(ShellPages.MY_AUTOMATIONS)
        self.my_automations_page.refresh()

    def _show_page_activity(self) -> None:
        self._show_page(ShellPages.ACTIVITY)
        self.activity_page.refresh()

    def _show_run_details(self, run_id: str) -> None:
        self._show_page(ShellPages.ACTIVITY)
        self.activity_page.select_run(run_id)

    def _show_page_settings(self) -> None:
        self._show_page(ShellPages.SETTINGS)

    def show_run_report(self, report: RunReport) -> None:
        """Show a run's read-only report; the Activity entry stays highlighted."""
        self.run_report_page.show_report(report)
        self._show_page(ShellPages.RUN_REPORT)

    def show_pick_one(
        self,
        choices: tuple[PickChoice, ...],
        *,
        reason: str = "",
    ) -> PickOneDialog:
        """Open the non-modal picker without leaving the current page."""
        if self._pick_one_dialog is not None:
            self._pick_one_dialog.close()
        dialog = PickOneDialog(tuple(choices), reason=reason, parent=self)
        dialog.chosen.connect(self._pick_one_chosen)
        dialog.finished.connect(lambda _result, opened=dialog: self._forget_pick_one(opened))
        self._pick_one_dialog = dialog
        # A child dialog is not guaranteed a parent-centred position on every
        # platform, so place it explicitly before showing it.
        dialog.adjustSize()
        dialog.move(self.frameGeometry().center() - dialog.rect().center())
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        return dialog

    def _forget_pick_one(self, dialog: PickOneDialog) -> None:
        if self._pick_one_dialog is dialog:
            self._pick_one_dialog = None

    def _pick_one_chosen(self, index: int) -> None:
        self.pick_one_selected.emit(index)
        self.banner.show_message(
            SEVERITY_SUCCESS,
            PICK_ONE_SELECTED_TITLE,
            PICK_ONE_SELECTED_BODY,
        )

    def _on_page_run_state(self, running: bool) -> None:
        """Mirror an automation page run in the always-visible footer."""
        self.status_footer.set_state(FOOTER_RUNNING if running else FOOTER_READY)

    def _refresh_history_views(self) -> None:
        """Activity and Home read the same history as a My automations run (D6)."""
        self.activity_page.refresh()
        self.home_page.refresh()

    def _stop_active_run(self) -> None:
        """Stop whichever run is live, from the footer or Ctrl+Alt+Q.

        Cancellation is cooperative: the engine checks the flag before every
        step, so the current step finishes instead of being torn off mid-way.
        """
        workers = (
            self._editor_worker,
            self._demo_worker,
            self.my_automations_page.worker,
            self.repair_page.worker,
        )
        for worker in workers:
            if worker is not None:
                worker.cancel()

    def _rerun_from_activity(self, workflow_id: str) -> None:
        """Run the saved automation behind a history row, through its own gate."""
        saved = next(
            (path for path in self._service.list_saved() if path.stem == workflow_id), None
        )
        if saved is None:
            self.banner.show_message(
                "warning",
                "That automation is gone",
                "Its file was deleted, so it cannot run again. Delete this run or pick another.",
            )
            self._show_page_activity()
            return
        self._show_page_automations()
        self.my_automations_page.run_saved(saved)

    @staticmethod
    def _build_pick_service(on_pick):
        """Build the panel-scoped pick mode; imports stay lazy for a light start."""
        from controller.pick import PickService
        from integrations.pick_mode import PickMode
        from integrations.recorder import UIAElementProvider

        return PickService(PickMode(UIAElementProvider(), on_pick=on_pick))

    def _saved_workflow_by_id(self, workflow_id: str) -> Workflow | None:
        """Find one saved automation by id, skipping files that cannot be read."""
        for path in self._service.list_saved():
            try:
                workflow = self._service.load(path)
            except (OnceError, OSError) as error:
                logger.info("Skipping unreadable saved workflow %s: %s", path.name, error)
                continue
            if workflow.workflow_id == workflow_id:
                return workflow
        return None

    def _open_repair(self, run: object) -> None:
        """Repair the step a failed run stopped on, never a guessed one."""
        if self.repair_page.worker is not None:
            # Opening another run now would replace the panel under the live
            # results, so the retry is reported against the wrong step. Keep
            # the running repair visible and say why nothing changed.
            self.banner.show_message(SEVERITY_WARNING, REPAIR_BUSY_TITLE, REPAIR_BUSY_BODY)
            self._show_page(ShellPages.REPAIR)
            return
        workflow = self._saved_workflow_by_id(getattr(run, "workflow_id", ""))
        if workflow is None:
            self.banner.show_message(
                "warning",
                "That automation is gone",
                "Its saved file was deleted, so its steps cannot be repaired. "
                "Choose another run in Activity.",
            )
            self._show_page_activity()
            return
        if not self.repair_page.open_for(workflow, run):
            self._show_page_activity()
            return
        self._show_page(ShellPages.REPAIR)

    def _repair_retry_finished(self, run: object) -> None:
        """Refresh the history views as soon as a retry is persisted."""
        self.activity_page.refresh()
        self.home_page.refresh()

    def _finalise_initial_state(self) -> None:
        """Called after all signals are connected so the initial HOME page
        correctly reflects in the sidebar."""
        self.sidebar.set_checked(ShellPages.HOME)
        self._current_page = ShellPages.HOME

    def _show_create_automation(self) -> None:
        """Enter the create flow through the typed page state, like every page."""
        self.create_automation_page.show_creation_mode()
        self._show_page(ShellPages.CREATE)

    def _show_recording(self) -> None:
        """Enter the dedicated recording flow."""
        self.create_automation_page.show_recording_mode()
        self._show_page(ShellPages.CREATE)

    def _show_editor(self) -> None:
        """Open a fresh definition in the controller-backed editor."""
        self.editor_page.start_new()
        self._show_page(ShellPages.EDITOR)

    def _editor_saved(self) -> None:
        """Return to the saved automation list after a successful save."""
        self.my_automations_page.refresh()
        self._show_page_automations()

    def _run_demo_from_home(self) -> None:
        """Start exactly one demo run off the GUI thread."""
        if self._demo_thread is not None:
            return
        self.status_footer.set_state(FOOTER_RUNNING)
        self._demo_thread = QThread(self)
        self._demo_worker = WorkflowWorker(self._service, self._service.demo_workflow())
        self._demo_worker.moveToThread(self._demo_thread)
        self._demo_thread.started.connect(self._demo_worker.run)
        queued = Qt.ConnectionType.QueuedConnection
        self._demo_worker.progress.connect(self._on_demo_progress, queued)
        self._demo_worker.finished.connect(self._on_demo_finished, queued)
        self._demo_worker.finished.connect(self._quit_demo_thread)
        self._demo_worker.failed.connect(self._on_demo_failed, queued)
        self._demo_worker.failed.connect(self._quit_demo_thread)
        self._demo_thread.finished.connect(self._on_demo_thread_finished, queued)
        self._demo_thread.finished.connect(self._demo_thread.deleteLater)
        # Note: worker.deleteLater is deliberately NOT connected to
        # thread.finished (see ui/pages/my_automations.py for the reasoning);
        # the two deletions race and corrupt the heap.
        self._demo_thread.start()

    def _on_demo_progress(self, step_result: object) -> None:
        self.status_footer.set_state(FOOTER_RUNNING)

    def _quit_demo_thread(self) -> None:
        if self._demo_thread is not None:
            self._demo_thread.quit()

    def _on_demo_thread_finished(self) -> None:
        self._demo_worker = None
        self._demo_thread = None

    def _on_demo_finished(self, run: object) -> None:
        status = getattr(run, "status", None)
        self.status_footer.set_state(FOOTER_READY)
        # OBSERVATION_ONLY is a finished demo, not a failed one: the demo only
        # reports, it never performs anything (docs/contracts/run-outcomes.md).
        if status is not None and status.value in {
            WorkflowStatus.SUCCEEDED.value,
            WorkflowStatus.OBSERVATION_ONLY.value,
        }:
            self.banner.show_message(
                "success",
                DEMO_FINISHED_TITLE,
                DEMO_FINISHED_BODY,
                dismiss_button=True,
            )
        elif status is not None and status.value == WorkflowStatus.CANCELLED.value:
            self.banner.show_message("warning", DEMO_STOPPED_TITLE, RUN_CANCELLED_MESSAGE)
        else:
            self.banner.show_message("error", DEMO_FAILED_TITLE, "The run did not succeed.")
        self.home_page.refresh()
        self.activity_page.refresh()

    def _on_demo_failed(self, message: str) -> None:
        self.status_footer.set_state(FOOTER_ATTENTION)
        self.banner.show_message("error", DEMO_FAILED_TITLE, message)
        self.home_page.refresh()
        self.activity_page.refresh()

    def _run_from_editor(self, workflow: object) -> None:
        """Run the saved editor definition through the standard worker path."""
        if self._editor_thread is not None:
            return
        self.editor_page.set_running(True)
        self.editor_page.show_run_message("info", EDITOR_RUN, EDITOR_RUN_STARTED)
        self.status_footer.set_state(FOOTER_RUNNING)
        self._editor_thread = QThread(self)
        approval = workflow if isinstance(workflow, DesktopApproval) else None
        plain_workflow = approval.workflow if approval is not None else workflow
        self._editor_workflow = plain_workflow if isinstance(plain_workflow, Workflow) else None
        self._editor_worker = WorkflowWorker(
            self._service,
            plain_workflow,
            desktop_approval=approval,
            allowed_root=getattr(self._service, "allowed_root", None),
        )
        self._editor_worker.moveToThread(self._editor_thread)
        self._editor_thread.started.connect(self._editor_worker.run)
        queued = Qt.ConnectionType.QueuedConnection
        self._editor_worker.progress.connect(self._on_editor_progress, queued)
        self._editor_worker.finished.connect(self._on_editor_finished, queued)
        self._editor_worker.failed.connect(self._on_editor_failed, queued)
        self._editor_worker.finished.connect(self._quit_editor_thread)
        self._editor_worker.failed.connect(self._quit_editor_thread)
        self._editor_thread.finished.connect(self._on_editor_thread_finished, queued)
        self._editor_thread.finished.connect(self._editor_thread.deleteLater)
        self._editor_thread.start()

    def _on_editor_progress(self, step_result: object) -> None:
        """Forward one observable engine result to the editor surface."""
        self.editor_page.show_step_result(step_result)

    def _cancel_editor_run(self) -> None:
        if self._editor_worker is not None:
            self._editor_worker.cancel()

    def _quit_editor_thread(self) -> None:
        if self._editor_thread is not None:
            self._editor_thread.quit()

    def _on_editor_thread_finished(self) -> None:
        self.editor_page.set_running(False)
        self._editor_worker = None
        self._editor_thread = None

    def _on_editor_finished(self, run: object) -> None:
        self.status_footer.set_state(FOOTER_READY)
        for result in getattr(run, "results", ()):
            self.editor_page.show_step_result(result)
        status = getattr(getattr(run, "status", None), "value", "UNKNOWN")
        if status == WorkflowStatus.SUCCEEDED.value:
            self.editor_page.show_run_message("success", EDITOR_RUN, EDITOR_RUN_SUCCEEDED)
        elif status == WorkflowStatus.PARTIALLY_PERFORMED.value:
            results = getattr(run, "results", ())
            performed = sum(
                1
                for r in results
                if getattr(getattr(r, "status", None), "value", "")
                in {StepStatus.SUCCEEDED.value, StepStatus.VERIFIED.value}
            )
            observed = sum(
                1
                for r in results
                if getattr(getattr(r, "status", None), "value", "") == StepStatus.OBSERVED.value
            )
            self.editor_page.show_run_message(
                "warning",
                EDITOR_RUN,
                f"Partly performed: {performed} done, {observed} only observed.",
            )
        elif status == WorkflowStatus.OBSERVATION_ONLY.value:
            # The run completed but performed nothing, so it is not a failure.
            self.editor_page.show_run_message("warning", EDITOR_RUN, EDITOR_RUN_OBSERVED)
        elif status == WorkflowStatus.CANCELLED.value:
            self.editor_page.show_run_message("warning", EDITOR_RUN, EDITOR_RUN_CANCELLED)
        else:
            detail = ""
            failed_step = ""
            for result in getattr(run, "results", ()):
                if getattr(getattr(result, "status", None), "value", "") != StepStatus.FAILED.value:
                    continue
                step_id = getattr(result, "step_id", "")
                if self._editor_workflow is not None:
                    failed_step = next(
                        (
                            step.name
                            for step in self._editor_workflow.steps
                            if step.step_id == step_id
                        ),
                        "",
                    )
                reason = clean_step_message(getattr(result, "message", ""))
                if reason:
                    detail = f" {failed_step}: {reason}" if failed_step else f" {reason}"
                elif failed_step:
                    detail = f" {failed_step}"
                break
            self.editor_page.show_run_message(
                "warning", EDITOR_RUN, f"{EDITOR_RUN_FAILED}{detail} Status: {status}."
            )
        self.activity_page.refresh()
        self.my_automations_page.refresh()

    def _on_editor_failed(self, message: str) -> None:
        self.status_footer.set_state(FOOTER_ATTENTION)
        self.editor_page.show_run_message("error", EDITOR_RUN, f"{EDITOR_RUN_FAILED} {message}")
        self.activity_page.refresh()

    def _open_workflow(self, path: Path) -> None:
        workflow = self._service.load(path)
        self.workspace.setCurrentWidget(self.review_page)
        self.review_page.show_workflow(workflow)

    def _on_automation_deleted(self) -> None:
        """Return to the refreshed list after an automation was deleted."""
        self.review_page.show_workflow(None)
        self.my_automations_page.refresh()
        self.home_page.refresh()
        self._show_page_automations()

    def _handle_task_entered(self, text: str) -> None:
        """Acknowledge a described task on the create page, non-modally.

        Turning a description into real steps is later migration work: the
        controller has no builder for it, and faking one here would hand the
        user a workflow that cannot run.
        """
        self.create_automation_page.show_not_available(text)

    def _start_recording(self) -> None:
        if self._recording_service is None:
            self.create_automation_page.show_not_available(
                "Recording is not configured for this application."
            )
            return
        try:
            self._recording_service.start(f"recording-{time.time_ns()}")
        except RuntimeError as error:
            self.create_automation_page.show_not_available(str(error))
            return
        self.create_automation_page.set_recording_state(True, CREATE_RECORDING_ACTIVE)

    def _stop_recording(self) -> None:
        if self._recording_service is None or not self._recording_service.recording:
            return
        try:
            recording = self._recording_service.stop()
        except RuntimeError as error:
            self.create_automation_page.show_not_available(str(error))
            return
        self.create_automation_page.set_recording_state(
            False,
            (
                f"{CREATE_RECORDING_SAVED} ({len(recording.events)} events captured). "
                f"{RECORDING_SAVED_NEXT}"
            ),
        )
        draft = build_raw_draft(recording)
        setup = configured_cloud_provider()
        proposal = analyze_with_consent(
            AnalysisRequest(draft),
            self._service,
            setup=setup,
            ask=self._ask_cloud_consent,
        )
        if setup is None:
            self.banner.show_message("info", ANALYSIS_LOCAL_TITLE, ANALYSIS_LOCAL_BODY)
        if not isinstance(proposal, ProviderDraft):
            self.create_automation_page.show_not_available(
                "The recording did not produce a reviewable draft."
            )
            return
        self.review_page.load_proposal(proposal)
        self.review_page.set_application_identities(
            self._service.unapproved_application_identities(recording.events)
        )
        self._show_page(ShellPages.REVIEW)

    def _ask_cloud_consent(self, provider: str, endpoint: str) -> bool:
        """Ask once for this recording; the answer is never stored."""
        return CloudConsentDialog(provider, endpoint, parent=self).ask()

    def _open_approved_draft(self, workflow: Workflow) -> None:
        if not isinstance(workflow, Workflow):
            return
        self.editor_page.open_workflow(workflow)
        self._show_page(ShellPages.EDITOR)

    def _open_review_workflow_editor(self, workflow: Workflow) -> None:
        """Open an already-saved automation in the real editor."""
        if not isinstance(workflow, Workflow):
            return
        self.editor_page.open_workflow(workflow)
        self._show_page(ShellPages.EDITOR)

    def _on_review_cancelled(self) -> None:
        self._show_page(ShellPages.HOME)

    @override
    def closeEvent(self, event) -> None:
        if self._recording_service is not None and self._recording_service.recording:
            self._recording_service.stop()
        self.cancel_run_thread()
        if self._editor_thread is not None:
            cancel_and_join(self._editor_thread, self._editor_worker)
            self._on_editor_thread_finished()
        self.my_automations_page.shutdown_worker()
        self.repair_page.shutdown()
        self._service.close()
        super().closeEvent(event)

    def cancel_run_thread(self) -> None:
        """Cooperatively cancel and join the demo thread (bounded)."""
        if self._demo_thread is None:
            return
        cancel_and_join(self._demo_thread, self._demo_worker)
        self._on_demo_thread_finished()


# ensure tests can access internals without relying on private attrs
