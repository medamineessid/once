"""Small controlled Qt window for the opt-in smart-replay acceptance test."""

from __future__ import annotations

import argparse
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class ReplaySurface(QWidget):
    def __init__(self, title: str) -> None:
        super().__init__()
        self._base_title = title
        self.setWindowTitle(title)
        self.setAccessibleName(title)

        root = QVBoxLayout(self)
        self._status = QLabel("Ready")
        self._controls = QWidget()
        self._controls_layout = QHBoxLayout(self._controls)
        self._target = QPushButton("Complete harmless test action")
        self._target.setAccessibleName("Complete harmless test action")
        self._target.setObjectName("targetAction")
        self._target.clicked.connect(self._complete)
        self._decoy = QPushButton("Unrelated control")
        self._decoy.setAccessibleName("Unrelated control")
        self._decoy.setObjectName("unrelatedControl")
        self._controls_layout.addWidget(self._target)
        self._controls_layout.addWidget(self._decoy)
        root.addWidget(self._status)
        root.addWidget(self._controls)
        self.resize(560, 180)

    def reorder(self) -> None:
        self._controls_layout.removeWidget(self._target)
        self._controls_layout.removeWidget(self._decoy)
        self._controls_layout.insertWidget(0, self._decoy)
        self._controls_layout.insertWidget(1, self._target)

    def _complete(self) -> None:
        self._status.setText("Action completed")
        completed_title = f"{self._base_title} - completed"
        self.setWindowTitle(completed_title)
        # UIA exposes the accessible name, not the native title, so both must move.
        self.setAccessibleName(completed_title)


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--ready-file", required=True, type=Path)
    parser.add_argument("--command-file", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    app = QApplication([])
    window = ReplaySurface(args.title)

    def process_command() -> None:
        try:
            command = args.command_file.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            return
        args.command_file.unlink()
        if command == "reorder":
            window.reorder()
        elif command == "stop":
            app.quit()

    window.show()
    window.raise_()
    window.activateWindow()
    QTimer.singleShot(500, lambda: args.ready_file.write_text("ready", encoding="utf-8"))
    command_timer = QTimer()
    command_timer.timeout.connect(process_command)
    command_timer.start(50)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
