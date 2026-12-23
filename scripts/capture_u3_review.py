"""Capture the U3-6 recorded-draft review page for visual review.

Run once per scale factor, from the repository root:

    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 \\
        python scripts/capture_u3_review.py shots/u3-review
    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 \\
        python scripts/capture_u3_review.py shots/u3-review

The script builds the real shell with a temporary app-data directory, loads a
draft containing every F1 step kind plus one position-only and one
observation-only step, and saves top, bottom, and one-step-skipped captures at
960 and 1600 logical pixels wide.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(REPO))

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QScrollArea  # noqa: E402

from ai.models import ProviderDraft  # noqa: E402
from controller.recording import RecordingService  # noqa: E402
from controller.service import WorkflowService  # noqa: E402
from engine.resolve import Clue, ClueKind, Surface  # noqa: E402
from engine.workflow import StepDescriptor, StepKind, Workflow, WorkflowStep  # noqa: E402
from ui.shell import MainWindow, ShellPages  # noqa: E402

WINDOW = {"title": "Notes — Untitled"}
ELEMENT = {"name": "Save", "control_type": "Button"}


def step(
    step_id: str,
    kind: StepKind,
    name: str,
    target: dict | None = None,
    *,
    message: str = "Recorded.",
    descriptor: StepDescriptor | None = None,
) -> WorkflowStep:
    return WorkflowStep(
        step_id,
        name,
        kind,
        message,
        target=json.dumps(target) if target is not None else None,
        descriptor=descriptor,
    )


def sample_draft() -> ProviderDraft:
    """A draft with every F1 kind, a position-only click, and a note."""
    described = StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(ClueKind.NAME, "Save", "element.name"),),
    )
    steps = (
        step("focus", StepKind.FOCUS_WINDOW, "Switch to Notes", {"title": "Notes — Untitled"}),
        step(
            "double",
            StepKind.DOUBLE_CLICK_UI_ELEMENT,
            "Double-click the notes list",
            {"window": WINDOW, "element": {"name": "Notes", "control_type": "List"}},
            descriptor=described,
        ),
        step(
            "right",
            StepKind.RIGHT_CLICK_UI_ELEMENT,
            "Right-click the first note",
            {"window": WINDOW, "element": {"name": "First note", "control_type": "ListItem"}},
            descriptor=described,
        ),
        step(
            "scroll",
            StepKind.SCROLL_UI_ELEMENT,
            "Scroll the notes list",
            {
                "window": WINDOW,
                "element": {"name": "Notes", "control_type": "List"},
                "direction": "down",
                "notches": 3,
            },
            descriptor=described,
        ),
        step(
            "keys",
            StepKind.PRESS_KEYS,
            "Press Ctrl+End",
            {"window": WINDOW, "keys": "ctrl+end"},
        ),
        step(
            "type",
            StepKind.TYPE_TEXT,
            "Type the meeting note",
            {
                "window": WINDOW,
                "element": {"name": "Body", "control_type": "Edit"},
                "text": "Bring the draft.",
            },
            descriptor=described,
        ),
        step(
            "position",
            StepKind.CLICK_UI_ELEMENT,
            "Click the recorded control",
            {"window": WINDOW, "element": {"name": "Recorded control", "control_type": "Button"}},
        ),
        step(
            "note",
            StepKind.REPORT,
            "Middle-click note",
            message="Once recorded this but cannot repeat it.",
        ),
    )
    return ProviderDraft(
        goal="Tidy the meeting notes",
        workflow=Workflow("u3-review-shots", "Tidy the meeting notes", steps),
    )


def settle(app: QApplication) -> None:
    for _ in range(10):
        app.processEvents()
        app.sendPostedEvents()
    QTest.qWait(200)
    app.processEvents()


def save(window: MainWindow, path: Path) -> None:
    pixmap = window.grab()
    if not pixmap.save(str(path), "PNG"):
        raise SystemExit(f"capture failed: {path}")
    print(f"{path} ({pixmap.width()}x{pixmap.height()})")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: capture_u3_review.py <output-dir>")
        return 2
    out_dir = Path(sys.argv[1]).expanduser()
    if not out_dir.is_absolute():
        out_dir = REPO / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    data_dir = Path(tempfile.mkdtemp(prefix="once-u3-review-"))

    app = QApplication(sys.argv)
    service = WorkflowService.for_app_data(data_dir)
    window = MainWindow(
        service,
        RecordingService(data_dir / "recordings"),
        verifier_config=None,
        verifier_note=None,
        app_data_dir=data_dir,
    )
    window.show()
    settle(app)
    window.review_page.load_proposal(sample_draft())
    window._show_page(ShellPages.REVIEW)
    settle(app)

    scroll = window.review_page.findChild(QScrollArea, "detailsScrollArea")
    if scroll is None:
        raise SystemExit("review scroll area not found")
    scale = os.environ.get("QT_SCALE_FACTOR", "1").replace(".", "-")

    try:
        for width, height in ((960, 900), (1600, 1000)):
            window.resize(width, height)
            settle(app)
            save(window, out_dir / f"review-{width}-scale{scale}.png")

            scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
            settle(app)
            save(window, out_dir / f"review-{width}-scale{scale}-bottom.png")

            window.review_page._step_checks["focus"].setChecked(False)
            scroll.verticalScrollBar().setValue(0)
            settle(app)
            save(window, out_dir / f"review-{width}-scale{scale}-skipped.png")
            window.review_page._step_checks["focus"].setChecked(True)
    finally:
        window.close()
        service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
