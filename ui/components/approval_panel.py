"""Desktop approval panel — the one approval surface for desktop automations.

An automation that contains desktop-mutating steps can only start a run
through this panel: it lists exactly the mutating steps (via the
engine/desktop.py gate helpers), Approve works only while the list is
shown, and Approve calls the existing explicit gate
`approve_desktop_workflow`. The panel never executes anything itself; it
only produces a `DesktopApproval` for the run flow. Read-only automations
show no panel: `show_for` reports False and the run flow continues without
approval.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from engine.desktop import (
    approve_desktop_workflow,
    mutating_kind_names,
    requires_desktop_approval,
)
from engine.errors import OnceError
from engine.replay import MUTATING_DESKTOP_KINDS
from engine.resolve.models import SafetyClass
from engine.workflow import StepKind, Workflow
from ui.strings import (
    DESKTOP_APPROVAL_APPROVE,
    DESKTOP_APPROVAL_BINDING_NOTE,
    DESKTOP_APPROVAL_CANCEL,
    DESKTOP_APPROVAL_DESTRUCTIVE_LEAD,
    DESKTOP_APPROVAL_KIND_CLICK_UI_ELEMENT,
    DESKTOP_APPROVAL_KIND_CLOSE_APPLICATION,
    DESKTOP_APPROVAL_KIND_FALLBACK,
    DESKTOP_APPROVAL_KIND_INTERACT_PAGE_ELEMENT,
    DESKTOP_APPROVAL_KIND_LAUNCH_APPLICATION,
    DESKTOP_APPROVAL_KIND_LAUNCH_BROWSER,
    DESKTOP_APPROVAL_KIND_NAVIGATE_BROWSER,
    DESKTOP_APPROVAL_KIND_PRESS_SHORTCUT,
    DESKTOP_APPROVAL_KIND_TYPE_TEXT,
    DESKTOP_APPROVAL_LEAD,
    DESKTOP_APPROVAL_REJECTED_TITLE,
    DESKTOP_APPROVAL_STEP_TEMPLATE,
    DESKTOP_APPROVAL_STEPS_HEADING,
    DESKTOP_APPROVAL_TITLE,
    DESTRUCTIVE_STEP_CONFIRM_TEMPLATE,
)
from ui.styles import SPACING_LG, SPACING_SM

#: Shortest readable step list, and the ceiling that keeps both buttons on
#: the page. The list grows with its rows up to the ceiling.
_STEP_ROW_MIN_PX = 32
_STEP_LIST_MIN_PX = 140


_KIND_NAMES: dict[StepKind, str] = {
    StepKind.LAUNCH_APPLICATION: DESKTOP_APPROVAL_KIND_LAUNCH_APPLICATION,
    StepKind.CLOSE_APPLICATION: DESKTOP_APPROVAL_KIND_CLOSE_APPLICATION,
    StepKind.CLICK_UI_ELEMENT: DESKTOP_APPROVAL_KIND_CLICK_UI_ELEMENT,
    StepKind.TYPE_TEXT: DESKTOP_APPROVAL_KIND_TYPE_TEXT,
    StepKind.PRESS_SHORTCUT: DESKTOP_APPROVAL_KIND_PRESS_SHORTCUT,
    StepKind.LAUNCH_BROWSER: DESKTOP_APPROVAL_KIND_LAUNCH_BROWSER,
    StepKind.NAVIGATE_BROWSER: DESKTOP_APPROVAL_KIND_NAVIGATE_BROWSER,
    StepKind.INTERACT_PAGE_ELEMENT: DESKTOP_APPROVAL_KIND_INTERACT_PAGE_ELEMENT,
}


def desktop_kind_label(kind: StepKind) -> str:
    """Plain words for one mutating step kind, never its internal name."""
    return _KIND_NAMES.get(kind, DESKTOP_APPROVAL_KIND_FALLBACK)


class DesktopApprovalPanel(QWidget):
    """Show the concrete mutating actions an automation may perform.

    `approved` carries a real `DesktopApproval` produced by the existing
    engine gate; `cancelled` is a bound, local decision to run nothing.
    The panel stays on the page using the calling code's layout.
    """

    approved = Signal(object)
    cancelled = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._workflow: Workflow | None = None
        frame = QFrame(self)
        frame.setObjectName("approvalPanel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(frame)
        panel_layout = QVBoxLayout(frame)
        panel_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        panel_layout.setSpacing(SPACING_SM)

        self._title_label = QLabel(DESKTOP_APPROVAL_TITLE, frame)
        self._title_label.setObjectName("approvalPanelTitle")
        panel_layout.addWidget(self._title_label)

        self._lead_label = QLabel(DESKTOP_APPROVAL_LEAD, frame)
        self._lead_label.setWordWrap(True)
        panel_layout.addWidget(self._lead_label)

        self._steps_heading = QLabel(DESKTOP_APPROVAL_STEPS_HEADING, frame)
        self._steps_heading.setObjectName("approvalPanelStepsHeading")
        panel_layout.addWidget(self._steps_heading)

        self._step_list = QListWidget(frame)
        self._step_list.setObjectName("approvalStepList")
        self._step_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        # Fitted per automation in show_for(): a one-step automation gets one
        # readable row instead of 96px of empty tan area. The maximum stays
        # bounded, so a long automation scrolls inside the list instead of
        # pushing both buttons off the page.
        self._step_list.setMinimumHeight(_STEP_ROW_MIN_PX)
        self._step_list.setMaximumHeight(_STEP_LIST_MIN_PX)
        panel_layout.addWidget(self._step_list)

        self._confirm_lead = QLabel(DESKTOP_APPROVAL_DESTRUCTIVE_LEAD, frame)
        self._confirm_lead.setObjectName("approvalDetails")
        self._confirm_lead.setWordWrap(True)
        self._confirm_lead.hide()
        panel_layout.addWidget(self._confirm_lead)
        self._confirm_box = QWidget(frame)
        self._confirm_layout = QVBoxLayout(self._confirm_box)
        self._confirm_layout.setContentsMargins(0, 0, 0, 0)
        self._confirm_layout.setSpacing(SPACING_SM)
        self._confirm_box.hide()
        panel_layout.addWidget(self._confirm_box)
        self._confirm_checks: dict[str, QCheckBox] = {}

        self._binding_note = QLabel(DESKTOP_APPROVAL_BINDING_NOTE, frame)
        self._binding_note.setObjectName("approvalPanelBindingNote")
        self._binding_note.setWordWrap(True)
        panel_layout.addWidget(self._binding_note)

        self._rejection_label = QLabel("", frame)
        self._rejection_label.setObjectName("approvalRejectionLabel")
        self._rejection_label.setWordWrap(True)
        self._rejection_label.hide()
        panel_layout.addWidget(self._rejection_label)

        buttons = QHBoxLayout()
        buttons.setSpacing(SPACING_SM)
        self._approve_button = QPushButton(DESKTOP_APPROVAL_APPROVE, frame)
        self._approve_button.setObjectName("primaryActionButton")
        self._approve_button.setMinimumHeight(38)
        self._approve_button.clicked.connect(self._on_approve_clicked)
        buttons.addWidget(self._approve_button)
        self._cancel_button = QPushButton(DESKTOP_APPROVAL_CANCEL, frame)
        self._cancel_button.setObjectName("secondaryActionButton")
        self._cancel_button.setMinimumHeight(38)
        self._cancel_button.clicked.connect(self._on_cancel_clicked)
        buttons.addWidget(self._cancel_button)
        buttons.addStretch(1)
        panel_layout.addLayout(buttons)

        self.reset()

    # ------------------------------------------------------------- public API

    def show_for(self, workflow: Workflow) -> bool:
        """Show the panel for one automation; False keeps it hidden.

        Read-only automations need no approval, so calling code may run them
        without the panel. Mutating automations get one row per mutating
        step, in workflow order.
        """
        self.reset()
        if not requires_desktop_approval(workflow):
            return False
        self._workflow = workflow
        for step in workflow.steps:
            if not (isinstance(step.kind, StepKind) and step.kind in MUTATING_DESKTOP_KINDS):
                continue
            # Listed by the same membership the engine's gate helpers use, so
            # the list is always exactly the mutating steps; a step kind the
            # UI mapping does not know yet still gets one honest generic row.
            self._step_list.addItem(
                DESKTOP_APPROVAL_STEP_TEMPLATE.format(
                    action=desktop_kind_label(step.kind),
                    step_name=step.name,
                )
            )
        self._fit_step_list()
        self._add_destructive_confirmation(workflow)
        self.setVisible(True)
        self._update_approve_enabled()
        return True

    def _add_destructive_confirmation(self, workflow: Workflow) -> None:
        """Ask for an explicit confirmation of every destructive step.

        A destructive step (for example a close that may discard unsaved
        work) is refused by the engine unless the approval names that exact
        step. The checkbox is the person's confirmation for this run only.
        """
        for step in workflow.steps:
            if step.safety is not SafetyClass.DESTRUCTIVE:
                continue
            check = QCheckBox(
                DESTRUCTIVE_STEP_CONFIRM_TEMPLATE.format(step_name=step.name),
                self._confirm_box,
            )
            check.setObjectName("destructiveConfirmCheck")
            check.toggled.connect(self._update_approve_enabled)
            self._confirm_layout.addWidget(check)
            self._confirm_checks[step.step_id] = check
        has_checks = bool(self._confirm_checks)
        self._confirm_lead.setVisible(has_checks)
        self._confirm_box.setVisible(has_checks)

    def _update_approve_enabled(self, _checked: bool = False) -> None:
        """Approve stays off until every destructive step is confirmed."""
        enabled = (
            self._workflow is not None
            and self._step_list.count() > 0
            and all(check.isChecked() for check in self._confirm_checks.values())
        )
        self._approve_button.setEnabled(enabled)

    def _clear_destructive_confirmation(self) -> None:
        self._confirm_checks.clear()
        while self._confirm_layout.count():
            item = self._confirm_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._confirm_lead.hide()
        self._confirm_box.hide()

    def _fit_step_list(self) -> None:
        """Grow the list to its rows, bounded by the readable minimum."""
        count = self._step_list.count()
        if count == 0:
            self._step_list.setMinimumHeight(_STEP_ROW_MIN_PX)
            return
        row_height = max(self._step_list.sizeHintForRow(0), _STEP_ROW_MIN_PX)
        content = count * row_height + 2 * self._step_list.frameWidth()
        # Fixed, not minimum: a QListWidget expands vertically on its own, so a
        # one-step automation used to leave a tall empty tan box under its row.
        self._step_list.setFixedHeight(min(content, _STEP_LIST_MIN_PX))

    def reset(self) -> None:
        """Discard the shown automation: nothing can be approved any more."""
        self._workflow = None
        self._step_list.clear()
        self._clear_destructive_confirmation()
        self._rejection_label.setText("")
        self._rejection_label.hide()
        self._approve_button.setEnabled(False)
        self.setVisible(False)

    def listed_kind_names(self) -> tuple[str, ...]:
        """The mutating step kinds listed for approval, in workflow order."""
        if self.isVisible() and self._workflow is not None:
            return mutating_kind_names(self._workflow)
        return ()

    # --------------------------------------------------------------- slots

    def _on_approve_clicked(self) -> None:
        """Approve works only while the list is shown, through the real gate.

        The gate can also refuse an automation (for example a step kind the
        desktop interaction policy does not allow at all); the refusal is
        shown inline, it never raises into the Qt event loop, and no
        approval is emitted.
        """
        if self._workflow is None or self._step_list.count() == 0:
            return
        if any(not check.isChecked() for check in self._confirm_checks.values()):
            return
        confirmed = tuple(self._confirm_checks)
        workflow = self._workflow
        if self.isVisible():
            self.reset()
        try:
            approval = approve_desktop_workflow(workflow, confirmed_destructive_steps=confirmed)
        except OnceError as error:
            self.reset()
            self._show_rejection(str(error))
            return
        self.approved.emit(approval)

    def _show_rejection(self, message: str) -> None:
        """Surface a gate refusal in the panel instead of a crash or modal."""
        self.setVisible(True)
        self._rejection_label.setText(f"{DESKTOP_APPROVAL_REJECTED_TITLE}: {message}")
        self._rejection_label.show()

    def _on_cancel_clicked(self) -> None:
        """A decline approval-runs nothing; the panel is simply discarded."""
        self.reset()
        self.cancelled.emit()
