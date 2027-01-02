"""U3-6: the recorded-draft review page explains and controls the new actions."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtWidgets import QCheckBox, QLabel, QLineEdit, QListWidget, QScrollArea, QWidget

from ai.models import ProviderDraft
from controller.service import WorkflowService
from engine.resolve import Clue, ClueKind, Surface
from engine.workflow import StepDescriptor, StepKind, Workflow, WorkflowStep
from ui.pages.review import ReviewPage

WINDOW = {"title": "Notes"}
ELEMENT = {"name": "Save", "control_type": "Button"}
POSITION_MARK = "Once will find this control by its position. It may not survive a layout change."
OBSERVATION_MARK = "Once recorded this but cannot repeat it."


def step(
    step_id: str,
    kind: StepKind,
    *,
    name: str,
    target: dict | None = None,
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


def draft(*steps: WorkflowStep) -> ProviderDraft:
    return ProviderDraft(
        goal="Do the recorded task",
        workflow=Workflow("u3-review", "Review the recorded task", tuple(steps)),
    )


def visible_texts(page: ReviewPage) -> list[str]:
    texts: list[str] = []
    for child in [page, *page.findChildren(QWidget)]:
        if isinstance(child, (QLabel, QCheckBox, QLineEdit)):
            texts.append(child.text())
        if isinstance(child, QListWidget):
            texts.extend(
                child.item(row).text()
                for row in range(child.count())
                if child.item(row) is not None
            )
    return [text for text in texts if text and text.strip()]


def all_f1_steps() -> tuple[WorkflowStep, ...]:
    executable = str(Path(sys.executable).with_suffix(".exe"))
    return (
        step(
            "close",
            StepKind.CLOSE_APPLICATION,
            name="Close the recorded application",
            target={"executable": executable},
        ),
        step("focus", StepKind.FOCUS_WINDOW, name="Switch to Notes", target={"title": "Notes"}),
        step(
            "double",
            StepKind.DOUBLE_CLICK_UI_ELEMENT,
            name="Double-click Save",
            target={"window": WINDOW, "element": ELEMENT},
        ),
        step(
            "right",
            StepKind.RIGHT_CLICK_UI_ELEMENT,
            name="Right-click Save",
            target={"window": WINDOW, "element": ELEMENT},
        ),
        step(
            "scroll",
            StepKind.SCROLL_UI_ELEMENT,
            name="Scroll the file list",
            target={
                "window": WINDOW,
                "element": {"name": "Files", "control_type": "List"},
                "direction": "down",
                "notches": 3,
            },
        ),
        step(
            "keys",
            StepKind.PRESS_KEYS,
            name="Press Ctrl+End",
            target={"window": WINDOW, "keys": "ctrl+end"},
        ),
        step(
            "type",
            StepKind.TYPE_TEXT,
            name="Type the note",
            target={
                "window": WINDOW,
                "element": {"name": "Body", "control_type": "Edit"},
                "text": "hello",
            },
        ),
        step(
            "shortcut",
            StepKind.PRESS_SHORTCUT,
            name="Save the note",
            target={"window": WINDOW, "keys": "ctrl+s"},
        ),
    )


def test_new_step_kinds_have_plain_sentences(qtbot) -> None:
    page = ReviewPage()
    qtbot.addWidget(page)

    page.load_proposal(draft(*all_f1_steps()))

    text = "\n".join(visible_texts(page)).lower()
    assert 'it will switch to "notes".' in text
    assert 'it will double-click the "save" button in "notes".' in text
    assert 'it will right-click the "save" button in "notes".' in text
    assert 'it will scroll down 3 notches in the "files" list.' in text
    assert 'it will press "ctrl+end" in "notes".' in text
    assert 'it will type the recorded text into the "body" edit in "notes".' in text
    assert 'it will press "ctrl+s" in "notes".' in text
    assert "it will close the recorded application." in text


def test_position_only_step_is_marked(qtbot) -> None:
    page = ReviewPage()
    qtbot.addWidget(page)
    descriptor = StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(ClueKind.NAME, "Save", "name"),),
    )

    page.load_proposal(
        draft(
            step(
                "position",
                StepKind.CLICK_UI_ELEMENT,
                name="Click the recorded control",
                target={"window": WINDOW, "element": ELEMENT},
            ),
            step(
                "described",
                StepKind.CLICK_UI_ELEMENT,
                name="Click Save",
                target={"window": WINDOW, "element": ELEMENT},
                descriptor=descriptor,
            ),
        )
    )

    text = "\n".join(visible_texts(page))
    assert text.count(POSITION_MARK) == 1


def test_observation_only_step_is_marked(qtbot) -> None:
    page = ReviewPage()
    qtbot.addWidget(page)

    page.load_proposal(
        draft(
            step(
                "note",
                StepKind.REPORT,
                name="Middle-click note",
                message="Once recorded this but cannot repeat it.",
            ),
            step("focus", StepKind.FOCUS_WINDOW, name="Switch to Notes", target={"title": "Notes"}),
        )
    )

    text = "\n".join(visible_texts(page))
    assert OBSERVATION_MARK in text
    assert "note" not in page._step_checks
    assert "focus" in page._step_checks


def test_no_enum_names_in_visible_text(qtbot) -> None:
    page = ReviewPage()
    qtbot.addWidget(page)

    page.load_proposal(draft(*all_f1_steps()))

    text = "\n".join(visible_texts(page))
    for kind in StepKind:
        assert kind.value not in text, f"enum name leaked: {kind.value}"
    for raw in ("step_id", "automation_id", "{", "}", "[", "]"):
        assert raw not in text, f"raw target leaked: {raw}"


def test_review_page_fits_the_narrow_shell_width(qtbot) -> None:
    page = ReviewPage()
    qtbot.addWidget(page)
    page.resize(696, 900)
    page.show()
    page.load_proposal(draft(*all_f1_steps()))
    qtbot.wait(60)

    scroll = page.findChild(QScrollArea, "detailsScrollArea")
    assert scroll is not None
    assert not scroll.horizontalScrollBar().isVisible()
    for checkbox in page._step_checks.values():
        row = checkbox.parentWidget()
        assert checkbox.geometry().right() <= row.rect().right()


def test_disabling_a_step_removes_it_from_the_approved_workflow(qtbot, tmp_path: Path) -> None:
    service = WorkflowService.for_app_data(tmp_path / "appdata")
    page = ReviewPage()
    qtbot.addWidget(page)
    page.set_service(service)
    page.load_proposal(
        draft(
            step("focus", StepKind.FOCUS_WINDOW, name="Switch to Notes", target={"title": "Notes"}),
            step(
                "keys",
                StepKind.PRESS_KEYS,
                name="Press Ctrl+End",
                target={"window": WINDOW, "keys": "ctrl+end"},
            ),
        )
    )
    assert set(page._step_checks) == {"focus", "keys"}

    page._step_checks["focus"].setChecked(False)
    approved: list[Workflow] = []
    page.approved.connect(approved.append)

    page._approve()

    assert len(approved) == 1
    assert [item.step_id for item in approved[0].steps] == ["keys"]
    saved = service.list_saved()
    assert len(saved) == 1
    assert [item.step_id for item in service.load(saved[0]).steps] == ["keys"]
