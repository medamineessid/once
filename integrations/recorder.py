"""Windows input, UI Automation, and screenshot adapters for the local recorder."""

from __future__ import annotations

import hashlib
import logging
import os
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from integrations.uia_targeting import uia_element_is_password
from recorder.models import (
    MouseButton,
    RecordedEvent,
    RecordedEventKind,
    ScrollDirection,
    UIElementInfo,
)

logger = logging.getLogger(__name__)


def _inspection_errors() -> tuple[type[BaseException], ...]:
    """Expected UI Automation failures, including COM errors once comtypes is loaded."""
    errors: list[type[BaseException]] = [
        ImportError,
        AttributeError,
        OSError,
        RuntimeError,
        ValueError,
        TypeError,
    ]
    comtypes = sys.modules.get("comtypes")
    com_error = getattr(comtypes, "COMError", None) if comtypes is not None else None
    if isinstance(com_error, type) and issubclass(com_error, BaseException):
        errors.append(com_error)
    return tuple(errors)


WindowLister = Callable[[], tuple[tuple[str, str, ...], ...]]


class _DefaultMonitor:
    """Sentinel: build the recorder's own window monitor."""


_OWN_MONITOR = _DefaultMonitor()

_MODIFIER_KEYS: dict[str, str] = {
    "Key.ctrl": "ctrl",
    "Key.ctrl_l": "ctrl",
    "Key.ctrl_r": "ctrl",
    "Key.alt": "alt",
    "Key.alt_l": "alt",
    "Key.alt_r": "alt",
    "Key.alt_gr": "alt",
    "Key.shift": "shift",
    "Key.shift_l": "shift",
    "Key.shift_r": "shift",
}
_MODIFIER_ORDER = ("ctrl", "alt", "shift")
_WINDOWS_KEYS = frozenset({"Key.cmd", "Key.cmd_l", "Key.cmd_r", "Key.win", "Key.lwin", "Key.rwin"})
_NAMED_KEYS: dict[str, str] = {
    **{
        "Key.enter": "enter",
        "Key.esc": "escape",
        "Key.tab": "tab",
        "Key.delete": "delete",
        "Key.insert": "insert",
        "Key.home": "home",
        "Key.end": "end",
        "Key.page_up": "pageup",
        "Key.pageup": "pageup",
        "Key.page_down": "pagedown",
        "Key.pagedown": "pagedown",
        "Key.up": "arrowup",
        "Key.down": "arrowdown",
        "Key.left": "arrowleft",
        "Key.right": "arrowright",
    },
    **{f"Key.f{index}": f"f{index}" for index in range(1, 13)},
}

_DOUBLE_CLICK_DISTANCE = 4
_SCROLL_UNIT = 120
_SCROLL_NOTCH_LIMIT = 10
_BUTTON_NAMES: dict[str, MouseButton] = {
    "left": MouseButton.LEFT,
    "right": MouseButton.RIGHT,
    "middle": MouseButton.MIDDLE,
}


def _mouse_button(button: object) -> MouseButton | None:
    """Map a pynput button to the recorded identity, or None when unsupported."""
    name = getattr(button, "name", None)
    if not isinstance(name, str):
        name = str(button).rsplit(".", maxsplit=1)[-1]
    return _BUTTON_NAMES.get(name.casefold())


def _scroll_amount(dx: int, dy: int) -> tuple[ScrollDirection, int]:
    """Convert raw wheel deltas to one direction and 1-10 notches."""
    if dy != 0 and abs(dy) >= abs(dx):
        direction = ScrollDirection.UP if dy > 0 else ScrollDirection.DOWN
        delta = dy
    else:
        direction = ScrollDirection.RIGHT if dx > 0 else ScrollDirection.LEFT
        delta = dx
    notches = max(1, round(abs(delta) / _SCROLL_UNIT))
    return direction, min(notches, _SCROLL_NOTCH_LIMIT)


@dataclass(frozen=True)
class _PendingClick:
    """A press waiting to learn whether a second press makes it a double-click."""

    x: int
    y: int
    button: MouseButton
    at: float
    element: UIElementInfo | None
    window_title: str | None
    process_name: str | None
    executable_path: str | None


