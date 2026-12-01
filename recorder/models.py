"""Immutable models for local recordings."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

RECORDING_SCHEMA_VERSION = 2
"""Version this Once build writes, and the newest it can read."""


class MouseButton(StrEnum):
    """Mouse buttons the recorder can identify."""

    LEFT = "LEFT"
    RIGHT = "RIGHT"
    MIDDLE = "MIDDLE"


class ScrollDirection(StrEnum):
    """Directions a recorded scroll wheel movement can take."""

    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"


class RecordedEventKind(StrEnum):
    """Kinds of input observations retained by the recorder."""

    MOUSE_CLICK = "MOUSE_CLICK"
    SCROLL = "SCROLL"
    KEY_PRESS = "KEY_PRESS"
    TEXT_INPUT = "TEXT_INPUT"
    WINDOW_FOCUS = "WINDOW_FOCUS"
    WINDOW_OPEN = "WINDOW_OPEN"
    WINDOW_CLOSE = "WINDOW_CLOSE"
    WINDOW_TITLE_CHANGED = "WINDOW_TITLE_CHANGED"


@dataclass(frozen=True)
class UIElementInfo:
    """Non-secret metadata describing the observed UI element."""

    automation_id: str | None = None
    control_type: str | None = None
    name: str | None = None
    class_name: str | None = None
    is_password: bool = False


@dataclass(frozen=True)
class RecordedEvent:
    """One ordered observation from a recording session."""

    sequence: int
    timestamp_ns: int
    kind: RecordedEventKind
    window_title: str | None = None
    process_name: str | None = None
    executable_path: str | None = None
    executable_sha256: str | None = None
    executable_signer: str | None = None
    element: UIElementInfo | None = None
    x: int | None = None
    y: int | None = None
    key: str | None = None
    text: str | None = None
    screenshot_name: str | None = None
    button: MouseButton | None = None
    click_count: int = 1
    scroll_direction: ScrollDirection | None = None
    scroll_notches: int = 0
    modifiers: tuple[str, ...] = ()
    key_name: str | None = None


@dataclass(frozen=True)
class Recording:
    """A complete immutable recording event log.

    ``schema_version`` is 2 for files written by this version. Reading a file
    with a newer version is refused instead of being partially loaded.
    """

    recording_id: str
    started_at_ns: int
    events: tuple[RecordedEvent, ...]
    schema_version: int = RECORDING_SCHEMA_VERSION
