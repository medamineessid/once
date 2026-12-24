"""Repair panel — pick the control that changed, approve it, retry that step.

The panel is the only place a person repairs a failed desktop step. It never
acts on the desktop itself: pointing reads the control under the cursor through
`controller.pick`, saving a target writes one row to the controller's override
store, and the retry runs off the GUI thread through `retry_from_step` behind a
freshly issued `DesktopApproval`. Earlier steps are reported as not repeated.

The panel deliberately owns no approval logic of its own: the Approve button
calls the same `engine.desktop.approve_desktop_workflow` gate every other run
path uses, for the workflow that carries the saved target.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from controller.pick import PickService
from controller.service import WorkflowService
from engine.desktop import approve_desktop_workflow
from engine.errors import OnceError
from engine.resolve.models import ClueKind, SafetyClass
from engine.workflow import StepDescriptor, StepStatus, Workflow, WorkflowStep
from ui.components.band import PageBand
from ui.components.banner import (
    SEVERITY_ERROR,
    SEVERITY_INFO,
    SEVERITY_SUCCESS,
    SEVERITY_WARNING,
    Banner,
)
from ui.components.cards import EmptyState
from ui.components.formatting import (
    clean_step_message,
    friendly_step_status,
    human_timestamp,
    status_display,
)
from ui.components.scroll_page import ScrollPage
from ui.strings import (
    DESTRUCTIVE_STEP_CONFIRM_TEMPLATE,
    REPAIR_APPROVAL_FAILED_TITLE,
    REPAIR_BACK,
    REPAIR_EMPTY_ACTION,
    REPAIR_EMPTY_BODY,
    REPAIR_EMPTY_HEADING,
    REPAIR_HISTORY_EMPTY,
    REPAIR_HISTORY_HEADING,
    REPAIR_NO_FAILURE_BODY,
    REPAIR_NO_FAILURE_TITLE,
    REPAIR_NO_STORED_TARGET,
    REPAIR_NO_TARGET,
    REPAIR_PICK,
    REPAIR_PICK_FAILED_TITLE,
    REPAIR_PICK_HINT,
    REPAIR_PICK_READY,
    REPAIR_PICK_READY_TITLE,
    REPAIR_PICK_UNAVAILABLE_BODY,
    REPAIR_PICK_UNAVAILABLE_TITLE,
    REPAIR_PICKING,
    REPAIR_RETRY,
    REPAIR_RETRY_DONE_TITLE,
    REPAIR_RETRY_FAILED_TITLE,
    REPAIR_RETRYING,
    REPAIR_RETRYING_BODY,
    REPAIR_SAVE_FAILED_TITLE,
    REPAIR_SAVE_TARGET,
    REPAIR_SAVED_TARGET_BODY,
    REPAIR_SAVED_TARGET_HINT,
    REPAIR_SAVED_TARGET_TITLE,
    REPAIR_STALE_TARGET_BODY,
    REPAIR_STALE_TARGET_TITLE,
    REPAIR_STEP_HEADING,
    REPAIR_STOP_PICK,
    REPAIR_SUBTITLE,
    REPAIR_TARGET_HEADING,
    REPAIR_TARGET_SAVED,
    REPAIR_TARGET_SAVED_BODY,
    REPAIR_TITLE,
)
from ui.styles import SPACING_LG, SPACING_MD, SPACING_SM, SPACING_XL, SPACING_XS
from ui.workers import RepairRetryWorker, cancel_and_join

logger = logging.getLogger(__name__)

#: Plain words for the clue kinds a pick can produce; never the enum name.
_CLUE_LABELS: dict[ClueKind, str] = {
    ClueKind.NAME: "Name",
    ClueKind.AUTOMATION_ID: "Automation id",
    ClueKind.ROLE: "Role",
    ClueKind.LABEL_TEXT: "Label",
    ClueKind.CONTAINER_TEXT: "Nearby text",
    ClueKind.PROCESS: "Program",
    ClueKind.DOM_ID: "Page id",
    ClueKind.DOMAIN: "Website",
    ClueKind.ORDINAL: "Position among matches",
    ClueKind.POSITION: "Screen position",
}

#: Builds a panel-scoped PickService around the callback that receives outcomes.
PickFactory = Callable[[Callable[[object], None]], PickService]


def describe_descriptor(descriptor: StepDescriptor | None) -> str:
    """One readable line about a saved target, without enum names."""
    if descriptor is None:
        return REPAIR_NO_STORED_TARGET
    parts = [
        f"{_CLUE_LABELS.get(clue.kind, 'Detail')}: {clue.value}"
        for clue in descriptor.clues
        if str(clue.value or "").strip()
    ]
    return " · ".join(parts) if parts else REPAIR_NO_STORED_TARGET


class RepairPage(QWidget):
    """Repair one failed step: pick, save the target, approve, retry."""

    cancelled = Signal()
    retry_finished = Signal(object)
    #: Emitted from the pointer thread; Qt queues it onto the GUI thread.
    pick_received = Signal(object)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        pick_factory: PickFactory | None = None,
    ) -> None:
        super().__init__(parent)
        self._service: WorkflowService | None = None
        self._pick_factory = pick_factory
        self._pick_service: PickService | None = None
        self._workflow: Workflow | None = None
        self._failed_run: object | None = None
        self._step_id: str | None = None
        self._descriptor: StepDescriptor | None = None
        self._override_id: str | None = None
        self._updated_workflow: Workflow | None = None
        self._worker: RepairRetryWorker | None = None
        self._thread: QThread | None = None
        self.pick_received.connect(self._on_pick_outcome)
        self._init_ui()
        self.show_closed()

    # ------------------------------------------------------------------ layout

    def _init_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._band = PageBand(
            REPAIR_TITLE,
            micro="no step selected",
            description=REPAIR_SUBTITLE,
            tone="alt",
            parent=self,
        )
        self._micro_label = self._band.micro_label
        outer.addWidget(self._band)

        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(SPACING_XL, SPACING_LG, SPACING_XL, SPACING_LG)
        body_layout.setSpacing(SPACING_MD)
        outer.addWidget(ScrollPage(body, self), stretch=1)

        self._banner = Banner(body)
        body_layout.addWidget(self._banner)

        self._content = QFrame(body)
        self._content.setObjectName("approvalPanel")
        content_layout = QVBoxLayout(self._content)
        content_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        content_layout.setSpacing(SPACING_SM)

        step_heading = QLabel(REPAIR_STEP_HEADING, self._content)
        step_heading.setObjectName("approvalPanelStepsHeading")
        content_layout.addWidget(step_heading)
        self._step_label = QLabel("", self._content)
        self._step_label.setObjectName("approvalDetails")
        self._step_label.setWordWrap(True)
        content_layout.addWidget(self._step_label)

        target_heading = QLabel(REPAIR_TARGET_HEADING, self._content)
        target_heading.setObjectName("approvalPanelStepsHeading")
        content_layout.addSpacing(SPACING_XS)
        content_layout.addWidget(target_heading)
        self._target_label = QLabel(REPAIR_NO_TARGET, self._content)
        self._target_label.setObjectName("approvalDetails")
        self._target_label.setWordWrap(True)
        content_layout.addWidget(self._target_label)

        self._pick_hint = QLabel(REPAIR_PICK_HINT, self._content)
        self._pick_hint.setObjectName("approvalPanelBindingNote")
        self._pick_hint.setWordWrap(True)
        content_layout.addWidget(self._pick_hint)

        pick_row = QHBoxLayout()
        pick_row.setSpacing(SPACING_SM)
        self._pick_button = QPushButton(REPAIR_PICK, self._content)
        self._pick_button.setObjectName("secondaryActionButton")
        self._pick_button.setMinimumHeight(38)
        self._pick_button.clicked.connect(self._start_pick)
        self._stop_pick_button = QPushButton(REPAIR_STOP_PICK, self._content)
        self._stop_pick_button.setObjectName("secondaryActionButton")
        self._stop_pick_button.setMinimumHeight(38)
        self._stop_pick_button.clicked.connect(self._end_pick)
        self._stop_pick_button.hide()
        pick_row.addWidget(self._pick_button)
        pick_row.addWidget(self._stop_pick_button)
        pick_row.addStretch(1)
        content_layout.addLayout(pick_row)

        self._save_button = QPushButton(REPAIR_SAVE_TARGET, self._content)
        self._save_button.setObjectName("secondaryActionButton")
        self._save_button.setMinimumHeight(38)
        self._save_button.setEnabled(False)
        self._save_button.clicked.connect(self._save_target)
        content_layout.addWidget(self._save_button)

        self._destructive_check = QCheckBox("", self._content)
        self._destructive_check.setObjectName("destructiveConfirmCheck")
        self._destructive_check.hide()
        self._destructive_check.toggled.connect(self._update_retry_enabled)
        content_layout.addWidget(self._destructive_check)

        self._retry_button = QPushButton(REPAIR_RETRY, self._content)
        self._retry_button.setObjectName("primaryActionButton")
        self._retry_button.setMinimumHeight(38)
        self._retry_button.setEnabled(False)
        self._retry_button.clicked.connect(self._approve_and_retry)
        content_layout.addWidget(self._retry_button)

        self._results_label = QLabel("", self._content)
        self._results_label.setObjectName("approvalDetails")
        self._results_label.setWordWrap(True)
        self._results_label.hide()
        content_layout.addWidget(self._results_label)
        body_layout.addWidget(self._content)

        self._history_heading = QLabel(REPAIR_HISTORY_HEADING, body)
        self._history_heading.setObjectName("approvalPanelStepsHeading")
        body_layout.addWidget(self._history_heading)
        self._history_label = QLabel(REPAIR_HISTORY_EMPTY, body)
        self._history_label.setObjectName("rowCaption")
        self._history_label.setWordWrap(True)
        body_layout.addWidget(self._history_label)

        self._empty_state = EmptyState(
            REPAIR_EMPTY_HEADING,
            REPAIR_EMPTY_BODY,
            icon_name="pulse",
            action_label=REPAIR_EMPTY_ACTION,
            on_action=self.cancelled.emit,
            parent=body,
        )
        body_layout.addWidget(self._empty_state)
        body_layout.addStretch(1)

        back_row = QHBoxLayout()
        back_row.addStretch(1)
        self._back_button = QPushButton(REPAIR_BACK, body)
        self._back_button.setObjectName("secondaryActionButton")
        self._back_button.setMinimumHeight(38)
        self._back_button.clicked.connect(self._go_back)
        back_row.addWidget(self._back_button)
        body_layout.addLayout(back_row)

    # ------------------------------------------------------------------- state

    def set_service(self, service: WorkflowService | None) -> None:
        """Inject the controller service; the shell calls this."""
        self._service = service

    @property
    def failed_run_id(self) -> str | None:
        """The run whose step is being repaired, for tests and the shell."""
        return None if self._failed_run is None else getattr(self._failed_run, "run_id", None)

    @property
    def selected_step_id(self) -> str | None:
        """The step the panel will replace, or None."""
        return self._step_id

    @property
    def saved_override_id(self) -> str | None:
        """The persisted target id, once the user saved one."""
        return self._override_id

    @property
    def worker(self) -> RepairRetryWorker | None:
        """The live retry worker, so the shell's Stop control can cancel it."""
        return self._worker

    def show_closed(self) -> None:
        """Show the empty state: nothing is selected or running."""
        self._destructive_check.setChecked(False)
        self._destructive_check.hide()
        self._band.set_micro("no step selected")
        self._content.setVisible(False)
        self._history_heading.setVisible(False)
        self._history_label.setVisible(False)
        self._empty_state.setVisible(True)
        self._banner.clear()

    def open_for(self, workflow: Workflow, run: object) -> bool:
        """Show one failed step of one workflow for repair.

        Returns False, with a plain banner, when the run has no failed step
        that belongs to this workflow: there is nothing to repair then.
        """
        self.close_panel()
        self._workflow = workflow
        self._failed_run = run
        step_ids = {step.step_id for step in workflow.steps}
        failed = next(
            (
                result
                for result in getattr(run, "results", ())
                if getattr(result, "status", None) is StepStatus.FAILED
                and getattr(result, "step_id", None) in step_ids
            ),
            None,
        )
        if failed is None:
            # Show the empty panel first: show_closed clears the banner, so a
            # warning shown before it would disappear without being read.
            self.show_closed()
            self._banner.show_message(
                SEVERITY_WARNING,
                REPAIR_NO_FAILURE_TITLE,
                REPAIR_NO_FAILURE_BODY,
            )
            return False
        step = next(step for step in workflow.steps if step.step_id == failed.step_id)
        self._step_id = step.step_id
        needs_confirm = step.safety is SafetyClass.DESTRUCTIVE
        self._destructive_check.setText(
            DESTRUCTIVE_STEP_CONFIRM_TEMPLATE.format(step_name=step.name)
        )
        self._destructive_check.setChecked(False)
        self._destructive_check.setVisible(needs_confirm)
        self._band.set_micro(workflow.name)
        reason = clean_step_message(getattr(failed, "message", ""))
        self._step_label.setText(f'Step "{step.name}" stopped: {reason}')
        self._empty_state.setVisible(False)
        self._content.setVisible(True)
        self._history_heading.setVisible(True)
        self._history_label.setVisible(True)
        self._restore_saved_target(step)
        self._refresh_history()
        return True

    def _restore_saved_target(self, step: WorkflowStep) -> None:
        """Offer a target saved for this exact workflow version, if one exists.

        A target from an older edit is stale and is not offered: the service
        only returns one when applying it reproduces its stored fingerprint.
        """
        service = self._service
        workflow = self._workflow
        if service is None or workflow is None:
            self._target_label.setText(describe_descriptor(step.descriptor))
            self._pick_hint.setText(REPAIR_PICK_HINT)
            return
        try:
            saved = service.saved_override_for_step(workflow, step.step_id)
        except OnceError as error:
            logger.info("A saved target could not be read: %s", error)
            saved = None
        if saved is None:
            self._target_label.setText(describe_descriptor(step.descriptor))
            self._pick_hint.setText(REPAIR_PICK_HINT)
            try:
                stale = any(
                    record.step_id == step.step_id
                    for record in service.list_overrides(workflow.workflow_id)
                )
            except OnceError:
                stale = False
            if stale:
                self._banner.show_message(
                    SEVERITY_WARNING,
                    REPAIR_STALE_TARGET_TITLE,
                    REPAIR_STALE_TARGET_BODY,
                )
            return
        self._descriptor = saved.descriptor
        self._override_id = saved.override_id
        self._updated_workflow = service.repair_step(workflow, step.step_id, saved.descriptor)
        self._target_label.setText(describe_descriptor(saved.descriptor))
        self._pick_hint.setText(REPAIR_SAVED_TARGET_HINT)
        self._save_button.setEnabled(False)
        self._update_retry_enabled()
        self._banner.show_message(
            SEVERITY_INFO,
            REPAIR_SAVED_TARGET_TITLE,
            REPAIR_SAVED_TARGET_BODY,
        )

    def close_panel(self) -> None:
        """Stop pointing and drop every unsaved target for the previous step."""
        self._end_pick()
        self._workflow = None
        self._failed_run = None
        self._step_id = None
        self._descriptor = None
        self._override_id = None
        self._updated_workflow = None
        self._destructive_check.setChecked(False)
        self._destructive_check.hide()
        self._save_button.setEnabled(False)
        self._retry_button.setEnabled(False)
        self._results_label.clear()
        self._results_label.hide()
        self._step_label.clear()
        self._target_label.setText(REPAIR_NO_TARGET)
        self._banner.clear()

    def shutdown(self) -> None:
        """Cancel and join a live retry before the window closes.

        The retry is a desktop-mutating run, so closing the window must stop it
        at the next step boundary instead of leaving it to act while the
        service and its database are closing. ``cancel_and_join`` also keeps a
        detached thread owned until the process can join it safely.
        """
        self._end_pick()
        if self._thread is None:
            return
        cancel_and_join(self._thread, self._worker)
        self._worker = None
        self._thread = None

    # ------------------------------------------------------------------ pointing

    def _start_pick(self) -> None:
        """Register Ctrl+Alt+P for this panel only, and read nothing yet."""
        if self._workflow is None or self._step_id is None:
            return
        if self._pick_factory is None:
            self._banner.show_message(
                SEVERITY_ERROR,
                REPAIR_PICK_UNAVAILABLE_TITLE,
                REPAIR_PICK_UNAVAILABLE_BODY,
            )
            return
        try:
            self._pick_service = self._pick_factory(self.pick_received.emit)
            self._pick_service.start()
        except (ImportError, OSError, RuntimeError) as error:
            logger.warning("Pick mode could not start: %s", error)
            self._pick_service = None
            self._banner.show_message(
                SEVERITY_ERROR,
                REPAIR_PICK_UNAVAILABLE_TITLE,
                REPAIR_PICK_UNAVAILABLE_BODY,
            )
            return
        self._pick_button.setEnabled(False)
        self._stop_pick_button.show()
        self._pick_hint.setText(REPAIR_PICKING)

    def _end_pick(self) -> None:
        """Unregister the shortcut; no pick can arrive after this returns."""
        if self._pick_service is not None:
            self._pick_service.stop()
        self._pick_service = None
        self._stop_pick_button.hide()
        self._pick_button.setEnabled(True)

    def _on_pick_outcome(self, outcome: object) -> None:
        """Turn one read-only pick into a target, or show why it is refused."""
        service = self._pick_service
        self._end_pick()
        if service is None:
            return
        result = service.convert(outcome)
        if not result.accepted or result.descriptor is None:
            self._banner.show_message(
                SEVERITY_ERROR,
                REPAIR_PICK_FAILED_TITLE,
                result.message or REPAIR_PICK_UNAVAILABLE_BODY,
            )
            return
        self._descriptor = result.descriptor
        # A new pick supersedes any target saved before it: the target the user
        # approves must be the one they just picked, so saving is required again.
        self._override_id = None
        self._updated_workflow = None
        self._target_label.setText(describe_descriptor(result.descriptor))
        self._save_button.setEnabled(True)
        self._retry_button.setEnabled(False)
        self._pick_hint.setText(REPAIR_PICK_HINT)
        self._banner.show_message(SEVERITY_INFO, REPAIR_PICK_READY_TITLE, REPAIR_PICK_READY)

    # --------------------------------------------------------------- target save

    def _save_target(self) -> None:
        """Persist the picked target for this one step, through the service."""
        if (
            self._service is None
            or self._workflow is None
            or self._step_id is None
            or self._descriptor is None
        ):
            return
        try:
            self._override_id = self._service.save_override(
                self._workflow, self._step_id, self._descriptor
            )
            self._updated_workflow = self._service.repair_step(
                self._workflow, self._step_id, self._descriptor
            )
        except OnceError as error:
            self._banner.show_message(SEVERITY_ERROR, REPAIR_SAVE_FAILED_TITLE, str(error))
            return
        self._save_button.setEnabled(False)
        self._update_retry_enabled()
        self._banner.show_message(
            SEVERITY_SUCCESS,
            REPAIR_TARGET_SAVED,
            REPAIR_TARGET_SAVED_BODY,
        )

    # -------------------------------------------------------------------- retry

    def _approve_and_retry(self) -> None:
        """Approve the workflow that carries the saved target, then retry."""
        if (
            self._service is None
            or self._workflow is None
            or self._updated_workflow is None
            or self._step_id is None
            or self._override_id is None
            or self._thread is not None
        ):
            return
        step = next(
            (item for item in self._updated_workflow.steps if item.step_id == self._step_id),
            None,
        )
        confirmed: tuple[str, ...] = ()
        if step is not None and step.safety is SafetyClass.DESTRUCTIVE:
            if not self._destructive_check.isChecked():
                return
            confirmed = (step.step_id,)
        try:
            approval = approve_desktop_workflow(
                self._updated_workflow,
                allow_observations=True,
                confirmed_destructive_steps=confirmed,
            )
        except OnceError as error:
            self._banner.show_message(SEVERITY_ERROR, REPAIR_APPROVAL_FAILED_TITLE, str(error))
            return
        failed_run_id = self.failed_run_id
        if failed_run_id is None:
            return
        self._set_busy(True)
        self._banner.show_message(SEVERITY_INFO, REPAIR_RETRYING, REPAIR_RETRYING_BODY)
        self._thread = QThread(self)
        self._worker = RepairRetryWorker(
            self._service,
            approval,
            failed_run_id=failed_run_id,
            step_id=self._step_id,
            override_id=self._override_id,
            # The same authorized folder every other run uses; without it a
            # path check after the repaired step is only INCONCLUSIVE.
            allowed_root=getattr(self._service, "allowed_root", None),
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        queued = Qt.ConnectionType.QueuedConnection
        self._worker.finished.connect(self._on_retry_finished, queued)
        self._worker.failed.connect(self._on_retry_failed, queued)
        self._worker.finished.connect(self._quit_retry_thread)
        self._worker.failed.connect(self._quit_retry_thread)
        self._thread.finished.connect(self._on_retry_thread_finished, queued)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _quit_retry_thread(self) -> None:
        if self._thread is not None:
            self._thread.quit()

    def _on_retry_thread_finished(self) -> None:
        self._worker = None
        self._thread = None

    def _set_busy(self, busy: bool) -> None:
        self._pick_button.setEnabled(not busy)
        self._save_button.setEnabled(
            not busy and self._descriptor is not None and self._override_id is None
        )
        self._update_retry_enabled(busy=busy)
        self._back_button.setEnabled(not busy)

    def _update_retry_enabled(self, _checked: bool = False, *, busy: bool = False) -> None:
        """Retry needs a saved target and, for a destructive step, a confirmation."""
        step = next(
            (
                item
                for item in (self._workflow.steps if self._workflow is not None else ())
                if item.step_id == self._step_id
            ),
            None,
        )
        needs_confirm = step is not None and step.safety is SafetyClass.DESTRUCTIVE
        confirmed = not needs_confirm or self._destructive_check.isChecked()
        self._retry_button.setEnabled(
            not busy
            and self._override_id is not None
            and self._updated_workflow is not None
            and confirmed
        )

    def _on_retry_finished(self, run: object) -> None:
        """Report the retry honestly, including the steps that were skipped."""
        self._set_busy(False)
        results = getattr(run, "results", ())
        status_value = getattr(getattr(run, "status", None), "value", "UNKNOWN")
        label, kind = status_display(status_value, results)
        severity = SEVERITY_SUCCESS if kind == "ok" else SEVERITY_WARNING
        self._banner.show_message(severity, REPAIR_RETRY_DONE_TITLE, label)
        lines = [
            f"{index}. {friendly_step_status(getattr(result.status, 'value', ''))}: "
            f"{clean_step_message(getattr(result, 'message', ''))}"
            for index, result in enumerate(results, start=1)
        ]
        self._results_label.setText("\n".join(lines))
        self._results_label.setVisible(bool(lines))
        self._refresh_history()
        self.retry_finished.emit(run)

    def _on_retry_failed(self, message: str) -> None:
        self._set_busy(False)
        self._banner.show_message(SEVERITY_ERROR, REPAIR_RETRY_FAILED_TITLE, message)

    # ------------------------------------------------------------------ history

    def _refresh_history(self) -> None:
        """Show the repairs already recorded for this automation, if any."""
        if self._service is None or self._workflow is None:
            self._history_label.setText(REPAIR_HISTORY_EMPTY)
            return
        try:
            repairs = self._service.list_repairs(self._workflow.workflow_id)
        except OnceError as error:
            self._history_label.setText(str(error))
            return
        names = {step.step_id: step.name for step in self._workflow.steps}
        runs = {run.run_id: run for run in self._service.history()}
        lines: list[str] = []
        for repair in repairs:
            name = names.get(repair.step_id, repair.step_id)
            when = human_timestamp(repair.created_at)
            retry_run = runs.get(repair.retry_run_id or "")
            if retry_run is None:
                lines.append(f'Step "{name}" was repaired {when} (retry run not in history).')
                continue
            label, _kind = status_display(
                getattr(getattr(retry_run, "status", None), "value", "Unknown"),
                getattr(retry_run, "results", ()),
            )
            lines.append(f'Step "{name}" retry {when}: {label}.')
        self._history_label.setText("\n".join(lines) if lines else REPAIR_HISTORY_EMPTY)

    def _go_back(self) -> None:
        self._end_pick()
        self.cancelled.emit()
