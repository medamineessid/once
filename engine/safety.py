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

import json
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

#: Recorded save actions that make a later close reversible. A save is evidence,
#: never an assumption: anything else still fails closed as DESTRUCTIVE.
SAVE_LABELS: frozenset[str] = frozenset(
    {
        "save",
        "save changes",
        "enregistrer",
    }
)

_CLICK_KINDS = frozenset(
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
        "INTERACT_PAGE_ELEMENT",
    }
)
_KEY_KINDS = frozenset({"KEY_PRESS", "PRESS_KEYS", "PRESS_SHORTCUT"})
_SAVE_AS_MARKERS = ("save as", "enregistrer sous")

#: Key names the workflow validator accepts for expanded key steps
#: (``engine.workflow.ALLOWED_KEY_NAMES``), mirrored here so classification
#: stays a stand-alone metadata read. A test pins the two lists together.
_NAMED_KEYS = frozenset(
    {
        "enter",
        "escape",
        "tab",
        "space",
        "backspace",
        "delete",
        "insert",
        "home",
        "end",
        "pageup",
        "pagedown",
        "arrowup",
        "arrowdown",
        "arrowleft",
        "arrowright",
        *(f"f{number}" for number in range(1, 13)),
    }
)
_ALLOWED_MODIFIERS = frozenset({"ctrl", "alt", "shift"})
#: Keys that delete text or selection; with any modifier they stay destructive.
_DESTRUCTIVE_KEYS = frozenset({"delete", "del", "backspace"})
#: System-level combinations the validator refuses outright; a raw recorded
#: action carrying one fails closed here too, before any validator sees it.
#: Stored in canonical form (modifiers sorted), as combinations are compared.
_REFUSED_KEY_COMBINATIONS = frozenset(
    {
        "alt+f4",
        "alt+tab",
        "alt+ctrl+delete",
        "ctrl+shift+escape",
    }
)

