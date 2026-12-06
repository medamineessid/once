"""Conservative safety classification for recorded or proposed actions.

The class is stored on the approved workflow; no provider may reclassify a
step at replay time (docs/SMART_REPLAY.md §6). This module only derives the
class once, from what the recorder observed. It never executes anything and
never reads the filesystem, the network, or the desktop.

Unknown actions fail closed as ``DESTRUCTIVE``. A click is not automatically
destructive: the recorded label decides. The destructive-label list lives here
and nowhere else, so it can be reviewed and tested as one list.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from engine.resolve.models import SafetyClass

#: Recorded labels that perform an irreversible or hard-to-undo action.
#: Matched case-insensitively in the recorded UI language.
DESTRUCTIVE_LABELS: frozenset[str] = frozenset(
    {
        "delete",
        "remove",
        "discard",
        "overwrite",
        "uninstall",
        "format",
        "erase",
        "reset",
        "don't save",
        "do not save",
        "ne pas enregistrer",
        "supprimer",
        "effacer",
    }
)

_READ_ONLY_KINDS = frozenset(
    {
        "REPORT",
        "INSPECT_PATH",
        "INSPECT_WINDOW",
        "INSPECT_UI_ELEMENT",
        "INSPECT_PAGE",
        "FIND_PAGE_ELEMENT",
        "WAIT_WINDOW",
        "WAIT_PAGE",
        "VERIFY_PATH_EXISTS",
        "VERIFY_FILE_TEXT",
        "WINDOW_FOCUS",
        "WINDOW_OPEN",
        "WINDOW_TITLE_CHANGED",
        "SCROLL",
        "SCROLL_UI_ELEMENT",
        "FOCUS_WINDOW",
    }
)
_REVERSIBLE_KINDS = frozenset(
    {
        "MOUSE_CLICK",
        "CLICK",
        "DOUBLE_CLICK",
        "RIGHT_CLICK",
        "MOUSE_DOUBLE_CLICK",
        "MOUSE_RIGHT_CLICK",
        "CLICK_UI_ELEMENT",
        "DOUBLE_CLICK_UI_ELEMENT",
        "RIGHT_CLICK_UI_ELEMENT",
        "TEXT_INPUT",
        "TYPE_TEXT",
        "KEY_PRESS",
        "PRESS_KEYS",
        "PRESS_SHORTCUT",
        "LAUNCH_APPLICATION",
        "LAUNCH_BROWSER",
        "NAVIGATE_BROWSER",
        "INTERACT_PAGE_ELEMENT",
    }
)
_CLOSE_KINDS = frozenset(
    {
        "CLOSE_WINDOW",
        "WINDOW_CLOSE",
        "CLOSE_APPLICATION",
        "WINDOW_CLOSED",
    }
)
_UNSAVED_ATTRIBUTES = (
    "has_unsaved_changes",
    "unsaved_changes",
    "document_modified",
    "is_modified",
    "modified",
)
_SAVE_ATTRIBUTES = ("preceded_by_save", "saved_before_close")


def _get(source: object, attribute: str, default: object = None) -> object:
    if isinstance(source, dict):
        return source.get(attribute, default)
    return getattr(source, attribute, default)


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _kind(action: object) -> str:
    """The action's kind, falling back to a raw draft's recorded event kind.

    ``RawDraftAction`` stores the observed kind as ``source_event``; workflow
    steps and recorded events use ``kind``. Reading both here keeps the one
    classifier usable at every layer instead of forcing callers to reshape it.
    """
    value = _get(action, "kind", "")
    resolved = _text(_get(value, "value", value))
    if not resolved:
        value = _get(action, "source_event", "")
        resolved = _text(_get(value, "value", value))
    return resolved.upper()


def _button(action: object) -> str:
    value = _get(action, "button", "")
    return _text(_get(value, "value", value)).lower()


def _recorded_labels(action: object) -> tuple[str, ...]:
    """Every recorded label that may name what the action does."""
    labels: list[str] = []
    element = _get(action, "element")
    if element is not None:
        for attribute in ("name", "automation_id", "class_name"):
            labels.append(_text(_get(element, attribute, "")))
    for attribute in ("name", "label", "target_name", "control_name", "description", "message"):
        labels.append(_text(_get(action, attribute, "")))
    return tuple(label for label in labels if label)


def _matches_destructive_label(labels: Iterable[str]) -> bool:
    for label in labels:
        spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", label)
        normalized = re.sub(r"[\s_\-./]+", " ", spaced).strip().lower()
        if normalized in DESTRUCTIVE_LABELS:
            return True
        if any(" " in phrase and phrase in normalized for phrase in DESTRUCTIVE_LABELS):
            return True
        tokens = set(re.findall(r"[a-z0-9']+", normalized))
        if tokens & DESTRUCTIVE_LABELS:
            return True
    return False


def _close_was_saved(action: object) -> bool:
    """True only when the recording proves a save happened before the close."""
    for attribute in _SAVE_ATTRIBUTES:
        if _get(action, attribute) is True:
            return True
    seen = False
    for attribute in _UNSAVED_ATTRIBUTES:
        value = _get(action, attribute)
        if isinstance(value, bool):
            seen = True
            if value:
                return False
    # No recorded proof of a save means the close may discard user work.
    return seen


def _presses_delete(action: object) -> bool:
    for attribute in ("key_name", "key", "keys"):
        value = _text(_get(action, attribute, "")).lower()
        if not value:
            continue
        parts = value.split("+")
        if parts[-1] in {"delete", "del"}:
            return True
    return False


def classify_safety(action: object) -> SafetyClass:
    """Classify an action-like object without executing it.

    The action may be a recorded event, a ``RawDraftAction``, or a workflow
    step. Only metadata is read; a missing or unknown kind is destructive.
    """
    kind = _kind(action)
    button = _button(action)

    if kind in _CLOSE_KINDS:
        return SafetyClass.REVERSIBLE if _close_was_saved(action) else SafetyClass.DESTRUCTIVE
    if kind in _READ_ONLY_KINDS:
        return SafetyClass.READ_ONLY
    if kind in {"MOUSE_CLICK", "CLICK"} and button == "middle":
        return SafetyClass.READ_ONLY
    if kind in {"KEY_PRESS", "PRESS_KEYS"} and _presses_delete(action):
        return SafetyClass.DESTRUCTIVE
    if kind in _REVERSIBLE_KINDS:
        if _matches_destructive_label(_recorded_labels(action)):
            return SafetyClass.DESTRUCTIVE
        return SafetyClass.REVERSIBLE
    return SafetyClass.DESTRUCTIVE