class EventSink(Protocol):
    """Receive already-redacted recording observations."""

    def append(self, event: RecordedEvent) -> None:
        """Accept one event."""


class ElementProvider(Protocol):
    """Describe the currently focused UI element."""

    def current(self) -> UIElementInfo | None:
        """Return non-secret metadata for the current element."""


class UIAElementProvider:
    """Inspect Windows UI Automation elements and top-level windows without coordinates."""

    def __init__(self, own_pid: int | None = None) -> None:
        self._own_pid = os.getpid() if own_pid is None else own_pid

    def current(self) -> UIElementInfo | None:
        element, _title, _proc, _exe, is_self = self.inspect_focused()
        return None if is_self else element

    def inspect_point(
        self, x: int, y: int
    ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
        """Return (element, window_title, process_name, executable_path, is_self_process)."""
        if os.name != "nt":
            return None, None, None, None, False
        try:
            import ctypes

            from pywinauto import Desktop

            wrapper = Desktop(backend="uia").from_point(x, y)
            if wrapper is None:
                return None, None, None, None, False
            info = wrapper.element_info
            pid = getattr(info, "process_id", None)
            if isinstance(pid, int) and pid == self._own_pid:
                return None, None, None, None, True
            top = wrapper.top_level_parent()
            top_info = getattr(top, "element_info", info)
            top_pid = getattr(top_info, "process_id", pid)
            if isinstance(top_pid, int) and top_pid == self._own_pid:
                return None, None, None, None, True
            window_title = (getattr(top_info, "name", None) or "").strip() or None
            exe_path: str | None = None
            proc_name: str | None = None
            if isinstance(top_pid, int) and top_pid > 0:
                raw_exe = _win32_process_image_path(ctypes.windll.kernel32, top_pid)
                if raw_exe:
                    exe_path = raw_exe
                    proc_name = Path(raw_exe).name
            element = _to_element_info(info)
            return element, window_title, proc_name, exe_path, False
        except _inspection_errors() as error:
            logger.warning(
                "UI Automation point inspection failed (%s); recording without element metadata",
                error,
                exc_info=True,
            )
            return None, None, None, None, False

    def inspect_focused(
        self,
    ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
        """Inspect the foreground window and focused UI element."""
        if os.name != "nt":
            return None, None, None, None, False
        try:
            import ctypes

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            hwnd = user32.GetForegroundWindow()
            if not hwnd:
                return None, None, None, None, False
            pid_c = ctypes.c_ulong(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_c))
            pid = int(pid_c.value)
            if pid == self._own_pid:
                return None, None, None, None, True
            length = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, len(buf))
            window_title = buf.value.strip() or None
            raw_exe = _win32_process_image_path(kernel32, pid) if pid > 0 else ""
            exe_path = raw_exe or None
            proc_name = Path(raw_exe).name if raw_exe else None
            element: UIElementInfo | None = None
            try:
                from pywinauto.uia_defines import IUIA
                from pywinauto.uia_element_info import UIAElementInfo

                # UIAElementInfo() without an element describes the desktop root,
                # not the focused control. Ask UI Automation for the real one.
                focused_info = UIAElementInfo(IUIA().iuia.GetFocusedElement())
                if getattr(focused_info, "process_id", None) == pid:
                    element = _to_element_info(focused_info)
            except _inspection_errors() as error:
                logger.warning(
                    "Focused UI element inspection failed (%s); recording without element metadata",
                    error,
                    exc_info=True,
                )
                element = None
            return element, window_title, proc_name, exe_path, False
        except _inspection_errors() as error:
            logger.warning(
                "Foreground window inspection failed (%s); recording without window metadata",
                error,
                exc_info=True,
            )
            return None, None, None, None, False