_READ_ONLY_KINDS = frozenset(
    {
        "REPORT",
        "FAIL",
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


def _json_target(action: object) -> dict[str, object] | None:
    """Return a step's target JSON object, or None when there is none."""
    target = _get(action, "target")
    if isinstance(target, dict):
        return target
    if not isinstance(target, str) or not target.strip():
        return None
    try:
        data = json.loads(target)
    except (json.JSONDecodeError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _target_labels(target: dict[str, object]) -> tuple[str, ...]:
    """Labels that identify the element a step will act on."""
    element = target.get("element")
    if not isinstance(element, dict):
        return ()
    return tuple(
        label
        for label in (
            _text(element.get("name", "")),
            _text(element.get("automation_id", "")),
            _text(element.get("class_name", "")),
        )
        if label
    )


def _descriptor_labels(action: object) -> tuple[str, ...]:
    """Element names recorded in a step descriptor's identity clues."""
    descriptor = _get(action, "descriptor")
    clues = _get(descriptor, "clues", ())
    labels: list[str] = []
    for clue in clues if isinstance(clues, (list, tuple)) else ():
        clue_kind = _get(clue, "kind", "")
        if _text(_get(clue_kind, "value", clue_kind)).upper() in {"NAME", "LABEL_TEXT"}:
            value = _text(_get(clue, "value", ""))
            if value:
                labels.append(value)
    return tuple(labels)


def _recorded_labels(action: object) -> tuple[str, ...]:
    """Every recorded label that may name what the action does.

    Structured identity is unioned: the step's ``target`` element, its
    descriptor name clues, and a recorded element. Any destructive evidence
    among them wins, so a delete target cannot hide behind a generic name or
    a benign-looking target. Free-text name/message/description labels are
    only a fallback when no structured identity exists, so a generated
    sentence cannot hide a delete target or invent one either.
    """
    structured: list[str] = []
    target = _json_target(action)
    if target is not None:
        structured.extend(_target_labels(target))
    structured.extend(_descriptor_labels(action))
    element = _get(action, "element")
    if element is not None:
        for attribute in ("name", "automation_id", "class_name"):
            structured.append(_text(_get(element, attribute, "")))
    structured = [label for label in structured if label]
    if structured:
        return tuple(structured)
    labels: list[str] = []
    for attribute in ("name", "label", "target_name", "control_name", "description", "message"):
        labels.append(_text(_get(action, attribute, "")))
    return tuple(label for label in labels if label)


def _has_malformed_target(action: object) -> bool:
    """True when a target string is present but is not a JSON object.

    A step whose target cannot be parsed has no trustworthy identity, so it
    must not be called reversible on the strength of its display name.
    """
    target = _get(action, "target")
    return isinstance(target, str) and bool(target.strip()) and _json_target(action) is None


def _normalize_label(label: str) -> str:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", label)
    return re.sub(r"[\s_\-./]+", " ", spaced).strip().lower()


def _matches_destructive_label(labels: Iterable[str]) -> bool:
    for label in labels:
        normalized = _normalize_label(label)
        if normalized in DESTRUCTIVE_LABELS:
            return True
        if any(" " in phrase and phrase in normalized for phrase in DESTRUCTIVE_LABELS):
            return True
        tokens = set(re.findall(r"[a-z0-9']+", normalized))
        if tokens & DESTRUCTIVE_LABELS:
            return True
    return False


def _close_was_saved(action: object, *, saved_before_close: bool = False) -> bool:
    """True only when the recording proves a save happened before the close.

    Explicit unsaved state always wins, then genuine recorded evidence, then a
    legacy boolean. No evidence means the close may discard user work.
    """
    unsaved_seen = False
    for attribute in _UNSAVED_ATTRIBUTES:
        value = _get(action, attribute)
        if isinstance(value, bool):
            if value:
                return False
            unsaved_seen = True
    if saved_before_close:
        return True
    for attribute in _SAVE_ATTRIBUTES:
        if _get(action, attribute) is True:
            return True
    return unsaved_seen


def _key_combinations(action: object) -> tuple[str, ...]:
    """Every key combination the action or its target actually records."""
    combinations: list[str] = []
    target = _json_target(action)
    if target is not None and isinstance(target.get("keys"), str):
        combinations.append(str(target["keys"]).strip().lower())
    raw_modifiers = _get(action, "modifiers", ()) or ()
    modifiers = tuple(
        name.casefold()
        for name in raw_modifiers
        if isinstance(name, str) and name.casefold() in {"ctrl", "alt", "shift"}
    )
    for attribute in ("key_name", "key", "keys", "shortcut"):
        value = _text(_get(action, attribute, ""))
        if not value:
            continue
        lowered = value.lower()
        if modifiers and "+" not in lowered:
            ordered = tuple(name for name in ("ctrl", "alt", "shift") if name in modifiers)
            lowered = "+".join((*ordered, lowered))
        combinations.append(lowered)
    return tuple(combination for combination in combinations if combination)


def _combination_is_blocked(combination: str, *, strict: bool) -> bool:
    """True when a key combination deletes, is refused system-wide, or is malformed.

    The grammar mirrors the workflow validator: at most three unique
    modifiers from ctrl/alt/shift, then one key that is either a single
    character or a named key. ``strict`` (PRESS_KEYS steps) also requires a
    single character to be alphanumeric, matching the validator exactly.
    """
    parts = [part.strip() for part in combination.split("+")]
    if not parts or any(not part for part in parts):
        return True
    modifiers, key = parts[:-1], parts[-1]
    if len(modifiers) > 3 or len(set(modifiers)) != len(modifiers):
        return True
    if any(modifier not in _ALLOWED_MODIFIERS for modifier in modifiers):
        return True
    canonical = "+".join([*sorted(modifiers), key])
    if canonical in _REFUSED_KEY_COMBINATIONS:
        return True
    if key in _DESTRUCTIVE_KEYS:
        return True
    if key in _NAMED_KEYS:
        return False
    return not (len(key) == 1 and (not strict or (key.isascii() and key.isalnum())))


def _has_blocking_key_combination(action: object, *, strict: bool) -> bool:
    """True when any recorded combination must not be treated as reversible."""
    return any(
        _combination_is_blocked(combination, strict=strict)
        for combination in _key_combinations(action)
    )


def is_save_action(action: object) -> bool:
    """True when the recording contains an explicit save of the current work.

    Only an observed Ctrl+S key action or a click on an exact save label counts.
    The provider supplies this evidence to a later close; nothing is inferred.
    """
    kind = _kind(action)
    if kind in _KEY_KINDS:
        for combination in _key_combinations(action):
            parts = combination.split("+")
            if parts and parts[-1] == "s" and tuple(sorted(parts[:-1])) == ("ctrl",):
                return True
        return False
    if kind in _CLICK_KINDS:
        labels = tuple(_normalize_label(label) for label in _recorded_labels(action))
        if any(marker in label for label in labels for marker in _SAVE_AS_MARKERS):
            # "Save As" opens a dialog; it is not proof the work was written.
            return False
        return any(label in SAVE_LABELS for label in labels)
    return False


def classify_safety(action: object, *, saved_before_close: bool = False) -> SafetyClass:
    """Classify an action-like object without executing it.

    The action may be a recorded event, a ``RawDraftAction``, or a workflow
    step. Only metadata is read; a missing or unknown kind is destructive.
    ``saved_before_close`` is genuine evidence supplied by the caller that a
    recorded save step preceded this close in the same workflow.
    """
    kind = _kind(action)
    button = _button(action)
    labels = _recorded_labels(action)

    if kind in _CLOSE_KINDS:
        return (
            SafetyClass.REVERSIBLE
            if _close_was_saved(action, saved_before_close=saved_before_close)
            else SafetyClass.DESTRUCTIVE
        )
    # A destructive label is checked before any read-only shortcut: a click on
    # a delete control is still a delete, whatever the click shape.
    if kind in _CLICK_KINDS and _matches_destructive_label(labels):
        return SafetyClass.DESTRUCTIVE
    if kind in _READ_ONLY_KINDS:
        return SafetyClass.READ_ONLY
    if kind in {"MOUSE_CLICK", "CLICK"} and button == "middle":
        return SafetyClass.READ_ONLY
    if kind in _KEY_KINDS and _has_blocking_key_combination(action, strict=kind == "PRESS_KEYS"):
        return SafetyClass.DESTRUCTIVE
    if kind in _REVERSIBLE_KINDS:
        if _has_malformed_target(action):
            # No trustworthy target identity; never call it reversible.
            return SafetyClass.DESTRUCTIVE
        if kind == "PRESS_KEYS" and not _key_combinations(action):
            # A step with no readable keys is malformed; never call it reversible.
            return SafetyClass.DESTRUCTIVE
        if _matches_destructive_label(labels):
            return SafetyClass.DESTRUCTIVE
        return SafetyClass.REVERSIBLE
    return SafetyClass.DESTRUCTIVE
