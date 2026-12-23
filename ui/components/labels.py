"""Text labels that stay inside their row.

A plain ``QLabel`` reports the width of its whole text as its minimum, so a
long automation name in a horizontal row pushes the status chip and the action
buttons past the row's right edge (they were cut off at 960x600). ``ElidedLabel``
gives the layout a zero minimum width and paints the text elided with an
ellipsis instead of growing.

``text()`` still returns the full value: callers and tests read it as data, and
only the painted string is shortened. ``displayed_text()`` exposes the painted
string for tests.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget


class ElidedLabel(QLabel):
    """A one-line label that elides with "…" instead of widening its row."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._full_text = text
        # Ignored: the label takes whatever width the row gives it and never
        # argues for more. Without this a long name pushes its siblings out.
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)
        self.setWordWrap(False)
        self.setText(text)

    def text(self) -> str:
        """The full text, not the elided string Qt paints."""
        return self._full_text

    def setText(self, text: str) -> None:  # noqa: N802 - Qt name
        self._full_text = text
        self.setToolTip(text)
        self._apply_elision()

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt name
        """No minimum width: a plain QLabel reports its whole text here.

        Without this override the Ignored size policy is not enough; Qt still
        reserves the full text width as the row's minimum and the row grows
        past the page again.
        """
        return QSize(0, super().minimumSizeHint().height())

    def displayed_text(self) -> str:
        """The string Qt actually paints (shortened when it does not fit)."""
        return super().text()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt name
        super().resizeEvent(event)
        self._apply_elision()

    def _apply_elision(self) -> None:
        width = self.contentsRect().width()
        if width <= 1:
            # Before the first layout pass there is no width to elide against;
            # keep the full text so the height hint is stable.
            super().setText(self._full_text)
            return
        metrics = QFontMetrics(self.font())
        elided = metrics.elidedText(self._full_text, Qt.TextElideMode.ElideRight, width)
        super().setText(elided)
