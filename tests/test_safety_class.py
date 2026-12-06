"""P0-08: every action carries a safety class before it may run.

`DESTRUCTIVE` actions always stop and ask; `REVERSIBLE` actions may run after
the workflow is approved. These are the four contracted test names from
`PILOT_REQUIREMENTS.md`, plus the label and keyboard edge cases.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from engine.resolve.models import SafetyClass
from engine.safety import DESTRUCTIVE_LABELS, classify_safety
from recorder.drafts import RawDraftAction
from recorder.models import MouseButton, RecordedEventKind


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
