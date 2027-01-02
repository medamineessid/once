"""Activity page — recent runs and their outcomes, in readable language."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from controller.service import WorkflowService
from engine.errors import OnceError
from engine.workflow import NOT_REPEATED_MESSAGE, StepStatus
from ui.components.band import PageBand
from ui.components.buttons import ActionButton
from ui.components.cards import Chip, EmptyState
from ui.components.delete_confirm import (
    DeleteConfirmDialog,
    clear_runs_message,
    run_delete_message,
)
from ui.components.formatting import (
    clean_step_message,
    failure_reason,
    friendly_run_name,
    friendly_step_status,
    human_duration,
    human_timestamp,
    plain_target_description,
    plain_target_evidence,
    status_display,
)
from ui.components.labels import ElidedLabel
from ui.components.scroll_page import ScrollPage
from ui.strings import (
    ACTIVITY_CLEAR_ALL,
    ACTIVITY_DETAILS_EMPTY,
    ACTIVITY_EMPTY_BODY,
    ACTIVITY_EMPTY_HEADING,
    ACTIVITY_SUBTITLE,
    ACTIVITY_TITLE,
    DELETE_ACTION,
    REPAIR_ACTION,
    RERUN_ACTION,
)
from ui.styles import ROW_HEIGHT, SPACING_LG, SPACING_MD, SPACING_SM, SPACING_XL, SPACING_XS


class RunRow(QWidget):
    """One executed run: what ran, how it ended, and when."""

    def __init__(
        self,
        title: str,
        status_text: str,
        chip_kind: str,
        when: str,
        *,
        delete_enabled: bool = True,
        rerun_enabled: bool = True,
        repair_enabled: bool = False,
        on_delete: Callable[[], None] | None = None,
        on_rerun: Callable[[], None] | None = None,
        on_repair: Callable[[], None] | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("runRow")
        # A plain QWidget only paints its stylesheet background when asked.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        row = QVBoxLayout(self)
        row.setContentsMargins(SPACING_MD, SPACING_SM, SPACING_MD, SPACING_SM)
        row.setSpacing(SPACING_XS)
        top = QHBoxLayout()
        top.setSpacing(SPACING_SM)
        self._name_label = ElidedLabel(title, self)
        self._name_label.setObjectName("rowTitle")
        chip = Chip(status_text, kind=chip_kind, parent=self)
        self.repair_button = QPushButton(REPAIR_ACTION, self)
        self.repair_button.setObjectName("linkActionButton")
        self.repair_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.repair_button.setVisible(repair_enabled)
        self.repair_button.setEnabled(repair_enabled)
        if on_repair is not None:
            self.repair_button.clicked.connect(lambda: on_repair())
        self.rerun_button = QPushButton(RERUN_ACTION, self)
        self.rerun_button.setObjectName("linkActionButton")
        self.rerun_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rerun_button.setEnabled(rerun_enabled)
        if on_rerun is not None:
            self.rerun_button.clicked.connect(lambda: on_rerun())
        self.delete_button = QPushButton(DELETE_ACTION, self)
        self.delete_button.setObjectName("destructiveLinkButton")
        self.delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_button.setEnabled(delete_enabled)
        if on_delete is not None:
            self.delete_button.clicked.connect(lambda: on_delete())
        # The title owns the leftover width: an Ignored-policy label beside a
        # stretch is given zero width and its name disappears.
        top.addWidget(self._name_label, stretch=1)
        top.addWidget(chip, alignment=Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.repair_button, alignment=Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.rerun_button, alignment=Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.delete_button, alignment=Qt.AlignmentFlag.AlignVCenter)
        row.addLayout(top)
        self._caption = ElidedLabel(when, self)
        self._caption.setObjectName("rowCaption")
        row.addWidget(self._caption)

    def set_caption(self, text: str) -> None:
        """Show the run's date, duration, and first failure in one line."""
        self._caption.setText(text)


@dataclass(frozen=True)
class _RepairStory:
    """One failed -> repair -> retry story and the links to its runs."""

    text: str
    links: tuple[tuple[str, str], ...]
    raw: tuple[str, ...]


def _result_for_step(run: object | None, step_id: str) -> object | None:
    if run is None:
        return None
    for result in getattr(run, "results", ()) or ():
        if getattr(result, "step_id", None) == step_id:
            return result
    return None


