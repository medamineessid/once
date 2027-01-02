"""Read-only run report: the plain outcome and the evidence behind it.

The page is fed a local ``RunReport`` value. It holds no service, no worker and
no action, so it cannot execute anything; internal ids stay on the value for
traceability and are never rendered. The wording comes from the same helpers
Activity and Home use, so the outcome cannot drift between pages.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from engine.workflow import StepStatus
from ui.components.band import PageBand
from ui.components.cards import Chip, SectionCard
from ui.components.formatting import friendly_step_status, status_display
from ui.components.scroll_page import ScrollPage
from ui.strings import (
    RUN_REPORT_FINISHED,
    RUN_REPORT_READ_ONLY,
    RUN_REPORT_STARTED,
    RUN_REPORT_STEP_FALLBACK,
    RUN_REPORT_STEPS_HEADING,
    RUN_REPORT_SUBTITLE,
    RUN_REPORT_TITLE,
    RUN_REPORT_UNKNOWN_OUTCOME,
    RUN_REPORT_UNTITLED,
)
from ui.styles import SPACING_LG, SPACING_MD, SPACING_XL

_STEP_CHIP_KINDS: dict[StepStatus, str] = {
    StepStatus.SUCCEEDED: "ok",
    StepStatus.VERIFIED: "ok",
    StepStatus.FAILED: "fail",
    StepStatus.RUNNING: "running",
    StepStatus.OBSERVED: "neutral",
    StepStatus.SKIPPED: "neutral",
    StepStatus.INCONCLUSIVE: "neutral",
    StepStatus.PENDING: "neutral",
}


def _text(value: object) -> str:
    """Return a trimmed string for JSON-shaped input, never the word None."""
    return value.strip() if isinstance(value, str) else ""


@dataclass(frozen=True)
class RunReportStep:
    """One step as the report may show it: a name, a status and its evidence."""

    name: str
    status: StepStatus
    evidence: str = ""
    step_id: str = ""


@dataclass(frozen=True)
class RunReport:
    """A finished or partial run, reduced to what the report may show."""

    automation: str
    outcome: str
    steps: tuple[RunReportStep, ...] = ()
    workflow_id: str = ""
    started_at: str = ""
    finished_at: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> RunReport:
        """Build a report from local sample-shaped data."""
        steps: list[RunReportStep] = []
        raw_steps = data.get("steps", [])
        if isinstance(raw_steps, list):
            for item in raw_steps:
                if not isinstance(item, Mapping):
                    continue
                raw_status = _text(item.get("status")) or StepStatus.PENDING.value
                try:
                    status = StepStatus(raw_status)
                except ValueError:
                    status = StepStatus.PENDING
                steps.append(
                    RunReportStep(
                        name=_text(item.get("name")),
                        status=status,
                        evidence=_text(item.get("evidence")),
                        step_id=_text(item.get("step_id")),
                    )
                )
        return cls(
            automation=_text(data.get("automation")),
            outcome=_text(data.get("outcome")),
            steps=tuple(steps),
            workflow_id=_text(data.get("workflow_id")),
            started_at=_text(data.get("started_at")),
            finished_at=_text(data.get("finished_at")),
        )


class RunReportPage(QWidget):
    """A read-only rendering of one `RunReport`; no controls, no service."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current: RunReport | None = None
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._band = PageBand(
            RUN_REPORT_TITLE,
            description=RUN_REPORT_SUBTITLE,
            parent=self,
        )
        layout.addWidget(self._band)

        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(SPACING_XL, SPACING_LG, SPACING_XL, SPACING_LG)
        body_layout.setSpacing(SPACING_MD)

        self._content = QWidget(body)
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(SPACING_MD)
        body_layout.addWidget(self._content)
        body_layout.addStretch(1)
        layout.addWidget(ScrollPage(body, self), stretch=1)

    def _clear_content(self) -> None:
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def show_report(self, report: RunReport) -> None:
        """Render one report; replaces whatever was shown before."""
        self._current = report
        self._clear_content()

        count = len(report.steps)
        self._band.set_micro(f"{count} step{'s' if count != 1 else ''}")
        self._content_layout.addWidget(self._outcome_card(report))

        heading = QLabel(RUN_REPORT_STEPS_HEADING, self._content)
        heading.setObjectName("sectionCardTitle")
        self._content_layout.addWidget(heading)

        for step in report.steps:
            self._content_layout.addWidget(self._step_card(step))
        self._content_layout.addStretch(1)

    def _outcome_card(self, report: RunReport) -> SectionCard:
        card = SectionCard(
            report.automation or RUN_REPORT_UNTITLED,
            parent=self._content,
        )
        label, kind = status_display(report.outcome, report.steps)
        if label in ("", "Unknown") or label == report.outcome:
            label = RUN_REPORT_UNKNOWN_OUTCOME
        card.content.addWidget(
            Chip(label, kind=kind, parent=card),
            alignment=Qt.AlignmentFlag.AlignLeft,
        )
        if report.started_at:
            card.content.addWidget(self._caption(f"{RUN_REPORT_STARTED} {report.started_at}", card))
        if report.finished_at:
            card.content.addWidget(
                self._caption(f"{RUN_REPORT_FINISHED} {report.finished_at}", card)
            )
        read_only = self._caption(RUN_REPORT_READ_ONLY, card)
        read_only.setWordWrap(True)
        card.content.addWidget(read_only)
        return card

    def _step_card(self, step: RunReportStep) -> SectionCard:
        card = SectionCard(step.name or RUN_REPORT_STEP_FALLBACK, parent=self._content)
        card.content.addWidget(
            Chip(
                friendly_step_status(step.status.value),
                kind=_STEP_CHIP_KINDS.get(step.status, "neutral"),
                parent=card,
            ),
            alignment=Qt.AlignmentFlag.AlignLeft,
        )
        if step.evidence:
            evidence = QLabel(step.evidence, card)
            evidence.setObjectName("cardBody")
            evidence.setWordWrap(True)
            card.content.addWidget(evidence)
        return card

    @staticmethod
    def _caption(text: str, parent: QWidget) -> QLabel:
        caption = QLabel(text, parent)
        caption.setObjectName("rowCaption")
        return caption
