"""Recorded-event mapping tests for the five U3 step kinds (issue #44)."""

from __future__ import annotations

import json

from ai.models import AnalysisRequest
from ai.provider import deterministic_recording_provider
from engine.resolve.models import SafetyClass
from engine.workflow import StepKind, WorkflowRunner
from recorder.drafts import RawDraft, RawDraftAction
from recorder.models import (
    MouseButton,
    RecordedEventKind,
    ScrollDirection,
    UIElementInfo,
)

WINDOW = {"window_title": "Document - Notepad", "process_name": "notepad.exe"}


def _proposal(actions: tuple[RawDraftAction, ...]):
    draft = RawDraft("mapping-1", actions)
    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))
    WorkflowRunner.validate(proposal.workflow)
    return proposal


def test_mouse_click_variants_map_to_double_right_and_middle() -> None:
    element = UIElementInfo(
        automation_id="saveButton",
        control_type="Button",
        name="Save",
    )
    actions = (
        RawDraftAction(
            1,
            "Double-click the 'Save' button in Document - Notepad.",
            RecordedEventKind.MOUSE_CLICK,
            element=element,
            click_count=2,
            **WINDOW,
        ),
        RawDraftAction(
            2,
            "Right-click the 'Save' button in Document - Notepad.",
            RecordedEventKind.MOUSE_CLICK,
            element=element,
            button=MouseButton.RIGHT,
            **WINDOW,
        ),
        RawDraftAction(
            3,
            "Middle-click the 'Save' button in Document - Notepad.",
            RecordedEventKind.MOUSE_CLICK,
            element=element,
            button=MouseButton.MIDDLE,
            **WINDOW,
        ),
    )

    steps = _proposal(actions).workflow.steps

    assert [step.kind for step in steps] == [
        StepKind.DOUBLE_CLICK_UI_ELEMENT,
        StepKind.RIGHT_CLICK_UI_ELEMENT,
        StepKind.REPORT,
    ]
    assert json.loads(steps[0].target) == {
        "window": {"title": "Document - Notepad"},
        "element": {
            "automation_id": "saveButton",
            "control_type": "Button",
        },
        "interaction": "invoke",
    }
    assert json.loads(steps[1].target)["element"]["automation_id"] == "saveButton"
    assert steps[2].target is None
    assert "observation only" in steps[2].message
    assert steps[0].safety is SafetyClass.REVERSIBLE
    assert steps[1].safety is SafetyClass.REVERSIBLE
    assert steps[2].safety is SafetyClass.READ_ONLY
    assert steps[0].descriptor is not None
    assert steps[1].descriptor is not None


def test_scroll_maps_to_a_bounded_step_with_descriptor_and_safety() -> None:
    action = RawDraftAction(
        1,
        "Scroll down 3 notches over the 'Files' list in Documents.",
        RecordedEventKind.SCROLL,
        process_name="explorer.exe",
        window_title="Documents",
        element=UIElementInfo(
            automation_id="fileList",
            control_type="List",
            name="Files",
        ),
        scroll_direction=ScrollDirection.DOWN,
        scroll_notches=3,
    )

    step = _proposal((action,)).workflow.steps[0]

    assert step.kind is StepKind.SCROLL_UI_ELEMENT
    assert json.loads(step.target) == {
        "window": {"title": "Documents"},
        "element": {"automation_id": "fileList", "control_type": "List"},
        "direction": "down",
        "notches": 3,
    }
    assert step.descriptor is not None
    assert step.safety is SafetyClass.READ_ONLY


def test_key_combinations_and_named_keys_map_to_press_keys() -> None:
    element = UIElementInfo(control_type="Edit", name="Body", automation_id="textBody")
    actions = (
        RawDraftAction(
            1,
            "Press Ctrl+End in Document - Notepad.",
            RecordedEventKind.KEY_PRESS,
            element=element,
            key_name="end",
            modifiers=("ctrl",),
            **WINDOW,
        ),
        RawDraftAction(
            2,
            "Press Delete in Document - Notepad.",
            RecordedEventKind.KEY_PRESS,
            element=element,
            key_name="delete",
            **WINDOW,
        ),
        RawDraftAction(
            3,
            "Press F5 in Document - Notepad.",
            RecordedEventKind.KEY_PRESS,
            key_name="f5",
            **WINDOW,
        ),
    )

    steps = _proposal(actions).workflow.steps

    assert [step.kind for step in steps] == [
        StepKind.PRESS_KEYS,
        StepKind.PRESS_KEYS,
        StepKind.PRESS_KEYS,
    ]
    assert [json.loads(step.target)["keys"] for step in steps] == [
        "ctrl+end",
        "delete",
        "f5",
    ]
    assert steps[0].safety is SafetyClass.REVERSIBLE
    assert steps[1].safety is SafetyClass.DESTRUCTIVE
    assert steps[2].safety is SafetyClass.REVERSIBLE
    assert steps[0].descriptor is not None
    assert steps[1].descriptor is not None


def test_allowlisted_shortcut_keeps_press_shortcut_with_safety() -> None:
    action = RawDraftAction(
        1,
        "Press Enter in Document - Notepad.",
        RecordedEventKind.KEY_PRESS,
        key_name="enter",
        **WINDOW,
    )

    step = _proposal((action,)).workflow.steps[0]

    assert step.kind is StepKind.PRESS_SHORTCUT
    assert json.loads(step.target)["keys"] == "enter"
    assert step.safety is SafetyClass.REVERSIBLE


def test_window_focus_is_mapped_once_and_repeats_are_dropped() -> None:
    actions = (
        RawDraftAction(
            1,
            "Switch to the 'Calculator' window.",
            RecordedEventKind.WINDOW_FOCUS,
            process_name="calc.exe",
            window_title="Calculator",
        ),
        RawDraftAction(
            2,
            "Switch to the 'Calculator' window.",
            RecordedEventKind.WINDOW_FOCUS,
            process_name="calc.exe",
            window_title="Calculator",
        ),
        RawDraftAction(
            3,
            "Switch to the 'Notepad' window.",
            RecordedEventKind.WINDOW_FOCUS,
            process_name="notepad.exe",
            window_title="Notepad",
        ),
    )

    steps = _proposal(actions).workflow.steps

    assert [step.kind for step in steps] == [
        StepKind.FOCUS_WINDOW,
        StepKind.FOCUS_WINDOW,
    ]
    assert [json.loads(step.target) for step in steps] == [
        {"title": "Calculator", "process_name": "calc.exe"},
        {"title": "Notepad", "process_name": "notepad.exe"},
    ]
    assert all(step.safety is SafetyClass.READ_ONLY for step in steps)


def test_refused_key_combination_never_becomes_press_keys() -> None:
    action = RawDraftAction(
        1,
        "Press Alt+F4 in Document - Notepad.",
        RecordedEventKind.KEY_PRESS,
        key_name="f4",
        modifiers=("alt",),
        **WINDOW,
    )

    step = _proposal((action,)).workflow.steps[0]

    assert step.kind is StepKind.REPORT
    assert step.target is None
