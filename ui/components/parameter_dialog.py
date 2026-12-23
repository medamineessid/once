"""Ask one run-time value per placeholder before an automation starts."""

from __future__ import annotations

from typing import override

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from ui.components.buttons import ActionButton
from ui.motion import fade_dialog, fit_dialog_to_content
from ui.styles import SPACING_LG, SPACING_MD, SPACING_SM, apply_theme


class ParameterDialog(QDialog):
    """One labelled text field per placeholder; nothing runs without an answer."""

    def __init__(self, names: tuple[str, ...], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("parameterDialog")
        self.setWindowTitle("This automation needs a value")
        self.setModal(True)
        self.setMinimumWidth(440)
        apply_theme(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_SM)

        intro = QLabel(
            "Fill in the value Once should use. It is used for this run only and is never saved.",
            self,
        )
        intro.setObjectName("dialogBody")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self._fields: dict[str, QLineEdit] = {}
        for name in names:
            label = QLabel(name.replace("_", " ").capitalize(), self)
            label.setObjectName("fieldLabel")
            field = QLineEdit(self)
            field.setObjectName("parameterField")
            field.setPlaceholderText(f"Value for {name}")
            layout.addWidget(label)
            layout.addWidget(field)
            self._fields[name] = field

        # The platform's own dialog buttons painted white on the light dialog
        # and could not be read, so both answers are the app's buttons.
        answers = QHBoxLayout()
        answers.addStretch(1)
        self._cancel_button = ActionButton("Cancel", variant="secondary", parent=self)
        self._cancel_button.clicked.connect(self.reject)
        self._ok_button = ActionButton("OK", variant="primary", parent=self)
        self._ok_button.setDefault(True)
        self._ok_button.clicked.connect(self.accept)
        answers.addWidget(self._cancel_button)
        answers.addWidget(self._ok_button)
        layout.addSpacing(SPACING_MD)
        layout.addLayout(answers)

        fit_dialog_to_content(self)
        fade_dialog(self)
        first = next(iter(self._fields.values()), None)
        if first is not None:
            first.setFocus(Qt.FocusReason.OtherFocusReason)

    @property
    def ok_button(self) -> ActionButton:
        """The primary answer, for tests."""
        return self._ok_button

    @property
    def cancel_button(self) -> ActionButton:
        """The outlined cancel answer, for tests."""
        return self._cancel_button

    @override
    def values(self) -> dict[str, str]:
        """The typed values, keyed by placeholder name."""
        return {name: field.text().strip() for name, field in self._fields.items()}

    def ask(self) -> dict[str, str] | None:
        """Show the dialog; None means the person cancelled the run."""
        if self.exec() != QDialog.DialogCode.Accepted:
            return None
        values = self.values()
        if any(not value for value in values.values()) or any(
            "{" in value for value in values.values()
        ):
            return None
        return values
