"""Pick-one dialog: choose between controls that match equally well.

The dialog explains why Once is asking and lists every candidate with the
evidence that made it a candidate. It never acts on the desktop: confirming
emits the index the person reviewed, and saving the target or running again
stays with the caller. It is deliberately non-modal, so the page behind it can
still be read while the person decides.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from ui.components.buttons import ActionButton
from ui.strings import (
    PICK_ONE_BODY,
    PICK_ONE_CANCEL,
    PICK_ONE_CHOOSE,
    PICK_ONE_HINT,
    PICK_ONE_TITLE,
)
from ui.styles import SPACING_LG, SPACING_MD, SPACING_SM, SPACING_XL, SPACING_XS


@dataclass(frozen=True)
class PickChoice:
    """One candidate, described in the words the person saw on screen."""

    label: str
    detail: str = ""
    location: str = ""


class PickOneDialog(QDialog):
    """A non-modal list of candidate controls; confirming returns one index."""

    chosen = Signal(int)

    def __init__(
        self,
        choices: tuple[PickChoice, ...],
        *,
        reason: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._choices = tuple(choices)
        self._selected: int | None = None
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self.setObjectName("pickOneDialog")
        self.setWindowTitle(PICK_ONE_TITLE)
        self.setModal(False)
        self.setWindowModality(Qt.WindowModality.NonModal)
        self._build_ui(reason)

    def _build_ui(self, reason: str) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING_XL, SPACING_XL, SPACING_XL, SPACING_XL)
        layout.setSpacing(SPACING_MD)

        title = QLabel(PICK_ONE_TITLE, self)
        title.setObjectName("dialogTitle")
        title.setWordWrap(True)
        layout.addWidget(title)

        body = QLabel(PICK_ONE_BODY, self)
        body.setObjectName("dialogMessage")
        body.setWordWrap(True)
        layout.addWidget(body)

        if reason:
            reason_label = QLabel(reason, self)
            reason_label.setObjectName("rowCaption")
            reason_label.setWordWrap(True)
            layout.addWidget(reason_label)

        for index, choice in enumerate(self._choices):
            layout.addWidget(self._choice_card(index, choice))

        hint = QLabel(PICK_ONE_HINT, self)
        hint.setObjectName("rowCaption")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        buttons = QHBoxLayout()
        buttons.setSpacing(SPACING_SM)
        buttons.addStretch(1)
        self.cancel_button = ActionButton(PICK_ONE_CANCEL, variant="secondary", parent=self)
        self.cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.cancel_button)
        self.confirm_button = ActionButton(PICK_ONE_CHOOSE, variant="primary", parent=self)
        self.confirm_button.setEnabled(False)
        self.confirm_button.clicked.connect(self._confirm)
        buttons.addWidget(self.confirm_button)
        layout.addLayout(buttons)

        self.setMinimumWidth(560)

    def _choice_card(self, index: int, choice: PickChoice) -> QFrame:
        card = QFrame(self)
        card.setObjectName("sectionCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(SPACING_LG, SPACING_MD, SPACING_LG, SPACING_MD)
        card_layout.setSpacing(SPACING_XS)

        radio = QRadioButton(choice.label, card)
        radio.setObjectName("pickOneChoice")
        radio.toggled.connect(partial(self._radio_toggled, index))
        self._group.addButton(radio, index)
        # Keep the radio at its natural width: the style only accepts a click
        # inside the indicator + text, and a full-width radio would leave a
        # dead area where the test (and a person) aims for the centre.
        radio_row = QHBoxLayout()
        radio_row.setContentsMargins(0, 0, 0, 0)
        radio_row.addWidget(radio)
        radio_row.addStretch(1)
        card_layout.addLayout(radio_row)

        if choice.detail:
            detail = QLabel(choice.detail, card)
            detail.setObjectName("cardBody")
            detail.setWordWrap(True)
            detail.setIndent(SPACING_XL)
            card_layout.addWidget(detail)
        if choice.location:
            location = QLabel(choice.location, card)
            location.setObjectName("rowCaption")
            location.setWordWrap(True)
            location.setIndent(SPACING_XL)
            card_layout.addWidget(location)
        return card

    def _radio_toggled(self, index: int, checked: bool) -> None:
        if checked:
            self._selected = index
            self.confirm_button.setEnabled(True)

    def _confirm(self) -> None:
        if self._selected is None:
            return
        index = self._selected
        self.chosen.emit(index)
        self.accept()

    def selected_index(self) -> int | None:
        """The index the person chose, or None before they choose."""
        return self._selected

    def selected_choice(self) -> PickChoice | None:
        """The chosen candidate, or None before they choose."""
        if self._selected is None:
            return None
        return self._choices[self._selected]
