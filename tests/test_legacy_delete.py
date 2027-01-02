"""Legacy-window destructive actions must confirm before deleting.

The confirmation uses the app's tokenised `ConfirmDialog`, not a stock
`QMessageBox`, so these tests stub `ConfirmDialog.ask` and also check that the
dialog names the target and defaults to Cancel.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from controller.recording import RecordingService
from controller.service import WorkflowService
from recorder.models import Recording
from recorder.storage import RecordingStore
from ui.components.dialog import ConfirmDialog
from ui.main_window import MainWindow


@pytest.fixture
def app(qtbot):
    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    return application


def test_legacy_recording_delete_requires_confirmation(
    qtbot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    recordings = tmp_path / "recordings"
    RecordingStore(recordings).save(Recording("legacy-recording", 1, ()))
    recording_path = recordings / "legacy-recording.json"
    service = WorkflowService()
    window = MainWindow(service, RecordingService(recordings))
    qtbot.addWidget(window)
    window._recording_list.clear()
    window._recording_list.addItem("legacy-recording")
    window._recording_list.setCurrentRow(0)
    dialogs: list[ConfirmDialog] = []

    def refuse(dialog: ConfirmDialog) -> bool:
        dialogs.append(dialog)
        return False

    monkeypatch.setattr(ConfirmDialog, "ask", refuse)
    window._delete_recording()

    assert dialogs, "deleting a recording must ask first"
    assert dialogs[0].text() == "Delete recording 'legacy-recording'? This cannot be undone."
    assert dialogs[0].action_button.text() == "Delete"
    assert dialogs[0].cancel_button.isDefault()
    assert recording_path.exists()

    monkeypatch.setattr(ConfirmDialog, "ask", lambda dialog: True)
    window._delete_recording()

    assert not recording_path.exists()
    service.close()


def test_legacy_replay_execute_requires_confirmation(
    qtbot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = WorkflowService()
    window = MainWindow(service)
    qtbot.addWidget(window)
    window._current_workflow = service.demo_workflow()
    window._authorized_root = tmp_path
    dialogs: list[ConfirmDialog] = []

    def refuse(dialog: ConfirmDialog) -> bool:
        dialogs.append(dialog)
        return False

    monkeypatch.setattr(ConfirmDialog, "ask", refuse)
    window._execute_replay()

    assert dialogs, "executing a replay must ask first"
    assert dialogs[0].text() == "Execute the approved read-only replay in the selected folder?"
    assert dialogs[0].action_button.text() == "Run"
    assert dialogs[0].cancel_button.isDefault()
    assert window._thread is None
    service.close()
