"""Read-only pick mode: inspect the control under the cursor without acting on it.

A person opens the repair panel, points at the control they meant, and presses
Ctrl+Alt+P. Once reads the cursor position, describes the element through UI
Automation, and returns the result to the controller. It never clicks, types,
scrolls, or changes focus, and it never touches a password field or Once's own
window.

The listener exists only while the panel is open. Like the kill switch, the
combination is matched key by key instead of through pynput's hotkey string
parser, so it also fires for layouts where P produces no character.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from recorder.models import UIElementInfo

#: pynput notation for the pick combination, kept for display and diagnostics.
PICK_HOTKEY = "<ctrl>+<alt>+p"
#: How the combination is shown to people.
PICK_LABEL = "Ctrl+Alt+P"
#: The non-modifier key of the combination.
PICK_KEY = "p"
#: Virtual-key code of the P key, used when no character is reported.
PICK_KEY_VK = 0x50

_CTRL_KEY_NAMES = frozenset({"ctrl", "ctrl_l", "ctrl_r"})
_ALT_KEY_NAMES = frozenset({"alt", "alt_l", "alt_r", "alt_gr"})

PROTECTED_FIELD_REFUSAL = "This is a password field. Once will not record it."
IDENTITY_REFUSAL = "Once cannot identify this control by name or id. Try a different control."
OWN_WINDOW_REFUSAL = "That is Once's own window. Point at the application you are automating."


@dataclass(frozen=True)
class PickedElement:
    """An identified control, described without changing it."""

    element: UIElementInfo
    window_title: str | None
    process_name: str | None
    x: int
    y: int


@dataclass(frozen=True)
class PickRefusal:
    """A plain-language reason why the pointed control cannot be used."""

    message: str


PickOutcome = PickedElement | PickRefusal


class PointProvider(Protocol):
    """Describe the element and window under a screen point."""

    def inspect_point(
        self, x: int, y: int
    ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]: ...


def canonical_key(key: object) -> str | None:
    """Map one key event to ``ctrl``, ``alt``, ``p``, or None when irrelevant."""
    name = getattr(key, "name", None)
    if isinstance(name, str):
        name = name.casefold()
        if name in _CTRL_KEY_NAMES:
            return "ctrl"
        if name in _ALT_KEY_NAMES:
            return "alt"
        return None
    char = getattr(key, "char", None)
    if isinstance(char, str) and char and char.casefold() == PICK_KEY:
        return PICK_KEY
    if getattr(key, "vk", None) == PICK_KEY_VK:
        return PICK_KEY
    return None


def is_pick_combo(pressed: set[str] | frozenset[str]) -> bool:
    """True when Ctrl, Alt and P are all held at once."""
    return {"ctrl", "alt", PICK_KEY}.issubset(pressed)


def _has_identity(element: UIElementInfo) -> bool:
    """True when the element has a name or id that can survive a layout change."""
    return bool((element.automation_id or "").strip() or (element.name or "").strip())


def _default_cursor_position() -> tuple[int, int]:
    from pynput import mouse

    return mouse.Controller().position


def _default_listener_factory(
    on_press: Callable[[object], None],
    on_release: Callable[[object], None],
) -> Any:
    from pynput import keyboard

    return keyboard.Listener(on_press=on_press, on_release=on_release)


class PickMode:
    """A panel-scoped global hotkey that inspects, but never acts on, a control."""

    def __init__(
        self,
        element_provider: PointProvider,
        *,
        cursor_position: Callable[[], tuple[int, int]] | None = None,
        listener_factory: Callable[[Callable[[object], None], Callable[[object], None]], Any]
        | None = None,
        on_pick: Callable[[PickOutcome], None] | None = None,
    ) -> None:
        self._element_provider = element_provider
        self._cursor_position = cursor_position or _default_cursor_position
        self._listener_factory = listener_factory or _default_listener_factory
        self._on_pick = on_pick
        self._pressed: set[str] = set()
        self._armed = True
        self._lock = threading.Lock()
        self._listener: Any = None

    @property
    def active(self) -> bool:
        """True only while the repair panel has registered the hotkey."""
        return self._listener is not None

    def start(self) -> None:
        """Register the hotkey. Call again after stop() to re-arm it."""
        self.stop()
        with self._lock:
            self._pressed.clear()
        listener = self._listener_factory(self._press, self._release)
        listener.start()
        self._listener = listener

    def stop(self) -> None:
        """Unregister the hotkey; no pick can arrive after this returns."""
        listener, self._listener = self._listener, None
        with self._lock:
            self._pressed.clear()
            self._armed = True
        if listener is not None:
            listener.stop()
            join = getattr(listener, "join", None)
            if callable(join):
                join(timeout=2)

    def _press(self, key: object) -> None:
        if self._listener is None:
            return
        token = canonical_key(key)
        if token is None:
            return
        with self._lock:
            self._pressed.add(token)
            fired = self._armed and is_pick_combo(self._pressed)
            if fired:
                # One action per deliberate press. A missed release must not
                # leave a later plain P armed as a pick.
                self._armed = False
                self._pressed.discard(PICK_KEY)
        if fired and self._on_pick is not None:
            self._on_pick(self.pick())

    def _release(self, key: object) -> None:
        if self._listener is None:
            return
        token = canonical_key(key)
        if token is None:
            return
        with self._lock:
            self._pressed.discard(token)
            if not any(name in self._pressed for name in ("ctrl", "alt")):
                # Re-arm only after the two modifier keys have been released;
                # a stuck modifier can never turn a later plain P into a pick.
                self._armed = True

    def pick(self) -> PickOutcome:
        """Describe the pointed control read-only, or explain why it is refused."""
        x, y = self._cursor_position()
        element, title, process, _executable, is_self = self._element_provider.inspect_point(x, y)
        if is_self:
            return PickRefusal(OWN_WINDOW_REFUSAL)
        if element is None:
            return PickRefusal(IDENTITY_REFUSAL)
        if element.is_password:
            return PickRefusal(PROTECTED_FIELD_REFUSAL)
        if not _has_identity(element):
            return PickRefusal(IDENTITY_REFUSAL)
        return PickedElement(element, title, process, x, y)