def _to_element_info(info: object) -> UIElementInfo:
    auto_id = (getattr(info, "automation_id", None) or "").strip() or None
    ctrl_type = (getattr(info, "control_type", None) or "").strip() or None
    name = (getattr(info, "name", None) or "").strip() or None
    cls_name = (getattr(info, "class_name", None) or "").strip() or None
    is_pwd = uia_element_is_password(info) or (
        isinstance(name, str) and "password" in name.casefold()
    )
    return UIElementInfo(
        automation_id=auto_id,
        control_type=ctrl_type,
        name=name[:120] if name else None,
        class_name=cls_name,
        is_password=is_pwd,
    )


class PynputRecorder:
    """Capture mouse clicks, semantic UIA targets, text input, and shortcuts while active."""

    def __init__(
        self,
        sink: EventSink,
        *,
        element_provider: ElementProvider | None = None,
        keyboard_enabled: bool = False,
        window_monitor: WindowEventMonitor | _DefaultMonitor | None = _OWN_MONITOR,
        text_flush_seconds: float = 0.7,
        double_click_seconds: float = 0.5,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._sink = sink
        self._element_provider = element_provider
        self._keyboard_enabled = keyboard_enabled
        self._sequence = 0
        self._sequence_lock = threading.Lock()
        self._seen_executables: set[str] = set()
        self._modifiers_down: set[str] = set()
        self._windows_key_down = False
        self._clock = clock
        self._double_click_seconds = max(0.0, double_click_seconds)
        self._click_lock = threading.Lock()
        self._pending_click: _PendingClick | None = None
        self._click_timer: threading.Timer | None = None
        self._text_buffer: list[str] = []
        self._text_lock = threading.Lock()
        self._text_flush_seconds = max(0.01, text_flush_seconds)
        self._text_flush_timer: threading.Timer | None = None
        self._text_context: (
            tuple[UIElementInfo | None, str | None, str | None, str | None] | None
        ) = None
        self._mouse_listener = None
        self._keyboard_listener = None
        if window_monitor is _OWN_MONITOR:
            window_monitor = WindowEventMonitor(
                sink,
                sequence_source=self._next_sequence,
                seen_executables=self._seen_executables,
                foreground=_win32_foreground_window,
            )
        self._window_monitor = window_monitor

    # ------------------------------------------------------------ sequence

    def _next_sequence(self) -> int:
        """Assign one strictly increasing number across every capture thread."""
        with self._sequence_lock:
            self._sequence += 1
            return self._sequence

    def start(self) -> None:
        """Start global listeners; keyboard capture remains opt-in."""
        from pynput import keyboard, mouse

        self._seen_executables.clear()
        self._cancel_text_flush()
        self._discard_pending_click()
        with self._text_lock:
            self._text_buffer.clear()
            self._text_context = None
        self._modifiers_down.clear()
        self._windows_key_down = False
        if self._window_monitor is not None:
            self._window_monitor.start()
        self._mouse_listener = mouse.Listener(
            on_click=self._on_click,
            on_scroll=self._on_scroll,
        )
        self._mouse_listener.start()
        if self._keyboard_enabled:
            self._keyboard_listener = keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release,
            )
            self._keyboard_listener.start()

    def stop(self) -> None:
        """Stop listeners, then emit what they captured before returning."""
        self._cancel_text_flush()
        if self._window_monitor is not None:
            self._window_monitor.stop()
        for listener in (self._mouse_listener, self._keyboard_listener):
            if listener is not None:
                listener.stop()
                listener.join(timeout=2)
        # Flushing after the join captures a click that arrived as Stop was
        # pressed; nothing can arrive afterwards to be silently discarded.
        self._flush_pending_click()
        self._flush_text_buffer()
        self._mouse_listener = None
        self._keyboard_listener = None

    def _on_click(self, x: int, y: int, button: object, pressed: bool, *_args: object) -> None:
        """Record a press; a nearby second press in the window becomes one double-click."""
        if not pressed:
            return
        mouse_button = _mouse_button(button)
        if mouse_button is None:
            logger.debug("Ignoring unsupported mouse button %r", button)
            return
        self._flush_text_buffer()
        element, win_title, proc_name, exe_path, is_self = self._inspect_point(x, y)
        if is_self:
            return
        if element is not None and element.is_password:
            # The previous click was on a normal control: keep it. Only this
            # password click is discarded, together with any typed text.
            self._flush_pending_click()
            with self._text_lock:
                self._text_buffer.clear()
                self._text_context = None
            return
        now = self._clock()
        to_emit: list[tuple[_PendingClick, int]] = []
        with self._click_lock:
            pending = self._pending_click
            if pending is not None and self._is_double_click(
                pending, x, y, mouse_button, now, win_title, proc_name, exe_path
            ):
                self._cancel_click_flush_locked()
                self._pending_click = None
                to_emit.append((pending, 2))
            else:
                if pending is not None:
                    self._cancel_click_flush_locked()
                    self._pending_click = None
                    to_emit.append((pending, 1))
                self._pending_click = _PendingClick(
                    x=x,
                    y=y,
                    button=mouse_button,
                    at=now,
                    element=element,
                    window_title=win_title,
                    process_name=proc_name,
                    executable_path=exe_path,
                )
                immediate = self._schedule_click_flush_locked()
                if immediate is not None:
                    to_emit.append((immediate, 1))
        # Sink calls take the recording service lock. Never make them while
        # holding the click lock, or Stop can deadlock the two locks together.
        for pending_click, click_count in to_emit:
            self._emit_click(pending_click, click_count=click_count)

    def _on_scroll(self, x: int, y: int, dx: int, dy: int, *_args: object) -> None:
        """Record one wheel movement as a direction and 1-10 notches."""
        if not dx and not dy:
            return
        self._flush_text_buffer()
        self._flush_pending_click()
        direction, notches = _scroll_amount(dx, dy)
        element, win_title, proc_name, exe_path, is_self = self._inspect_point(x, y)
        if is_self:
            return
        if element is not None and element.is_password:
            return
        # Wheel input can be delivered to a window that is not focused, so a
        # scroll is never evidence that the application was launched here.
        self._append(
            RecordedEventKind.SCROLL,
            x=x,
            y=y,
            element=element,
            window_title=win_title,
            process_name=proc_name,
            executable_path=exe_path,
            scroll_direction=direction,
            scroll_notches=notches,
        )

    def _inspect_point(
        self, x: int, y: int
    ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
        """Describe the element under a point, or the focused one without UIA."""
        inspector = getattr(self._element_provider, "inspect_point", None)
        if callable(inspector):
            return inspector(x, y)
        return self._current_element(), None, None, None, False

    def _is_double_click(
        self,
        pending: _PendingClick,
        x: int,
        y: int,
        button: MouseButton,
        now: float,
        window_title: str | None,
        process_name: str | None,
        executable_path: str | None,
    ) -> bool:
        """Decide whether a press is the second half of a double-click."""
        if pending.button is not button:
            return False
        if abs(pending.x - x) > _DOUBLE_CLICK_DISTANCE:
            return False
        if abs(pending.y - y) > _DOUBLE_CLICK_DISTANCE:
            return False
        identity = (pending.window_title, pending.process_name, pending.executable_path) != (
            window_title,
            process_name,
            executable_path,
        )
        if identity:
            return False
        return now - pending.at <= self._double_click_seconds

    def _emit_click(self, pending: _PendingClick, *, click_count: int) -> None:
        """Emit one click event; callers must not hold the click lock."""
        self._ensure_window_opened(
            pending.window_title, pending.process_name, pending.executable_path
        )
        self._append(
            RecordedEventKind.MOUSE_CLICK,
            x=pending.x,
            y=pending.y,
            element=pending.element,
            window_title=pending.window_title,
            process_name=pending.process_name,
            executable_path=pending.executable_path,
            button=pending.button,
            click_count=click_count,
        )

    def _schedule_click_flush_locked(self) -> _PendingClick | None:
        """Schedule a lone press's emission; caller holds the click lock.

        Returns a pending click that the caller must emit after releasing the
        lock, or None when the timer will flush it later.
        """
        self._cancel_click_flush_locked()
        if self._double_click_seconds <= 0:
            pending, self._pending_click = self._pending_click, None
            return pending
        timer = threading.Timer(self._double_click_seconds, self._flush_pending_click)
        timer.daemon = True
        self._click_timer = timer
        timer.start()
        return None

    def _cancel_click_flush_locked(self) -> None:
        timer, self._click_timer = self._click_timer, None
        if timer is not None:
            timer.cancel()

    def _flush_pending_click(self) -> None:
        """Emit a buffered press as a single click, if one is waiting."""
        with self._click_lock:
            pending, self._pending_click = self._pending_click, None
            self._cancel_click_flush_locked()
        if pending is not None:
            self._emit_click(pending, click_count=1)

    def _discard_pending_click(self) -> None:
        """Forget a buffered press without recording it."""
        with self._click_lock:
            self._cancel_click_flush_locked()
            self._pending_click = None

    def _on_release(self, key: object, *_args: object) -> None:
        key_str = str(key)
        modifier = _MODIFIER_KEYS.get(key_str)
        if modifier is not None:
            self._modifiers_down.discard(modifier)
            return
        if key_str in _WINDOWS_KEYS:
            self._windows_key_down = False

    def _on_press(self, key: object, *_args: object) -> None:
        key_str = str(key)
        modifier = _MODIFIER_KEYS.get(key_str)
        if modifier is not None:
            self._modifiers_down.add(modifier)
            return
        if key_str in _WINDOWS_KEYS:
            self._windows_key_down = True
            self._flush_text_buffer()
            logger.warning("Windows key was pressed; Once does not record or replay it.")
            return
        if self._windows_key_down:
            self._flush_text_buffer()
            logger.warning("Windows-key combination was ignored; Once cannot replay it.")
            return

        focused_inspector = getattr(self._element_provider, "inspect_focused", None)
        if callable(focused_inspector):
            element, win_title, proc_name, exe_path, is_self = focused_inspector()
            if is_self:
                return
        else:
            element = self._current_element()
            win_title, proc_name, exe_path = None, None, None
        # A click captured just before this key must stay before the key in the
        # event log, including when the default double-click window is active.
        self._flush_pending_click()
        if element is not None and element.is_password:
            with self._text_lock:
                self._text_buffer.clear()
                self._text_context = None
            return
        if not callable(focused_inspector):
            self._append(RecordedEventKind.KEY_PRESS, key=None, element=element)
            return

        named = _NAMED_KEYS.get(key_str)
        combo_key = self._combo_key(key, key_str)
        modifiers = tuple(name for name in _MODIFIER_ORDER if name in self._modifiers_down)
        is_combo = bool(modifiers) and modifiers != ("shift",) and combo_key is not None
        if is_combo or named is not None:
            self._flush_text_buffer()
            self._ensure_window_opened(win_title, proc_name, exe_path)
            self._append(
                RecordedEventKind.KEY_PRESS,
                key=combo_key if is_combo else None,
                key_name=None if is_combo else named,
                # Shift alone changes letter case, but it is a real modifier on
                # a named key (Shift+Tab, Shift+F5) and must not be discarded.
                modifiers=modifiers,
                element=element,
                window_title=win_title,
                process_name=proc_name,
                executable_path=exe_path,
            )
            return

        char = self._extract_printable_char(key, key_str)
        if char is not None:
            with self._text_lock:
                if not self._text_buffer:
                    self._text_context = (element, win_title, proc_name, exe_path)
                self._text_buffer.append(char)
            self._schedule_text_flush()

    def _combo_key(self, key: object, key_str: str) -> str | None:
        """Return the letter, digit, or named key a modifier combination acts on."""
        named = _NAMED_KEYS.get(key_str)
        if named is not None:
            return named
        char = getattr(key, "char", None)
        if not isinstance(char, str) or len(char) != 1:
            return None
        code = ord(char)
        if 1 <= code <= 26:
            # Ctrl+letter in pynput can arrive as control code \x01..\x1a.
            char = chr(code + 96)
        elif code < 32:
            return None
        if char.isascii() and (char.isalpha() or char.isdigit()):
            return char.casefold()
        return None

    def _extract_printable_char(self, key: object, key_str: str) -> str | None:
        if "ctrl" in self._modifiers_down or "alt" in self._modifiers_down:
            return None
        if key_str == "Key.space":
            return " "
        if key_str == "Key.backspace":
            with self._text_lock:
                if self._text_buffer:
                    self._text_buffer.pop()
            return None
        char = getattr(key, "char", None)
        if isinstance(char, str) and len(char) == 1 and ord(char) >= 32:
            return char
        return None

    def _schedule_text_flush(self) -> None:
        """Flush typed text after a short idle period, not only at stop.

        Users routinely type and then close the window. Waiting until stop()
        made the text event arrive after the close event, so the draft could no
        longer turn it into a typed step in the right place.
        """
        self._cancel_text_flush()
        timer = threading.Timer(self._text_flush_seconds, self._flush_text_buffer)
        timer.daemon = True
        self._text_flush_timer = timer
        timer.start()

    def _cancel_text_flush(self) -> None:
        timer, self._text_flush_timer = self._text_flush_timer, None
        if timer is not None:
            timer.cancel()

    def _flush_text_buffer(self) -> None:
        self._cancel_text_flush()
        with self._text_lock:
            if not self._text_buffer:
                return
            text = "".join(self._text_buffer)
            context = self._text_context
            self._text_buffer.clear()
            self._text_context = None
        if not text:
            return
        element, win_title, proc_name, exe_path = context or (None, None, None, None)
        if element is not None and element.is_password:
            return
        self._ensure_window_opened(win_title, proc_name, exe_path)
        self._append(
            RecordedEventKind.TEXT_INPUT,
            element=element,
            text=text[:500],
            window_title=win_title,
            process_name=proc_name,
            executable_path=exe_path,
        )

    def _ensure_window_opened(
        self,
        window_title: str | None,
        process_name: str | None,
        executable_path: str | None,
    ) -> None:
        """Emit WINDOW_OPEN once when the user acts inside an already-open app window."""
        if not executable_path or not window_title:
            return
        norm = os.path.normcase(executable_path)
        if Path(norm).stem.lower() == "explorer":
            return
        with self._sequence_lock:
            if norm in self._seen_executables:
                return
            self._seen_executables.add(norm)
            seq = self._sequence + 1
            self._sequence = seq
        sha256 = _file_sha256(executable_path)
        self._sink.append(
            RecordedEvent(
                sequence=seq,
                timestamp_ns=time.time_ns(),
                kind=RecordedEventKind.WINDOW_OPEN,
                window_title=window_title,
                process_name=process_name or Path(executable_path).name,
                executable_path=executable_path,
                executable_sha256=sha256,
            )
        )

    def _current_element(self) -> UIElementInfo | None:
        return self._element_provider.current() if self._element_provider else None

    def _append(
        self,
        kind: RecordedEventKind,
        *,
        x: int | None = None,
        y: int | None = None,
        key: str | None = None,
        text: str | None = None,
        element: UIElementInfo | None = None,
        window_title: str | None = None,
        process_name: str | None = None,
        executable_path: str | None = None,
        button: MouseButton | None = None,
        click_count: int = 1,
        scroll_direction: ScrollDirection | None = None,
        scroll_notches: int = 0,
        modifiers: tuple[str, ...] = (),
        key_name: str | None = None,
    ) -> None:
        self._sink.append(
            RecordedEvent(
                sequence=self._next_sequence(),
                timestamp_ns=time.time_ns(),
                kind=kind,
                window_title=window_title,
                process_name=process_name,
                executable_path=executable_path,
                element=element,
                x=x,
                y=y,
                key=key,
                text=text,
                button=button,
                click_count=click_count,
                scroll_direction=scroll_direction,
                scroll_notches=scroll_notches,
                modifiers=modifiers,
                key_name=key_name,
            )
        )


class MSSScreenshotProvider:
    """Capture one monitor frame to an explicitly supplied recording path."""

    def capture(self, path: Path, monitor: int = 1) -> None:
        """Write a PNG keyframe using MSS."""
        from mss import MSS

        path.parent.mkdir(parents=True, exist_ok=True)
        with MSS() as capture:
            capture.shot(mon=monitor, output=str(path))


ForegroundWindow = Callable[[], tuple[str, str, bool] | None]


def _win32_foreground_window() -> tuple[str, str, bool] | None:
    """Return (process name, title, is_once) for the foreground window."""
    if os.name != "nt":
        return None
    import ctypes

    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    process_id = ctypes.c_ulong(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, len(buffer))
    title = buffer.value.strip()
    if not title:
        return None
    path = _win32_process_image_path(ctypes.windll.kernel32, process_id.value) or ""
    return Path(path).name or "", title, process_id.value == os.getpid()


class WindowEventMonitor:
    """Emit WINDOW_OPEN/WINDOW_CLOSE/WINDOW_FOCUS observations.

    The first snapshot is a silent baseline, so only windows that open or close
    while the recording is active produce events. Identity is the pair
    (process name, window title): enough to detect launch and close without
    recording handles, positions, or window contents.
    """

    def __init__(
        self,
        sink: EventSink,
        *,
        sequence_source: Callable[[], int] | None = None,
        window_lister: WindowLister | None = None,
        interval_seconds: float = 0.25,
        sleep: Callable[[float], None] = time.sleep,
        seen_executables: set[str] | None = None,
        foreground: ForegroundWindow | None = None,
    ) -> None:
        self._sink = sink
        self._sequence_source = sequence_source or self._local_sequence
        self._window_lister = window_lister or _win32_windows
        # Focus capture is opt-in. The recorder enables it explicitly; tests and
        # other monitors that only care about open/close must not receive real
        # foreground observations from an injected window lister.
        self._foreground = foreground
        self._interval = interval_seconds
        self._sleep = sleep
        self._seen_executables = seen_executables if seen_executables is not None else set()
        self._last_focus: tuple[str, str] | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._known: dict[tuple[Any, ...], tuple[Any, ...]] = {}
        self._counter = 0

    @staticmethod
    def _window_key(window: tuple[Any, ...]) -> tuple[Any, ...]:
        """Compute stable identity: (process_name, hwnd) if hwnd is present, else fallback."""
        if len(window) >= 4 and isinstance(window[3], int):
            return (window[0], window[3])
        if len(window) == 3 and isinstance(window[2], int):
            return (window[0], window[2])
        if len(window) >= 3 and isinstance(window[2], str):
            return (window[0], window[1], window[2])
        return (window[0], window[1])

    def start(self) -> None:
        """Take the baseline snapshot, then start the bounded polling thread."""
        if self._thread is not None:
            raise RuntimeError("The window monitor is already active.")
        self._stop.clear()
        self._counter = 0
        self._known = {self._window_key(w): w for w in self._safe_current()}
        observed = self._safe_foreground()
        self._last_focus = (
            (observed[0], observed[1]) if observed is not None and not observed[2] else None
        )
        self._thread = threading.Thread(target=self._loop, daemon=True, name="once-window-monitor")
        self._thread.start()

    def stop(self) -> None:
        """Stop polling and wait for the monitor thread to finish."""
        self._stop.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout=5)
        self._thread = None

    def current(self) -> tuple[tuple[Any, ...], ...]:
        """Return the last silent-baseline window set for tests and diagnostics."""
        return tuple(sorted(self._known.values(), key=lambda w: (str(w[0]), str(w[1]))))

    def _local_sequence(self) -> int:
        self._counter += 1
        return self._counter

    def _safe_current(self) -> tuple[tuple[Any, ...], ...]:
        try:
            windows = self._window_lister()
        except OSError:
            return ()
        return windows if isinstance(windows, tuple) else tuple(windows)

    def _loop(self) -> None:
        while not self._stop.is_set():
            current_windows = self._safe_current()
            current_by_id = {self._window_key(w): w for w in current_windows}
            for key in sorted(current_by_id.keys() - self._known.keys(), key=lambda k: str(k)):
                self._emit(RecordedEventKind.WINDOW_OPEN, current_by_id[key])
            for key in sorted(self._known.keys() - current_by_id.keys(), key=lambda k: str(k)):
                self._emit(RecordedEventKind.WINDOW_CLOSE, self._known[key])
            for key in sorted(current_by_id.keys() & self._known.keys(), key=lambda k: str(k)):
                old_window = self._known[key]
                new_window = current_by_id[key]
                if old_window[1] != new_window[1]:
                    self._emit(RecordedEventKind.WINDOW_TITLE_CHANGED, new_window)
            self._known = current_by_id
            self._update_focus()
            self._sleep(self._interval)

    def _safe_foreground(self) -> tuple[str, str, bool] | None:
        if self._foreground is None:
            return None
        try:
            observed = self._foreground()
        except _inspection_errors():
            return None
        if not isinstance(observed, tuple) or len(observed) != 3:
            return None
        process_name, title, is_self = observed
        if not isinstance(process_name, str) or not isinstance(title, str) or not title:
            return None
        return process_name, title, bool(is_self)

    def _update_focus(self) -> None:
        """Emit WINDOW_FOCUS only when the foreground window actually changes."""
        observed = self._safe_foreground()
        if observed is None or observed[2]:
            self._last_focus = None
            return
        identity = (observed[0], observed[1])
        if identity == self._last_focus:
            return
        self._last_focus = identity
        self._sink.append(
            RecordedEvent(
                sequence=self._sequence_source(),
                timestamp_ns=time.time_ns(),
                kind=RecordedEventKind.WINDOW_FOCUS,
                window_title=observed[1],
                process_name=observed[0],
            )
        )

    def _emit(self, kind: RecordedEventKind, window: tuple[Any, ...]) -> None:
        process_name = window[0]
        title = window[1]
        executable_path = window[2] if len(window) > 2 and isinstance(window[2], str) else None
        executable_sha256: str | None = None
        executable_signer: str | None = None
        if executable_path:
            if kind is RecordedEventKind.WINDOW_OPEN:
                self._seen_executables.add(os.path.normcase(executable_path))
            executable_sha256 = _file_sha256(executable_path)
        self._sink.append(
            RecordedEvent(
                sequence=self._sequence_source(),
                timestamp_ns=time.time_ns(),
                kind=kind,
                window_title=title,
                process_name=process_name,
                executable_path=executable_path,
                executable_sha256=executable_sha256,
                executable_signer=executable_signer,
            )
        )