def _step_number(run: object | None, step_id: str) -> int | None:
    if run is None:
        return None
    for index, result in enumerate(getattr(run, "results", ()) or (), start=1):
        if getattr(result, "step_id", None) == step_id:
            return index
    return None


def _workflow_step_number(workflow: object | None, step_id: str) -> int | None:
    if workflow is None:
        return None
    for index, step in enumerate(getattr(workflow, "steps", ()) or (), start=1):
        if getattr(step, "step_id", None) == step_id:
            return index
    return None


def _not_repeated_steps(run: object, step_id: str) -> tuple[int, ...]:
    """Numbers of the prior steps a retry deliberately did not run again."""
    numbers: list[int] = []
    for index, result in enumerate(getattr(run, "results", ()) or (), start=1):
        if getattr(result, "step_id", None) == step_id:
            break
        if (
            getattr(result, "status", None) == StepStatus.SKIPPED
            and getattr(result, "message", "") == NOT_REPEATED_MESSAGE
        ):
            numbers.append(index)
    return tuple(numbers)


def _not_repeated_sentence(numbers: tuple[int, ...]) -> str:
    if len(numbers) == 1:
        return f"Step {numbers[0]} was not repeated."
    joined = ", ".join(str(number) for number in numbers[:-1]) + f" and {numbers[-1]}"
    return f"Steps {joined} were not repeated."


def _repair_sort_key(repair: object) -> tuple[str, str]:
    return (
        str(getattr(repair, "created_at", "") or ""),
        str(getattr(repair, "repair_id", "") or ""),
    )


def _repair_members(repair: object) -> tuple[str, ...]:
    failed = getattr(repair, "failed_run_id", None)
    retry = getattr(repair, "retry_run_id", None)
    return tuple(str(member) for member in (failed, retry) if member)


def _index_repairs(
    repairs: tuple[object, ...],
) -> tuple[dict[str, object], dict[str, list[str]]]:
    by_id: dict[str, object] = {}
    by_run: dict[str, list[str]] = {}
    for repair in repairs:
        repair_id = str(getattr(repair, "repair_id", "") or "")
        if not repair_id or repair_id in by_id:
            continue
        by_id[repair_id] = repair
        for member in _repair_members(repair):
            by_run.setdefault(member, []).append(repair_id)
    return by_id, by_run


def _unseen_repair_members(repair: object, seen_runs: set[str]) -> list[str]:
    unseen: list[str] = []
    for member in _repair_members(repair):
        if member not in seen_runs:
            seen_runs.add(member)
            unseen.append(member)
    return unseen


def _collect_repair_ids(
    by_id: dict[str, object],
    by_run: dict[str, list[str]],
    start_run: str,
) -> set[str]:
    chosen: set[str] = set()
    seen_runs = {start_run}
    pending_runs = [start_run]
    while pending_runs:
        run_id = pending_runs.pop()
        for repair_id in by_run.get(run_id, ()):
            if repair_id in chosen:
                continue
            chosen.add(repair_id)
            pending_runs.extend(_unseen_repair_members(by_id[repair_id], seen_runs))
    return chosen


def _connected_repairs_for_run(repairs: tuple[object, ...], run_id: str) -> tuple[object, ...]:
    if not run_id:
        return ()
    by_id, by_run = _index_repairs(repairs)
    chosen_ids = _collect_repair_ids(by_id, by_run, run_id)
    selected = [by_id[repair_id] for repair_id in chosen_ids]
    selected.sort(key=_repair_sort_key)
    return tuple(selected)


def _missing_failed_run_lines(number: int | None, step_name: str) -> list[str]:
    if not number:
        return ["The failed run is no longer in your history."]
    at_step = f"step {number} — {step_name}" if step_name else f"step {number}"
    return [f"Failed at {at_step}. The failed run is no longer in your history."]


def _failure_headline(number: int | None, step_name: str) -> str:
    if number:
        headline = f"Failed at step {number}"
    elif step_name:
        headline = "Failed at the recorded step"
    else:
        headline = "A step failed"
    return f"{headline} — {step_name}" if step_name else headline


