"""B6: a non-modal pick-one dialog and a read-only, sample-fed run report.

Both views take local sample data from ``tests/fixtures``. They explain what
happened in plain language, never show raw internal ids and never perform an
action: the picker returns the reviewed index and the report has no controls.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QTextEdit,
)

from controller.service import WorkflowService
from ui.components.pick_one_dialog import PickChoice, PickOneDialog
from ui.pages.run_report import RunReport, RunReportPage
from ui.shell import MainWindow, ShellPages
from ui.strings import PICK_ONE_SELECTED_BODY

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict[str, object]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _pick_choices() -> tuple[dict[str, object], tuple[PickChoice, ...]]:
    data = _load("pick_one_sample.json")
    choices = tuple(PickChoice(**choice) for choice in data["choices"])
    return data, choices


def _report() -> RunReport:
    return RunReport.from_dict(_load("run_report_sample.json"))


def _labels(widget) -> list[str]:
    return [label.text() for label in widget.findChildren(QLabel)]


@pytest.fixture
def app(qtbot):
    from PySide6.QtWidgets import QApplication

    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    return application


# --------------------------------------------------------------- pick one


def test_picker_is_non_modal_and_explains_identical_choices(qtbot) -> None:
    data, choices = _pick_choices()
    dialog = PickOneDialog(choices, reason=str(data["reason"]))
    qtbot.addWidget(dialog)
    dialog.show()

    assert dialog.isModal() is False
    assert dialog.windowModality() == Qt.WindowModality.NonModal

    radios = dialog.findChildren(QRadioButton)
    assert [radio.text() for radio in radios] == ["Save", "Save"]
    labels = _labels(dialog)
    assert str(data["reason"]) in labels
    for choice in choices:
        assert choice.detail in labels
        assert choice.location in labels


def test_picker_returns_the_choice_the_person_reviewed(qtbot) -> None:
    data, choices = _pick_choices()
    dialog = PickOneDialog(choices, reason=str(data["reason"]))
    qtbot.addWidget(dialog)
    dialog.show()
    chosen: list[int] = []
    dialog.chosen.connect(chosen.append)

    radios = dialog.findChildren(QRadioButton)
    assert dialog.confirm_button.isEnabled() is False
    qtbot.mouseClick(radios[1], Qt.MouseButton.LeftButton)
    assert dialog.confirm_button.isEnabled() is True
    qtbot.mouseClick(dialog.confirm_button, Qt.MouseButton.LeftButton)

    assert chosen == [1]
    assert dialog.selected_index() == 1
    assert dialog.selected_choice() == choices[1]
    assert dialog.result() == QDialog.DialogCode.Accepted


def test_picker_cannot_choose_without_a_selection(qtbot) -> None:
    data, choices = _pick_choices()
    dialog = PickOneDialog(choices, reason=str(data["reason"]))
    qtbot.addWidget(dialog)
    dialog.show()
    chosen: list[int] = []
    dialog.chosen.connect(chosen.append)

    qtbot.mouseClick(dialog.confirm_button, Qt.MouseButton.LeftButton)

    assert chosen == []
    assert dialog.selected_index() is None


# --------------------------------------------------------------- report


def test_report_shows_the_plain_outcome_and_per_step_evidence(qtbot) -> None:
    report = _report()
    page = RunReportPage()
    qtbot.addWidget(page)
    page.show_report(report)

    labels = _labels(page)
    assert report.automation in labels
    assert "1 of 2 steps ran" in labels
    assert report.steps[0].name in labels
    assert report.steps[0].evidence in labels
    assert "Done" in labels
    assert "Note only" in labels
    assert report.steps[1].evidence in labels


def test_report_never_shows_raw_internal_ids(qtbot) -> None:
    report = _report()
    page = RunReportPage()
    qtbot.addWidget(page)
    page.show_report(report)

    visible = " | ".join([*_labels(page), *[b.text() for b in page.findChildren(QPushButton)]])
    assert report.workflow_id
    assert report.workflow_id not in visible
    assert "click-42" not in visible
    assert "note-7" not in visible


def test_report_is_read_only(qtbot) -> None:
    page = RunReportPage()
    qtbot.addWidget(page)
    page.show_report(_report())

    assert page.findChildren(QPushButton) == []
    assert page.findChildren(QLineEdit) == []
    assert page.findChildren(QTextEdit) == []
    assert page.findChildren(QPlainTextEdit) == []
    assert not hasattr(page, "set_service")
    assert not hasattr(page, "run_requested")


def test_observation_only_report_is_not_labelled_as_a_failure(qtbot) -> None:
    report = RunReport.from_dict(
        {
            "automation": "Read the invoice",
            "outcome": "OBSERVATION_ONLY",
            "steps": [
                {
                    "name": "Read the total",
                    "status": "OBSERVED",
                    "evidence": "Reported only; nothing was performed.",
                }
            ],
        }
    )
    page = RunReportPage()
    qtbot.addWidget(page)
    page.show_report(report)

    labels = _labels(page)
    assert "Observation only — nothing was performed" in labels
    assert "Failed" not in labels


# --------------------------------------------------------------- shell


@pytest.fixture
def window(qtbot, app, tmp_path):
    window = MainWindow(
        service=WorkflowService(workflow_directory=tmp_path / "workflows"),
        app_data_dir=tmp_path,
    )
    qtbot.addWidget(window)
    window.show()
    yield window


def test_shell_shows_the_run_report_and_keeps_activity_highlighted(qtbot, window) -> None:
    report = _report()
    window.show_run_report(report)

    assert window.workspace.currentWidget() is window.run_report_page
    assert window.workspace.currentIndex() == ShellPages.RUN_REPORT
    assert window.sidebar.is_on(ShellPages.ACTIVITY)
    assert report.automation in _labels(window.run_report_page)


def test_shell_opens_a_non_modal_picker_and_emits_the_choice(qtbot, window) -> None:
    data, choices = _pick_choices()
    dialog = window.show_pick_one(choices, reason=str(data["reason"]))
    received: list[int] = []
    window.pick_one_selected.connect(received.append)

    assert dialog.isVisible() is True
    assert dialog.isModal() is False
    assert window.workspace.currentWidget() is window.home_page
    assert window._editor_thread is None

    radios = dialog.findChildren(QRadioButton)
    qtbot.mouseClick(radios[0], Qt.MouseButton.LeftButton)
    qtbot.mouseClick(dialog.confirm_button, Qt.MouseButton.LeftButton)

    assert received == [0]
    assert window.banner.body_text == PICK_ONE_SELECTED_BODY
    assert window.workspace.currentWidget() is window.home_page
    assert window._editor_thread is None


def test_shell_can_reopen_the_picker_after_closing_it(qtbot, window) -> None:
    """A closed picker must not leave a deleted C++ object in the shell."""
    data, choices = _pick_choices()
    first = window.show_pick_one(choices, reason=str(data["reason"]))
    first.close()
    first.deleteLater()
    qtbot.wait(10)
    assert window._pick_one_dialog is None

    second = window.show_pick_one(choices, reason=str(data["reason"]))
    assert second is not first
    assert second.isVisible() is True
    assert second.isModal() is False
