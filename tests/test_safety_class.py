"""P0-08: every action carries a safety class before it may run.

`DESTRUCTIVE` actions always stop and ask; `REVERSIBLE` actions may run after
the workflow is approved. These are the four contracted test names from
`PILOT_REQUIREMENTS.md`, plus the label and keyboard edge cases.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from engine.resolve.models import Clue, ClueKind, SafetyClass, Surface
from engine.safety import DESTRUCTIVE_LABELS, classify_safety, is_save_action
from engine.workflow import StepDescriptor, StepKind, WorkflowStep
from recorder.drafts import RawDraftAction
from recorder.models import MouseButton, RecordedEvent, RecordedEventKind, UIElementInfo


@dataclass(frozen=True)
class Element:
    name: str | None = None


@dataclass(frozen=True)
class Action:
    kind: str
    button: str | None = None
    element: Element | None = None
    key_name: str | None = None
    has_unsaved_changes: bool | None = None
    preceded_by_save: bool = False


def test_click_on_save_is_reversible() -> None:
    assert classify_safety(Action("MOUSE_CLICK", element=Element("Save"))) is SafetyClass.REVERSIBLE


def test_click_on_delete_is_destructive() -> None:
    assert (
        classify_safety(Action("MOUSE_CLICK", element=Element("Delete"))) is SafetyClass.DESTRUCTIVE
    )


def test_close_after_save_is_reversible() -> None:
    assert (
        classify_safety(Action("WINDOW_CLOSE", has_unsaved_changes=False)) is SafetyClass.REVERSIBLE
    )


def test_close_without_save_is_destructive() -> None:
    assert (
        classify_safety(Action("WINDOW_CLOSE", has_unsaved_changes=True)) is SafetyClass.DESTRUCTIVE
    )


def test_close_with_no_recorded_save_state_fails_closed() -> None:
    assert classify_safety(Action("WINDOW_CLOSE")) is SafetyClass.DESTRUCTIVE


def test_a_save_before_close_proves_reversibility() -> None:
    assert classify_safety(Action("WINDOW_CLOSE", preceded_by_save=True)) is SafetyClass.REVERSIBLE


@pytest.mark.parametrize(
    "label",
    (
        "Delete invoice",
        "Remove row",
        "Discard changes",
        "Overwrite file",
        "Uninstall app",
        "Format drive",
        "Erase disk",
        "Reset settings",
        "Don't save",
        "Supprimer",
        "Effacer",
        "Ne pas enregistrer",
    ),
)
def test_every_destructive_label_is_refused(label: str) -> None:
    assert classify_safety(Action("MOUSE_CLICK", element=Element(label))) is (
        SafetyClass.DESTRUCTIVE
    )


def test_camel_case_automation_id_is_still_destructive() -> None:
    action = {"kind": "MOUSE_CLICK", "element": {"automation_id": "deleteButton"}}

    assert classify_safety(action) is SafetyClass.DESTRUCTIVE


def test_the_destructive_list_is_one_reviewable_module_constant() -> None:
    assert {
        "delete",
        "remove",
        "discard",
        "overwrite",
        "uninstall",
        "format",
        "erase",
        "reset",
        "don't save",
        "ne pas enregistrer",
        "supprimer",
        "effacer",
    } <= DESTRUCTIVE_LABELS


def test_scroll_and_focus_are_read_only() -> None:
    assert classify_safety(Action("SCROLL")) is SafetyClass.READ_ONLY
    assert classify_safety(Action("WINDOW_FOCUS")) is SafetyClass.READ_ONLY
    assert classify_safety(Action("FOCUS_WINDOW")) is SafetyClass.READ_ONLY


def test_middle_click_is_observation_only() -> None:
    assert classify_safety(Action("MOUSE_CLICK", button="middle")) is SafetyClass.READ_ONLY


@pytest.mark.parametrize("keys", ("delete", "shift+delete", "ctrl+delete"))
def test_delete_keystrokes_are_destructive(keys: str) -> None:
    assert classify_safety(Action("KEY_PRESS", key_name=keys)) is SafetyClass.DESTRUCTIVE


def test_navigation_keystrokes_are_reversible() -> None:
    assert classify_safety(Action("KEY_PRESS", key_name="ctrl+end")) is SafetyClass.REVERSIBLE


def test_unknown_actions_fail_closed() -> None:
    assert classify_safety(Action("UNRECOGNISED")) is SafetyClass.DESTRUCTIVE
    assert classify_safety(object()) is SafetyClass.DESTRUCTIVE


# ------------------------------------------------- real recorder objects (#57)


def _draft_action(
    source_event: RecordedEventKind,
    *,
    description: str = "Recorded action.",
    **kwargs: object,
) -> RawDraftAction:
    return RawDraftAction(1, description, source_event, **kwargs)


def test_a_real_draft_save_click_is_reversible() -> None:
    action = _draft_action(
        RecordedEventKind.MOUSE_CLICK,
        description="Click the 'Save' Button.",
        window_title="Invoice",
        element=UIElementInfo(name="Save", control_type="Button"),
        button=MouseButton.LEFT,
    )

    assert classify_safety(action) is SafetyClass.REVERSIBLE


def test_a_real_draft_window_focus_is_read_only() -> None:
    action = _draft_action(
        RecordedEventKind.WINDOW_FOCUS,
        description="Switch to the 'Invoice' window.",
        window_title="Invoice",
    )

    assert classify_safety(action) is SafetyClass.READ_ONLY


def test_a_real_draft_close_without_save_is_destructive() -> None:
    action = _draft_action(
        RecordedEventKind.WINDOW_CLOSE,
        description="The app window closed.",
        window_title="Invoice",
        process_name="invoice.exe",
    )

    assert classify_safety(action) is SafetyClass.DESTRUCTIVE


def test_real_recorded_events_use_the_same_rules() -> None:
    save = RecordedEvent(
        1,
        1_000,
        RecordedEventKind.MOUSE_CLICK,
        window_title="Invoice",
        element=UIElementInfo(name="Save", control_type="Button"),
        button=MouseButton.LEFT,
    )
    focus = RecordedEvent(
        2,
        2_000,
        RecordedEventKind.WINDOW_FOCUS,
        window_title="Invoice",
    )

    assert classify_safety(save) is SafetyClass.REVERSIBLE
    assert classify_safety(focus) is SafetyClass.READ_ONLY


def test_an_unknown_source_event_fails_closed() -> None:
    action = SimpleNamespace(source_event="SOMETHING_NOT_RECORDED")

    assert classify_safety(action) is SafetyClass.DESTRUCTIVE


# ------------------------------------------------- PRESS_KEYS target (#60)


@pytest.mark.parametrize(
    ("keys", "expected"),
    (
        ("ctrl+c", SafetyClass.REVERSIBLE),
        ("ctrl+end", SafetyClass.REVERSIBLE),
        ("delete", SafetyClass.DESTRUCTIVE),
        ("shift+delete", SafetyClass.DESTRUCTIVE),
        ("ctrl+delete", SafetyClass.DESTRUCTIVE),
    ),
)
def test_workflow_step_press_keys_reads_the_target(keys: str, expected: SafetyClass) -> None:
    step = WorkflowStep(
        "press",
        "Observation 1",
        StepKind.PRESS_KEYS,
        "Press the recorded keys.",
        target=json.dumps({"window": {"title": "Invoice"}, "keys": keys}),
    )

    assert classify_safety(step) is expected


def test_press_keys_without_readable_keys_fails_closed() -> None:
    step = WorkflowStep(
        "press",
        "Press keys",
        StepKind.PRESS_KEYS,
        "Press the recorded keys.",
        target=json.dumps({"window": {"title": "Invoice"}}),
    )

    assert classify_safety(step) is SafetyClass.DESTRUCTIVE


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    (
        ({"key": "c", "modifiers": ("ctrl",)}, SafetyClass.REVERSIBLE),
        ({"key_name": "end", "modifiers": ("ctrl",)}, SafetyClass.REVERSIBLE),
        ({"key_name": "delete"}, SafetyClass.DESTRUCTIVE),
        ({"key": "delete", "modifiers": ("shift",)}, SafetyClass.DESTRUCTIVE),
    ),
)
def test_real_draft_key_events_are_key_aware(
    kwargs: dict[str, object], expected: SafetyClass
) -> None:
    action = _draft_action(RecordedEventKind.KEY_PRESS, **kwargs)

    assert classify_safety(action) is expected


# --------------------------------------------- WorkflowStep target labels (#53)


def test_a_step_target_label_is_stronger_than_its_generic_name() -> None:
    step = WorkflowStep(
        "click",
        "Observation 1",
        StepKind.CLICK_UI_ELEMENT,
        "Click the button.",
        target=json.dumps(
            {
                "window": {"title": "Invoice"},
                "element": {"name": "Delete", "control_type": "Button"},
            }
        ),
    )

    assert classify_safety(step) is SafetyClass.DESTRUCTIVE


def test_a_step_name_cannot_override_a_safe_target() -> None:
    step = WorkflowStep(
        "click",
        "Click Delete",
        StepKind.CLICK_UI_ELEMENT,
        "Click the button.",
        target=json.dumps(
            {
                "window": {"title": "Invoice"},
                "element": {"name": "OK", "control_type": "Button"},
            }
        ),
    )

    assert classify_safety(step) is SafetyClass.REVERSIBLE


def test_a_step_target_automation_id_is_destructive() -> None:
    step = WorkflowStep(
        "click",
        "Observation 1",
        StepKind.CLICK_UI_ELEMENT,
        "Click the button.",
        target=json.dumps(
            {
                "window": {"title": "Invoice"},
                "element": {"automation_id": "deleteButton", "control_type": "Button"},
            }
        ),
    )

    assert classify_safety(step) is SafetyClass.DESTRUCTIVE


@pytest.mark.parametrize("label", ("Delete", "Supprimer"))
def test_middle_click_on_a_destructive_label_is_still_destructive(label: str) -> None:
    action = _draft_action(
        RecordedEventKind.MOUSE_CLICK,
        description=f"Middle-click the '{label}' Button.",
        element=UIElementInfo(name=label, control_type="Button"),
        button=MouseButton.MIDDLE,
    )

    assert classify_safety(action) is SafetyClass.DESTRUCTIVE


# ------------------------------------------------ close-after-save evidence (#53)


def test_close_after_a_recorded_save_is_reversible() -> None:
    close = _draft_action(
        RecordedEventKind.WINDOW_CLOSE,
        description="The app window closed.",
        window_title="Invoice",
        process_name="invoice.exe",
    )

    assert classify_safety(close, saved_before_close=True) is SafetyClass.REVERSIBLE


def test_explicit_unsaved_state_beats_recorded_save_evidence() -> None:
    close = SimpleNamespace(kind="WINDOW_CLOSE", has_unsaved_changes=True)

    assert classify_safety(close, saved_before_close=True) is SafetyClass.DESTRUCTIVE


def test_is_save_action_uses_recorded_keys_and_labels() -> None:
    keyboard_save = _draft_action(RecordedEventKind.KEY_PRESS, key="s", modifiers=("ctrl",))
    clicked_save = _draft_action(
        RecordedEventKind.MOUSE_CLICK,
        element=UIElementInfo(name="Save", control_type="Button"),
        button=MouseButton.LEFT,
    )
    delete_click = _draft_action(
        RecordedEventKind.MOUSE_CLICK,
        element=UIElementInfo(name="Delete", control_type="Button"),
        button=MouseButton.LEFT,
    )
    save_as_click = _draft_action(
        RecordedEventKind.MOUSE_CLICK,
        element=UIElementInfo(
            name="Save",
            automation_id="SaveAsButton",
            control_type="Button",
        ),
        button=MouseButton.LEFT,
    )

    assert is_save_action(keyboard_save) is True
    assert is_save_action(clicked_save) is True
    assert is_save_action(delete_click) is False
    assert is_save_action(save_as_click) is False


# ------------------------------------------- key grammar parity (#60, F3)


@pytest.mark.parametrize(
    ("combination", "expected"),
    (
        ("ctrl+c", SafetyClass.REVERSIBLE),
        ("ctrl+end", SafetyClass.REVERSIBLE),
        ("f5", SafetyClass.REVERSIBLE),
        ("delete", SafetyClass.DESTRUCTIVE),
        ("shift+delete", SafetyClass.DESTRUCTIVE),
        ("ctrl+delete", SafetyClass.DESTRUCTIVE),
        ("backspace", SafetyClass.DESTRUCTIVE),
        ("ctrl+backspace", SafetyClass.DESTRUCTIVE),
        ("alt+f4", SafetyClass.DESTRUCTIVE),
        ("alt+tab", SafetyClass.DESTRUCTIVE),
        ("ctrl+shift+escape", SafetyClass.DESTRUCTIVE),
        ("win+r", SafetyClass.DESTRUCTIVE),
        ("ctrl+ctrl+s", SafetyClass.DESTRUCTIVE),
        ("ctrl+banana", SafetyClass.DESTRUCTIVE),
        ("ctrl+", SafetyClass.DESTRUCTIVE),
    ),
)
def test_key_classification_agrees_for_press_keys_and_key_press(
    combination: str, expected: SafetyClass
) -> None:
    step = WorkflowStep(
        "press",
        "Press keys",
        StepKind.PRESS_KEYS,
        "Press the recorded keys.",
        target=json.dumps({"window": {"title": "Invoice"}, "keys": combination}),
    )
    recorded = {"kind": "KEY_PRESS", "key_name": combination}

    assert classify_safety(step) is expected
    assert classify_safety(recorded) is expected


def test_the_classifier_named_keys_match_the_workflow_validator() -> None:
    from engine.safety import _NAMED_KEYS
    from engine.workflow import ALLOWED_KEY_NAMES

    assert _NAMED_KEYS == ALLOWED_KEY_NAMES


# -------------------------------------- target identity over names (F5)


def test_a_generic_step_name_cannot_hide_a_delete_target() -> None:
    step = WorkflowStep(
        "click",
        "Click the button",
        StepKind.CLICK_UI_ELEMENT,
        "Click.",
        target=json.dumps(
            {
                "window": {"title": "Invoice"},
                "element": {"name": "Delete", "control_type": "Button"},
            }
        ),
    )

    assert classify_safety(step) is SafetyClass.DESTRUCTIVE


def test_a_delete_descriptor_clue_wins_over_a_benign_target_name() -> None:
    step = WorkflowStep(
        "click",
        "Click the button",
        StepKind.CLICK_UI_ELEMENT,
        "Click.",
        target=json.dumps(
            {
                "window": {"title": "Invoice"},
                "element": {"name": "OK", "control_type": "Button"},
            }
        ),
        descriptor=StepDescriptor(
            Surface.DESKTOP,
            (Clue(ClueKind.NAME, "Delete file", "name"),),
        ),
    )

    assert classify_safety(step) is SafetyClass.DESTRUCTIVE


@pytest.mark.parametrize("label", ("OK", "Cancel"))
def test_ordinary_button_labels_stay_reversible(label: str) -> None:
    action = _draft_action(
        RecordedEventKind.MOUSE_CLICK,
        description=f"Click the '{label}' Button.",
        element=UIElementInfo(name=label, control_type="Button"),
        button=MouseButton.LEFT,
    )

    assert classify_safety(action) is SafetyClass.REVERSIBLE


def test_a_right_click_on_a_delete_target_is_destructive() -> None:
    action = _draft_action(
        RecordedEventKind.MOUSE_CLICK,
        description="Right-click the 'Delete' Button.",
        element=UIElementInfo(name="Delete", control_type="Button"),
        button=MouseButton.RIGHT,
    )

    assert classify_safety(action) is SafetyClass.DESTRUCTIVE


def test_a_step_with_malformed_target_json_fails_closed() -> None:
    step = WorkflowStep(
        "click",
        "Click Save",
        StepKind.CLICK_UI_ELEMENT,
        "Click Save.",
        target="{not valid json",
    )

    assert classify_safety(step) is SafetyClass.DESTRUCTIVE


def test_raw_draft_action_reads_its_source_event_kind() -> None:
    """#57: a RawDraftAction must classify by source_event, not fall closed."""
    assert (
        classify_safety(
            RawDraftAction(
                1,
                "Click the 'Save' button.",
                RecordedEventKind.MOUSE_CLICK,
                element=Element("Save"),
            )
        )
        is SafetyClass.REVERSIBLE
    )
    assert (
        classify_safety(
            RawDraftAction(2, "Switch to the 'Calculator' window.", RecordedEventKind.WINDOW_FOCUS)
        )
        is SafetyClass.READ_ONLY
    )
    assert (
        classify_safety(
            RawDraftAction(
                3,
                "Click the 'Delete' button.",
                RecordedEventKind.MOUSE_CLICK,
                element=Element("Delete"),
            )
        )
        is SafetyClass.DESTRUCTIVE
    )
    assert (
        classify_safety(
            RawDraftAction(
                4,
                "Middle-click the 'Files' list.",
                RecordedEventKind.MOUSE_CLICK,
                button=MouseButton.MIDDLE,
            )
        )
        is SafetyClass.READ_ONLY
    )


@pytest.mark.parametrize("keys", ("end", "ctrl+end", "f5", "ctrl+s", "shift+tab"))
def test_non_delete_press_keys_is_reversible(keys: str) -> None:
    """#60: only delete keystrokes are destructive, not every PRESS_KEYS."""
    assert classify_safety(Action("PRESS_KEYS", key_name=keys)) is SafetyClass.REVERSIBLE


@pytest.mark.parametrize("keys", ("delete", "shift+delete", "ctrl+delete"))
def test_delete_press_keys_stays_destructive(keys: str) -> None:
    assert classify_safety(Action("PRESS_KEYS", key_name=keys)) is SafetyClass.DESTRUCTIVE