def _story_failure_lines(
    failed_run: object | None,
    failed_result: object | None,
    number: int | None,
    step_name: str,
) -> list[str]:
    if failed_run is None:
        return _missing_failed_run_lines(number, step_name)
    headline = _failure_headline(number, step_name)
    reason = ""
    if failed_result is not None:
        reason = clean_step_message(getattr(failed_result, "message", ""))
    lines = [f"{headline}: {reason}" if reason else f"{headline}."]
    if failed_result is None:
        lines.append("The step result is no longer in your history.")
    return lines


def _story_repaired_line(
    repair: object,
    old_descriptor: object | None,
    new_descriptor: object | None,
) -> str:
    old_text = plain_target_description(old_descriptor, fallback="The earlier target is not saved")
    new_text = plain_target_description(
        new_descriptor, fallback="The saved target is no longer stored"
    )
    when = human_timestamp(getattr(repair, "created_at", None))
    if when:
        repaired = f"Repaired {when}" if when.startswith("today") else f"Repaired on {when}"
    else:
        repaired = "Repaired"
    return f"{repaired}. Old target → new target: {old_text} → {new_text}."


def _story_evidence_lines(
    override: object | None,
    old_descriptor: object | None,
    new_descriptor: object | None,
    resolution: object | None,
) -> list[str]:
    evidence = plain_target_evidence(
        new_descriptor,
        old_descriptor,
        source=getattr(override, "source", None) if override is not None else None,
        resolution=resolution,
    )
    if evidence:
        return [" ".join(evidence)]
    if override is None:
        return ["The chosen target is no longer stored."]
    return []


def _story_retry_lines(
    repair: object,
    retry_run: object | None,
    retry_result: object | None,
    number: int | None,
) -> list[str]:
    if repair.retry_run_id is None:
        return ["This repair has not been retried yet."]
    if retry_run is None:
        return ["The retry run is no longer in your history."]
    retry_label, _kind = status_display(
        getattr(getattr(retry_run, "status", None), "value", "Unknown"),
        getattr(retry_run, "results", ()),
    )
    retry_line = f"Retried from step {number}" if number else "Retried"
    retry_reason = ""
    if retry_result is not None and getattr(retry_result, "status", None) == StepStatus.FAILED:
        retry_reason = clean_step_message(getattr(retry_result, "message", ""))
    lines = [
        f"{retry_line} — {retry_label}: {retry_reason}"
        if retry_reason
        else f"{retry_line} — {retry_label}."
    ]
    not_repeated = _not_repeated_steps(retry_run, repair.step_id)
    if not_repeated:
        lines.append(_not_repeated_sentence(not_repeated))
    return lines


def _story_raw_lines(
    repair: object,
    failed_run: object | None,
    retry_run: object | None,
    resolution: object | None,
) -> list[str]:
    failed_status = getattr(getattr(failed_run, "status", None), "value", "missing")
    retry_status = (
        getattr(getattr(retry_run, "status", None), "value", "missing")
        if repair.retry_run_id
        else "none"
    )
    lines = [
        f"Repair {repair.repair_id} · step {repair.step_id} · "
        f"failed run {repair.failed_run_id} ({failed_status}) · "
        f"retry run {repair.retry_run_id or 'none'} ({retry_status}) · "
        f"saved target {repair.override_id}"
    ]
    if resolution is not None:
        strategies = ",".join(str(value) for value in (getattr(resolution, "strategy", ()) or ()))
        differences = " | ".join(
            str(value) for value in (getattr(resolution, "differed", ()) or ())
        )
        lines.append(
            f"Resolution: decision={getattr(resolution, 'decision', '')} · "
            f"strategy={strategies} · "
            f"confidence={getattr(resolution, 'confidence', '')} · "
            f"differed={differences}"
        )
    return lines


def _add_story_link(
    links: list[tuple[str, str]],
    linked: set[str],
    run_id: str | None,
    label: str,
    runs: dict[str, object],
) -> None:
    if run_id and run_id in runs and run_id not in linked:
        links.append((run_id, label))
        linked.add(run_id)


