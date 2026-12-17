"""Per-recording consent for optional cloud analysis.

The dialog only displays the facts it was given and returns a yes/no answer. It
has no provider client and cannot send anything itself. "Keep it local" is the
default, and the answer is never written to disk: every recording asks again.
"""

from __future__ import annotations

from typing import override

from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget

from ui.components.buttons import ActionButton
from ui.motion import fade_dialog, fit_dialog_to_content
from ui.styles import SPACING_LG, SPACING_MD, SPACING_SM, SPACING_XL, apply_theme

TITLE = "Send this recording for analysis?"
INTRO = "Cloud analysis is optional. Choose what happens to this recording."
PROVIDER_TEXT = "Provider: {provider}"
ENDPOINT_TEXT = "Endpoint: {endpoint}"
SENT_HEADING = "What is sent"
SENT_TEXT = (
    "The action list, including typed text, application paths, process names, and window titles."
)
NOT_SENT_HEADING = "What is not sent"
NOT_SENT_TEXT = (
    "Screenshots, clipboard contents, and password fields. Once cannot "
    "detect every secret, so choose local analysis if you are unsure."
)
LOCAL_LABEL = "Keep it local"
SEND_LABEL = "Send this recording for analysis."


class CloudConsentDialog(QDialog):
    """A deliberate, per-recording choice about optional cloud analysis."""

    def __init__(
        self,
        provider: str,
        endpoint: str,
        *,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("cloudConsentDialog")
        self.setWindowTitle(TITLE)
        self.setModal(True)
        self.setMinimumWidth(520)
        apply_theme(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING_XL, SPACING_LG, SPACING_XL, SPACING_LG)
        layout.setSpacing(SPACING_SM)

        self._title_label = QLabel(TITLE, self)
        self._title_label.setObjectName("dialogTitle")
        self._title_label.setWordWrap(True)
        layout.addWidget(self._title_label)

        self._intro_label = QLabel(INTRO, self)
        self._intro_label.setWordWrap(True)
        layout.addWidget(self._intro_label)

        self._provider_label = QLabel(PROVIDER_TEXT.format(provider=provider), self)
        self._provider_label.setWordWrap(True)
        layout.addWidget(self._provider_label)

        self._endpoint_label = QLabel(ENDPOINT_TEXT.format(endpoint=endpoint), self)
        self._endpoint_label.setWordWrap(True)
        layout.addWidget(self._endpoint_label)

        layout.addSpacing(SPACING_MD)
        self._sent_heading = QLabel(SENT_HEADING, self)
        self._sent_heading.setObjectName("dialogMessage")
        layout.addWidget(self._sent_heading)
        self._sent_label = QLabel(SENT_TEXT, self)
        self._sent_label.setWordWrap(True)
        layout.addWidget(self._sent_label)

        self._not_sent_heading = QLabel(NOT_SENT_HEADING, self)
        self._not_sent_heading.setObjectName("dialogMessage")
        layout.addWidget(self._not_sent_heading)
        self._not_sent_label = QLabel(NOT_SENT_TEXT, self)
        self._not_sent_label.setWordWrap(True)
        layout.addWidget(self._not_sent_label)

        layout.addSpacing(SPACING_MD)
        self._local_button = ActionButton(LOCAL_LABEL, variant="primary", parent=self)
        self._send_button = ActionButton(SEND_LABEL, variant="secondary", parent=self)
        self._local_button.setAutoDefault(False)
        self._send_button.setAutoDefault(False)
        self._local_button.setDefault(True)
        self._local_button.clicked.connect(self.reject)
        self._send_button.clicked.connect(self.accept)
        layout.addWidget(self._local_button)
        layout.addWidget(self._send_button)

    @property
    def provider_text(self) -> str:
        return self._provider_label.text()

    @property
    def endpoint_text(self) -> str:
        return self._endpoint_label.text()

    @property
    def sent_text(self) -> str:
        return self._sent_label.text()

    @property
    def not_sent_text(self) -> str:
        return self._not_sent_label.text()

    @property
    def local_button(self) -> ActionButton:
        """The default, fail-closed answer."""
        return self._local_button

    @property
    def send_button(self) -> ActionButton:
        return self._send_button

    @override
    def showEvent(self, event) -> None:
        super().showEvent(event)
        fit_dialog_to_content(self)
        fade_dialog(self)

    def ask(self) -> bool:
        """Show the dialog; True only when the person explicitly chose send."""
        self.exec()
        return self.result() == int(QDialog.DialogCode.Accepted)