def _file_sha256(path: str) -> str | None:
    """Hash one file's bytes; unreadable files, blocked files, and the
    sentinel value returned when transiently unreadable are recorded as
    unknown so the identity stays hash-based rather than name-based."""
    try:
        digest = hashlib.sha256()
        with Path(path).open("rb") as handle:
            for block in iter(lambda: handle.read(32768), b""):
                digest.update(block)
    except OSError:
        return _UNKNOWN_SHA256
    return digest.hexdigest()


_UNKNOWN_SHA256 = "0" * 64


def _win32_windows() -> tuple[tuple[str, str, str, int], ...]:
    """Enumerate visible top-level windows as (process name, title, exe path, hwnd)."""
    if os.name != "nt":
        raise OSError("Window capture is available only on Windows.")
    import ctypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    results: list[tuple[str, str, str, int]] = []
    enum_process = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def on_window(hwnd: int, _lparam: object) -> bool:
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
            buffer = ctypes.create_unicode_buffer(user32.GetWindowTextLengthW(hwnd) + 1)
            user32.GetWindowTextW(hwnd, buffer, len(buffer))
            exstyle = user32.GetWindowLongPtrW(hwnd, -20)  # GWL_EXSTYLE
            if not exstyle & 0x80:  # WS_EX_TOOLWINDOW windows are chrome, not tasks
                process_id = ctypes.c_ulong(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
                image_path = _win32_process_image_path(kernel32, process_id.value)
                if image_path:
                    results.append((Path(image_path).name, buffer.value, image_path, hwnd))
        return True

    user32.EnumWindows(enum_process(on_window), 0)
    return tuple(results)


def _win32_process_image_path(kernel32: object, process_id: int) -> str:
    import ctypes

    handle = kernel32.OpenProcess(0x1000, False, process_id)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        size = ctypes.c_ulong(512)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return ""
        return buffer.value
    finally:
        kernel32.CloseHandle(handle)