def _build_repair_story(
    connected: tuple[object, ...],
    runs: dict[str, object],
    steps: dict[str, object],
    overrides: dict[str, object],
    workflow: object | None,
) -> _RepairStory:
    blocks: list[str] = []
    links: list[tuple[str, str]] = []
    raw_lines: list[str] = []
    linked: set[str] = set()
    for repair in connected:
        failed_run = runs.get(repair.failed_run_id)
        retry_run = runs.get(repair.retry_run_id) if repair.retry_run_id else None
        failed_result = _result_for_step(failed_run, repair.step_id)
        retry_result = _result_for_step(retry_run, repair.step_id)
        step = steps.get(repair.step_id)
        number = (
            _step_number(failed_run, repair.step_id)
            or _step_number(retry_run, repair.step_id)
            or _workflow_step_number(workflow, repair.step_id)
        )
        step_name = str(getattr(step, "name", "") or "")
        override = overrides.get(repair.override_id)
        old_descriptor = getattr(step, "descriptor", None) if step is not None else None
        new_descriptor = getattr(override, "descriptor", None) if override is not None else None
        resolution = getattr(retry_result, "resolution", None) if retry_result is not None else None
        lines = _story_failure_lines(failed_run, failed_result, number, step_name)
        lines.append(_story_repaired_line(repair, old_descriptor, new_descriptor))
        lines.extend(_story_evidence_lines(override, old_descriptor, new_descriptor, resolution))
        lines.extend(_story_retry_lines(repair, retry_run, retry_result, number))
        blocks.append("\n".join(lines))
        _add_story_link(links, linked, repair.failed_run_id, "View failed run steps", runs)
        if repair.retry_run_id:
            _add_story_link(links, linked, repair.retry_run_id, "View retry run steps", runs)
        raw_lines.extend(_story_raw_lines(repair, failed_run, retry_run, resolution))
    return _RepairStory(text="\n\n".join(blocks), links=tuple(links), raw=tuple(raw_lines))


class ActivityPage(QWidget):
    """Readable activity feed drawn from execution history."""

    run_selected = Signal()
    rerun_requested = Signal(str)
    repair_requested = Signal(object)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._service: WorkflowService | None = None
        self._runs: tuple[object, ...] = ()
        self._history_list: QListWidget | None = None
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignTop)
        # Colour-blocked header band: the title sits inside the band, cropped at
        # its edge, and the body below fills the width with no dead gaps.
        self._band = PageBand(
            ACTIVITY_TITLE,
            micro="0 runs recorded",
            description=ACTIVITY_SUBTITLE,
            parent=self,
        )
        self._micro_label = self._band.micro_label
        self._title_label = self._band.title_label
        self._subtitle_label = self._band.description_label
        layout.addWidget(self._band)

        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(SPACING_XL, SPACING_LG, SPACING_XL, SPACING_LG)
        body_layout.setSpacing(SPACING_MD)
        layout.addWidget(ScrollPage(body, self), stretch=1)

        controls = QHBoxLayout()
        controls.setSpacing(SPACING_SM)
        controls.addStretch(1)
        self._clear_all_button = ActionButton(ACTIVITY_CLEAR_ALL, variant="secondary", parent=body)
        self._clear_all_button.clicked.connect(self._clear_all_runs)
        controls.addWidget(self._clear_all_button)
        body_layout.addLayout(controls)

        self._history_list = QListWidget(body)
        self._history_list.setObjectName("activitiesList")
        self._history_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._history_list.itemSelectionChanged.connect(self._on_selection_changed)
        # The list is exactly as tall as its rows: the details card belongs
        # right under the run you selected, not at the far end of the page.
        body_layout.addWidget(self._history_list)
        self._details_container = QFrame(body)
        self._details_container.setObjectName("detailsContainer")
        details_layout = QVBoxLayout(self._details_container)
        details_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        details_layout.setSpacing(SPACING_SM)
        self._details_label = QLabel(ACTIVITY_DETAILS_EMPTY, self._details_container)
        self._details_label.setObjectName("activityDetailsLabel")
        self._details_label.setWordWrap(True)
        details_layout.addWidget(self._details_label)

        self._story_container = QWidget(self._details_container)
        story_layout = QVBoxLayout(self._story_container)
        story_layout.setContentsMargins(0, SPACING_SM, 0, 0)
        story_layout.setSpacing(SPACING_XS)
        self._story_heading = QLabel("Repair story", self._story_container)
        self._story_heading.setObjectName("rowTitle")
        story_layout.addWidget(self._story_heading)
        self._story_label = QLabel("", self._story_container)
        self._story_label.setObjectName("activityDetailsLabel")
        self._story_label.setWordWrap(True)
        story_layout.addWidget(self._story_label)
        self._story_links_host = QWidget(self._story_container)
        self._story_links_layout = QHBoxLayout(self._story_links_host)
        self._story_links_layout.setContentsMargins(0, 0, 0, 0)
        self._story_links_layout.setSpacing(SPACING_SM)
        self._story_links_layout.addStretch(1)
        story_layout.addWidget(self._story_links_host)
        self._story_container.setVisible(False)
        self._story_link_buttons: dict[str, QPushButton] = {}
        details_layout.addWidget(self._story_container)

        self._details_toggle = QPushButton("Details", self._details_container)
        self._details_toggle.setObjectName("linkActionButton")
        self._details_toggle.setCheckable(True)
        self._details_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self._details_toggle.toggled.connect(self._on_details_toggled)
        self._details_toggle.setVisible(False)
        details_layout.addWidget(self._details_toggle, alignment=Qt.AlignmentFlag.AlignLeft)
        self._raw_details_label = QLabel("", self._details_container)
        self._raw_details_label.setObjectName("activityDetailsLabel")
        self._raw_details_label.setWordWrap(True)
        self._raw_details_label.setVisible(False)
        details_layout.addWidget(self._raw_details_label)
        body_layout.addWidget(self._details_container)

        self._empty_state = EmptyState(
            ACTIVITY_EMPTY_HEADING,
            ACTIVITY_EMPTY_BODY,
            icon_name="pulse",
            parent=body,
        )
        body_layout.addWidget(self._empty_state)
        body_layout.addStretch(1)
        self._refresh()

    def _row_facts(self, run: object) -> tuple[str, str, str, str, str, str]:
        """(name-or-id, id, status label, chip kind, when text, status value)."""
        workflow_id = getattr(run, "workflow_id", "?")
        name = friendly_run_name(self._service, workflow_id)
        status_value = getattr(getattr(run, "status", None), "value", "Unknown")
        label, kind = status_display(status_value, getattr(run, "results", None))
        when = human_timestamp(getattr(run, "finished_at", None))
        return name, workflow_id, label, kind, when, status_value

    def _on_selection_changed(self) -> None:
        self.run_selected.emit()
        row = self._history_list.currentRow()
        if row < 0 or row >= len(self._runs):
            self._details_label.setText(ACTIVITY_DETAILS_EMPTY)
            self._reset_story()
            return
        run = self._runs[row]
        name = friendly_run_name(self._service, getattr(run, "workflow_id", ""))
        step_lines = "\n".join(
            f"Step {idx}: {friendly_step_status(getattr(result.status, 'value', ''))} — "
            f"{clean_step_message(result.message)}"
            for idx, result in enumerate(run.results, start=1)
        )
        label, _kind = status_display(getattr(run.status, "value", "Unknown"), run.results)
        count = len(run.results)
        step_word = "step" if count == 1 else "steps"
        self._details_label.setText(
            f"{name} — {label} ({count} {step_word})" + (f"\n{step_lines}" if step_lines else "")
        )
        self._refresh_story(run)
        self._details_label.adjustSize()
        self._story_label.adjustSize()
        self._details_container.updateGeometry()

    def _on_details_toggled(self, checked: bool) -> None:
        self._details_toggle.setText("Hide details" if checked else "Details")
        self._raw_details_label.setVisible(checked)
        self._details_container.updateGeometry()

    def _clear_story_links(self) -> None:
        while self._story_links_layout.count():
            item = self._story_links_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        self._story_link_buttons = {}

    def _show_story_links(self, links: tuple[tuple[str, str], ...]) -> None:
        self._clear_story_links()
        for run_id, label in links:
            button = QPushButton(label, self._story_links_host)
            button.setObjectName("linkActionButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, target=run_id: self.select_run(target))
            self._story_links_layout.addWidget(button)
            self._story_link_buttons[run_id] = button
        self._story_links_layout.addStretch(1)
        self._story_links_host.setVisible(bool(links))

    def _reset_story(self) -> None:
        self._story_label.setText("")
        self._clear_story_links()
        self._story_container.setVisible(False)
        self._details_toggle.blockSignals(True)
        self._details_toggle.setChecked(False)
        self._details_toggle.setText("Details")
        self._details_toggle.blockSignals(False)
        self._details_toggle.setVisible(False)
        self._raw_details_label.setText("")
        self._raw_details_label.setVisible(False)

    def _refresh_story(self, run: object) -> None:
        story = self._build_story(run)
        self._details_toggle.blockSignals(True)
        self._details_toggle.setChecked(False)
        self._details_toggle.setText("Details")
        self._details_toggle.blockSignals(False)
        self._raw_details_label.setText(self._raw_details_text(run, story))
        self._raw_details_label.setVisible(False)
        self._details_toggle.setVisible(True)
        if story is None:
            self._story_label.setText("")
            self._clear_story_links()
            self._story_container.setVisible(False)
            return
        self._story_label.setText(story.text)
        self._show_story_links(story.links)
        self._story_container.setVisible(True)

    def _saved_workflow(self, workflow_id: str) -> object | None:
        service = self._service
        if service is None or not workflow_id:
            return None
        for path in service.list_saved():
            try:
                workflow = service.load(path)
            except (OnceError, OSError):
                continue
            if getattr(workflow, "workflow_id", None) == workflow_id:
                return workflow
        return None

    def _build_story(self, run: object) -> _RepairStory | None:
        service = self._service
        if service is None:
            return None
        workflow_id = str(getattr(run, "workflow_id", "") or "")
        try:
            repairs = tuple(service.list_repairs(workflow_id))
        except OnceError:
            return None
        connected = _connected_repairs_for_run(repairs, str(getattr(run, "run_id", "") or ""))
        if not connected:
            return None
        try:
            overrides = {
                record.override_id: record for record in service.list_overrides(workflow_id)
            }
        except OnceError:
            overrides = {}
        workflow = self._saved_workflow(workflow_id)
        steps = (
            {step.step_id: step for step in getattr(workflow, "steps", ())}
            if workflow is not None
            else {}
        )
        runs = {getattr(item, "run_id", ""): item for item in self._runs}
        return _build_repair_story(connected, runs, steps, overrides, workflow)

    def _raw_details_text(self, run: object, story: _RepairStory | None) -> str:
        lines = [
            f"Run {getattr(run, 'run_id', '')}",
            f"Automation {getattr(run, 'workflow_id', '')}",
            f"Status {getattr(getattr(run, 'status', None), 'value', '')}",
        ]
        for index, result in enumerate(getattr(run, "results", ()) or (), start=1):
            status_value = getattr(getattr(result, "status", None), "value", "")
            line = f"Step {index}: {getattr(result, 'step_id', '')} · {status_value}"
            evidence = tuple(getattr(result, "evidence", ()) or ())
            if evidence:
                line += " · evidence " + "; ".join(str(item) for item in evidence)
            resolution = getattr(result, "resolution", None)
            if resolution is not None:
                strategies = ",".join(
                    str(value) for value in (getattr(resolution, "strategy", ()) or ())
                )
                line += (
                    f" · resolution {getattr(resolution, 'decision', '')}"
                    f" {strategies} ({getattr(resolution, 'confidence', '')})"
                )
            lines.append(line)
        if story is not None:
            lines.extend(story.raw)
        return "\n".join(lines)

    def refresh(self) -> None:
        """Reload the history shown on this read-only page."""
        self._refresh()

    def _apply_empty_state(self) -> None:
        """Show the empty state whenever no runs are left to show."""
        has_runs = bool(self._runs)
        self._history_list.setVisible(has_runs)
        self._details_container.setVisible(has_runs)
        self._empty_state.setVisible(not has_runs)
        running = any(
            getattr(getattr(run, "status", None), "value", "") == "RUNNING" for run in self._runs
        )
        self._clear_all_button.setEnabled(has_runs and not running)

    def _refresh(self) -> None:
        self._history_list.clear()
        if self._service is None:
            self._runs = ()
            self._band.set_micro("0 runs recorded")
            self._reset_story()
            self._apply_empty_state()
            return
        self._runs = self._service.history()
        count = len(self._runs)
        self._band.set_micro(f"{count} run{'s' if count != 1 else ''} recorded")
        for run in self._runs:
            name, workflow_id, label, kind, when, status_value = self._row_facts(run)
            run_id = getattr(run, "run_id", "")
            caption = self._caption_for(run, when)
            item = QListWidgetItem(name)
            item.setForeground(QColor(0, 0, 0, 0))
            item.setData(Qt.UserRole, workflow_id)
            item.setToolTip(f"{name} — {label}" + (f" — {caption}" if caption else ""))
            row = RunRow(
                name,
                label,
                kind,
                caption,
                delete_enabled=status_value != "RUNNING",
                # A run cannot be repeated while this one is still going.
                rerun_enabled=status_value != "RUNNING",
                # Only a run that actually stopped on a step can be repaired.
                repair_enabled=self._stopped_on_a_step(run),
                on_delete=lambda rid=run_id, run_name=name: self._delete_run(rid, run_name),
                on_rerun=lambda wid=workflow_id: self._rerun(wid),
                on_repair=lambda r=run: self._repair(r),
                parent=self._history_list,
            )
            # The row's own hint keeps every row the same height, whatever
            # its caption length.
            item.setSizeHint(row.sizeHint())
            self._history_list.addItem(item)
            self._history_list.setItemWidget(item, row)
        # Measure the rows instead of assuming ROW_HEIGHT: a one-line caption
        # row is shorter than that constant, and the fixed formula left a tall
        # empty box under the last run and pushed the details card down.
        rows_height = sum(
            self._history_list.sizeHintForRow(i) for i in range(self._history_list.count())
        )
        rows_height += 2 * self._history_list.frameWidth()
        self._history_list.setFixedHeight(max(ROW_HEIGHT, min(520, rows_height)))
        self._details_label.setText(ACTIVITY_DETAILS_EMPTY)
        self._reset_story()
        self._apply_empty_state()

    def _caption_for(self, run: object, when: str) -> str:
        """One line: when it ran, how long it took, and why it stopped."""
        duration = human_duration(
            getattr(run, "started_at", None), getattr(run, "finished_at", None)
        )
        parts = [part for part in (when, f"took {duration}" if duration else "") if part]
        reason = clean_step_message(failure_reason(getattr(run, "results", ())))
        if reason:
            parts.append(f"Stopped: {reason}")
        return " · ".join(parts)

    @staticmethod
    def _stopped_on_a_step(run: object) -> bool:
        """True when this run has a failed step the repair panel can replace."""
        return any(
            getattr(getattr(result, "status", None), "value", "") == StepStatus.FAILED.value
            for result in getattr(run, "results", ())
        )

    def _rerun(self, workflow_id: str) -> None:
        """Ask for one more run of the saved automation behind this history row."""
        self.rerun_requested.emit(workflow_id)

    def _repair(self, run: object) -> None:
        """Open the repair panel for the step this run stopped on."""
        self.repair_requested.emit(run)

    def _delete_run(self, run_id: str, name: str) -> None:
        """Delete one finished run after an explicitly confirmed dialog."""
        if self._service is None:
            return
        choice = DeleteConfirmDialog(run_delete_message(name), parent=self).ask()
        if not choice.confirmed:
            return
        try:
            self._service.delete_run(run_id)
        except OnceError as error:
            self._details_label.setText(str(error))
            return
        self._refresh()

    def _clear_all_runs(self) -> None:
        """Delete every finished run after naming the count in the dialog."""
        if self._service is None or not self._runs:
            return
        count = len(self._runs)
        choice = DeleteConfirmDialog(clear_runs_message(count), parent=self).ask()
        if not choice.confirmed:
            return
        try:
            self._service.clear_runs()
        except OnceError as error:
            self._details_label.setText(str(error))
            return
        self._refresh()

    def select_run(self, run_id: str) -> None:
        """Select a run by run_id after refreshing."""
        self._refresh()
        for index, run in enumerate(self._runs):
            if getattr(run, "run_id", None) == run_id:
                self._history_list.setCurrentRow(index)
                return

    def set_service(self, service: WorkflowService | None) -> None:
        self._service = service
        self._refresh()
