"""The Windows desktop interaction provider behind the approved workflow engine.

Every action is identity-based, bounded, and fail-closed: a target that cannot
be uniquely resolved, a control that cannot support the requested interaction,
or a launch that cannot be validated produces a structured failure result. The
provider never shells out, never injects keyboard input into untargeted
windows, and never waits or retries without the step's timeout.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Any

from engine.errors import ExecutionError
from engine.workflow import (
    MAX_SCROLL_NOTCHES,
    MIN_SCROLL_NOTCHES,
    REFUSED_KEY_COMBINATIONS,
    ApplicationApprovals,
    ApprovedApplication,
    StepResult,
    StepStatus,
)
from integrations.uia_targeting import element_matches, uia_element_is_password, window_matches

SHORTCUT_CODES: dict[str, str] = {
    "ctrl+s": "^s",
    "ctrl+a": "^a",
    "ctrl+c": "^c",
    "ctrl+v": "^v",
    "ctrl+x": "^x",
    "ctrl+z": "^z",
    "ctrl+y": "^y",
    "enter": "{ENTER}",
    "escape": "{ESC}",
    "tab": "{TAB}",
}

#: pywinauto ``type_keys`` spelling for every base key the step validator allows.
KEY_CODES: dict[str, str] = {
    "enter": "{ENTER}",
    "escape": "{ESC}",
    "tab": "{TAB}",
    "space": "{SPACE}",
    "backspace": "{BACKSPACE}",
    "delete": "{DELETE}",
    "insert": "{INSERT}",
    "home": "{HOME}",
    "end": "{END}",
    "pageup": "{PGUP}",
    "pagedown": "{PGDN}",
    "arrowup": "{UP}",
    "arrowdown": "{DOWN}",
    "arrowleft": "{LEFT}",
    "arrowright": "{RIGHT}",
    **{f"f{number}": f"{{F{number}}}" for number in range(1, 13)},
}


def _canonical_key_combination(keys: str) -> str:
    """Sort modifiers so a reordered refused combination cannot slip through."""
    parts = keys.split("+")
    return "+".join([*sorted(parts[:-1]), parts[-1]])


_REFUSED_KEY_COMBINATIONS = frozenset(
    _canonical_key_combination(combination) for combination in REFUSED_KEY_COMBINATIONS
)


def _key_sequence(keys: str) -> str | None:
    """Translate a validated ``PRESS_KEYS`` combination into pywinauto codes.

    Returns ``None`` for anything the step grammar would refuse, so a direct
    provider call cannot send an operating-system shortcut the engine would
    have rejected.
    """
    parts = keys.split("+")
    if not 1 <= len(parts) <= 4:
        return None
    base = parts[-1]
    modifiers = parts[:-1]
    if any(modifier not in {"ctrl", "alt", "shift"} for modifier in modifiers):
        return None
    if len(set(modifiers)) != len(modifiers):
        return None
    if _canonical_key_combination(keys) in _REFUSED_KEY_COMBINATIONS:
        return None
    token = KEY_CODES.get(base)
    if token is None:
        if not (len(base) == 1 and base.isascii() and base.isalnum()):
            return None
        token = base
    prefix = ""
    if "ctrl" in modifiers:
        prefix += "^"
    if "alt" in modifiers:
        prefix += "%"
    if "shift" in modifiers:
        prefix += "+"
    return prefix + token


POLL_INTERVAL_SECONDS = 0.25
#: Bound on how long a focus/keys target may take to appear.
WINDOW_MATCH_TIMEOUT_SECONDS = 5.0
#: Bound on how long one close step may wait for a window to appear or go.
CLOSE_TIMEOUT_SECONDS = 10.0
#: Bounded wait for a control to publish the value it just accepted.
READBACK_TIMEOUT_SECONDS = 1.0
MAX_ARGUMENTS = 16

GW_OWNER = 4
STILL_ACTIVE = 259
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def _file_sha256(path: Path) -> str:
    """Content hash that proves the executable on disk is the one approved."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1_048_576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _executable_key(executable: Path) -> str:
    """Case-insensitive identity of one executable path, as Windows sees it."""
    return os.path.normcase(str(Path(executable).absolute()))


def _handle_of(wrapper: Any) -> int:
    """The Win32 handle of a top-level wrapper, or 0 when it has none."""
    handle = getattr(getattr(wrapper, "element_info", None), "handle", None)
    return handle if isinstance(handle, int) else 0


def _window_token(wrapper: Any) -> int:
    """Stable per-window token used to distinguish new windows from pre-existing ones."""
    handle = _handle_of(wrapper)
    return handle if handle else id(wrapper)


def _windows_api() -> Any:
    if sys.platform != "win32":
        raise ExecutionError("Reading Windows window state is only supported on Windows.")
    import ctypes

    return ctypes.windll.user32


def _default_is_visible(wrapper: Any) -> bool:
    """IsWindowVisible: hidden helper windows never count as the application."""
    handle = _handle_of(wrapper)
    return bool(handle) and bool(_windows_api().IsWindowVisible(handle))


def _default_has_owner(wrapper: Any) -> bool:
    """Owned windows are popups of another window, not top-level application windows."""
    handle = _handle_of(wrapper)
    return bool(handle) and bool(_windows_api().GetWindow(handle, GW_OWNER))


def _default_process_alive(pid: int) -> bool:
    """True while the process exists; a handle-less pid counts as gone."""
    if sys.platform != "win32":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
    import ctypes

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        return code.value == STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def _default_process_image(pid: int) -> str | None:
    """Full image path of a process, or None when it cannot be read."""
    if sys.platform != "win32":
        return None
    import ctypes

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        size = ctypes.c_ulong(1024)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        return buffer.value or None
    finally:
        kernel32.CloseHandle(handle)


def process_image_name(pid: int) -> str | None:
    """File name of one process image, or None when it cannot be read."""
    image = _default_process_image(pid)
    if not image:
        return None
    return PureWindowsPath(image).name or None


def _element_label(element: object) -> str | None:
    """How a person refers to the control a step was looking for.

    "the 'Save' button" reads like a sentence; "Button automation_id=Save"
    does not, and the label is the only part a non-technical user recognises.
    """
    if not isinstance(element, dict):
        return None
    name = element.get("name") or element.get("automation_id")
    if not isinstance(name, str) or not name.strip():
        return None
    kind = element.get("control_type")
    kind_text = kind.replace("_", " ").strip().lower() if isinstance(kind, str) else "control"
    return f"the '{name.strip()}' {kind_text or 'control'}"


def _window_label(window: object) -> str | None:
    """The window's own title when the step named one."""
    if not isinstance(window, dict):
        return None
    title = window.get("title")
    return title.strip() if isinstance(title, str) and title.strip() else None


def _same_top_level_window(candidate: Any, resolved: Any) -> bool:
    """True when both wrappers describe the same title, class and process."""
    resolved_info = getattr(resolved, "element_info", None)
    if resolved_info is None or getattr(candidate, "element_info", None) is None:
        return False
    identity = {
        "title": getattr(resolved_info, "name", None),
        "class_name": getattr(resolved_info, "class_name", None),
        "process_id": getattr(resolved_info, "process_id", None),
    }
    # A window with no readable title cannot be verified, so it is not clicked.
    if not isinstance(identity["title"], str) or not identity["title"]:
        return False
    return window_matches(candidate, identity)


def _load_parsed(target_json: str, what: str) -> dict:
    try:
        parsed = json.loads(target_json)
    except json.JSONDecodeError as error:
        raise ExecutionError(f"The {what} target is not valid JSON.") from error
    if not isinstance(parsed, dict):
        raise ExecutionError(f"The {what} target must be a JSON object.")
    return parsed


@dataclass(frozen=True)
class PointerInput:
    """Pointer actions, plus the window check that guards a coordinate click.

    All fields are optional so a caller can replace one action in a test and
    keep the real provider for the others.
    """

    click: Callable[[int, int], None] | None = None
    double_click: Callable[[int, int], None] | None = None
    right_click: Callable[[int, int], None] | None = None
    scroll: Callable[[int, int, int], None] | None = None
    window_at_point: Callable[[int, int], Any | None] | None = None


class PywinautoDesktopActions:
    """Real Windows actions via pywinauto UI Automation (pattern based)."""

    def __init__(
        self,
        desktop_factory: Callable[[], Any] | None = None,
        approvals: ApplicationApprovals | None = None,
        popen: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        poll_interval: float = POLL_INTERVAL_SECONDS,
        is_visible: Callable[[Any], bool] | None = None,
        has_owner: Callable[[Any], bool] | None = None,
        process_alive: Callable[[int], bool] | None = None,
        process_image: Callable[[int], str | None] | None = None,
        pointer: PointerInput | None = None,
    ) -> None:
        self._desktop_factory = desktop_factory or self._default_desktop
        #: Approved applications, injected by the caller (storage-backed).
        self._approvals = approvals
        self._popen = popen or self._default_popen
        self._sleep = sleep
        self._clock = clock
        self._poll_interval = poll_interval
        self._is_visible = is_visible or _default_is_visible
        self._has_owner = has_owner or _default_has_owner
        self._process_alive = process_alive or _default_process_alive
        self._process_image = process_image or _default_process_image
        pointer = pointer or PointerInput()
        self._mouse_click = pointer.click or self._default_mouse_click
        self._window_at_point = pointer.window_at_point or self._default_window_at_point
        self._mouse_double_click = pointer.double_click or self._default_mouse_double_click
        self._mouse_right_click = pointer.right_click or self._default_mouse_right_click
        self._mouse_scroll = pointer.scroll or self._default_mouse_scroll
        #: executable path -> (pid, close_supported) of exactly what this run launched.
        self._launched: dict[str, tuple[int, bool]] = {}
        #: window tokens that already existed before each launch, so close never
        #: touches a user's pre-existing document (Notepad hosts many windows in
        #: one process on Windows 11). None means the snapshot failed.
        self._prelaunch_handles: dict[str, frozenset[int] | None] = {}

    # ------------------------------------------------------------ dispatch

    @staticmethod
    def _default_desktop() -> Any:
        from pywinauto import Desktop

        return Desktop(backend="uia")

    @staticmethod
    def _default_mouse_click(x: int, y: int) -> None:
        from pywinauto import mouse

        mouse.click(coords=(x, y))

    @staticmethod
    def _default_window_at_point(x: int, y: int) -> Any | None:
        """The top-level window under a screen point, or None when unreadable.

        This is what makes a centre click safe: a coordinate is only clicked
        when the window under it is the window the target was resolved in. A
        modal dialog or another application covering that point returns a
        different window, and the click is refused.
        """
        from pywinauto import Desktop

        try:
            wrapper = Desktop(backend="uia").from_point(x, y)
            if wrapper is None:
                return None
            return wrapper.top_level_parent()
        except (AttributeError, OSError, RuntimeError, ValueError):
            return None

    @staticmethod
    def _default_mouse_double_click(x: int, y: int) -> None:
        from pywinauto import mouse

        mouse.double_click(coords=(x, y))

    @staticmethod
    def _default_mouse_right_click(x: int, y: int) -> None:
        from pywinauto import mouse

        mouse.right_click(coords=(x, y))

    @staticmethod
    def _default_mouse_scroll(x: int, y: int, wheel_dist: int) -> None:
        from pywinauto import mouse

        mouse.scroll(coords=(x, y), wheel_dist=wheel_dist)

    @staticmethod
    def _default_popen(argv: list[str]) -> subprocess.Popen:
        return subprocess.Popen(  # noqa: S603 - exact argv list, shell disabled
            argv,
            shell=False,
            cwd=None,
        )

    # -------------------------------------------------------------- launch

    def launch_application(self, target_json: str) -> StepResult:
        """Start one approved application; never uses a shell.

        The recording supplies the executable path, and the approved-application
        registry decides whether this exact file, unchanged since it was
        approved, may start. Nothing is launched without that record.
        """
        target = _load_parsed(target_json, "launch")
        arguments = [str(item) for item in target.get("arguments", [])]
        recorded = target.get("executable")
        if not isinstance(recorded, str) or not recorded.strip():
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "The launch step needs the executable path recorded for the "
                    "application, and this step has none."
                ),
                evidence=("executable_missing=true",),
            )
        executable = Path(recorded)
        if not executable.is_file():
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    f"The application could not be launched because its executable "
                    f"is missing at {executable}."
                ),
                evidence=("missing=true", f"executable={executable}"),
            )
        approval, refusal = self._approval_for(executable)
        if refusal is not None:
            return refusal
        baseline = self._snapshot_window_tokens()
        argv = [str(executable), *arguments]
        try:
            process = self._popen(argv)
        except OSError as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The application could not be launched: {error}",
                evidence=(f"executable={executable}",),
            )
        key = _executable_key(executable)
        self._launched[key] = (process.pid, approval.close_supported)
        self._prelaunch_handles[key] = baseline
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message="The application was launched.",
            evidence=(
                f"executable={executable}",
                f"process_id={process.pid}",
                f"argument_count={len(argv) - 1}",
                f"display_name={approval.display_name}",
                f"sha256={approval.sha256}",
                f"close_supported={'true' if approval.close_supported else 'false'}",
            ),
        )

    def _approval_for(
        self, executable: Path
    ) -> tuple[ApprovedApplication | None, StepResult | None]:
        """Return the approval record or the fail-closed refusal for this file."""
        actual = _file_sha256(executable)
        record = self._approvals.find(executable) if self._approvals is not None else None
        if record is None:
            return None, StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "Once has not been given permission to launch this application "
                    "yet. Approve it once, then run the step again."
                ),
                evidence=(
                    "approval_needed=true",
                    "approval_reason=not_recorded",
                    f"executable={executable}",
                    f"sha256={actual}",
                ),
            )
        if record.sha256.strip().lower() != actual:
            return None, StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "The application file changed since it was approved, so Once "
                    "did not launch it. Review the new version and approve it to "
                    "continue."
                ),
                evidence=(
                    "approval_needed=true",
                    "approval_reason=hash_mismatch",
                    f"executable={executable}",
                    f"display_name={record.display_name}",
                    f"approved_sha256={record.sha256}",
                    f"sha256={actual}",
                ),
            )
        if not record.approved:
            return None, StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "This application is waiting for your approval, so Once did "
                    "not launch it. Approve it, then run the step again."
                ),
                evidence=(
                    "approval_needed=true",
                    "approval_reason=pending_approval",
                    f"executable={executable}",
                    f"display_name={record.display_name}",
                    f"sha256={actual}",
                ),
            )
        return record, None

    # ---------------------------------------------------------------- close

    def close_application(self, target_json: str) -> StepResult:
        """Close the application this run launched, by its exact process id.

        Bounded and truthful: the step waits for a visible top-level window of
        the recorded pid to appear before asking anything to close, ignores
        hidden and owned windows, and reports success only when that pid has
        exited or has no visible top-level window left. A window that never
        appears, or ignores the close request, is a failure, never a silent
        success. Without a launch recorded in this run nothing is closed.
        """
        target = _load_parsed(target_json, "close")
        recorded = target.get("executable")
        if not isinstance(recorded, str) or not recorded.strip():
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "The close step needs the executable path recorded for the "
                    "application, and this step has none."
                ),
                evidence=("executable_missing=true",),
            )
        launched = self._launched.get(_executable_key(Path(recorded)))
        if launched is None:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    f"This run did not launch {Path(recorded).name}, so it is not "
                    "allowed to close anything on its behalf."
                ),
                evidence=("registered=false", f"executable={recorded}"),
            )
        pid, close_supported = launched
        if not close_supported:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "Once cannot close this application safely yet, so it was left "
                    "open. Quit it yourself when you are finished."
                ),
                evidence=(f"process_id={pid}", "close_supported=false"),
            )
        baseline = self._prelaunch_handles.get(_executable_key(Path(recorded)))
        if baseline is None:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "Once could not confirm which window belonged to this run, so "
                    "it left the application open rather than closing a window it "
                    "might not own."
                ),
                evidence=(f"process_id={pid}", "window_ownership_verified=false"),
            )
        deadline = self._clock() + CLOSE_TIMEOUT_SECONDS
        closed = 0
        requested: set[int] = set()
        answered_prompts: set[int] = set()
        while True:
            visible = self._new_visible_windows(Path(recorded), pid, baseline)
            # A close request can be answered by the application's own save
            # prompt, which keeps the window open. Answer it ("don't save") for
            # the windows this run created, once each.
            for wrapper in visible:
                handle = _handle_of(wrapper)
                if handle in answered_prompts:
                    continue
                if self._discard_save_prompt(wrapper):
                    answered_prompts.add(handle)
                    self._sleep(self._poll_interval)
                    break
            if not self._process_alive(pid) and not visible:
                if closed == 0:
                    return StepResult(
                        step_id="",
                        status=StepStatus.SUCCEEDED,
                        message=(
                            "The launch process had already exited and no new window was observed."
                        ),
                        evidence=(f"process_id={pid}", "exited=true"),
                    )
                return StepResult(
                    step_id="",
                    status=StepStatus.SUCCEEDED,
                    message="The application windows were closed.",
                    evidence=(f"process_id={pid}", f"windows_closed={closed}", "exited=true"),
                )
            if not visible:
                if closed:
                    return StepResult(
                        step_id="",
                        status=StepStatus.SUCCEEDED,
                        message="The application windows were closed.",
                        evidence=(f"process_id={pid}", f"windows_closed={closed}", "exited=false"),
                    )
                if self._clock() >= deadline:
                    return StepResult(
                        step_id="",
                        status=StepStatus.FAILED,
                        message=(
                            "The application window never appeared within "
                            f"{CLOSE_TIMEOUT_SECONDS:.0f} seconds."
                        ),
                        evidence=(
                            f"process_id={pid}",
                            "windows_closed=0",
                            "window_appeared=false",
                        ),
                    )
                self._sleep(self._poll_interval)
                continue
            if self._clock() >= deadline:
                return StepResult(
                    step_id="",
                    status=StepStatus.FAILED,
                    message=(
                        f"The application did not close within {CLOSE_TIMEOUT_SECONDS:.0f} seconds."
                    ),
                    evidence=(
                        f"process_id={pid}",
                        f"windows_closed={closed}",
                        f"visible_windows_remaining={len(visible)}",
                    ),
                )
            pending = [wrapper for wrapper in visible if _handle_of(wrapper) not in requested]
            if pending:
                wrapper = pending[0]
                requested.add(_handle_of(wrapper))
                try:
                    # An application may answer the close with its own
                    # "save your changes?" prompt. The run only ever closes a
                    # window it created moments ago, so declining that save is
                    # what "close it" meant; it also never writes a file.
                    discarded = self._discard_save_prompt(wrapper)
                    if not discarded:
                        wrapper.close()
                    closed += 1
                except (AttributeError, OSError, RuntimeError, ValueError) as error:
                    # The window can disappear while we ask it to (the prompt
                    # answered, or the app exited on its own). That is the
                    # outcome the step wanted; only a window that is still
                    # there is a failure.
                    if wrapper in self._new_visible_windows(Path(recorded), pid, baseline):
                        detail = str(error) or type(error).__name__
                        return StepResult(
                            step_id="",
                            status=StepStatus.FAILED,
                            message=f"The application window did not close: {detail}",
                            evidence=(f"process_id={pid}", f"windows_closed={closed}"),
                        )
                    closed += 1
            self._sleep(self._poll_interval)

    def _discard_save_prompt(self, wrapper: Any) -> bool:
        """Decline an application's save prompt and close the window it guards.

        Windows' save-changes prompt is a three-button cluster: save, don't
        save, cancel, exposed as PrimaryButton / SecondaryButton / CloseButton
        regardless of the UI language. Only a prompt inside a window this run
        created is ever answered, and only with "don't save": the run's own
        text is the only content at stake and no file is written.
        """
        try:
            buttons = {
                str(getattr(getattr(item, "element_info", None), "automation_id", "")): item
                for item in wrapper.descendants()
                if str(getattr(getattr(item, "element_info", None), "control_type", "")) == "Button"
            }
        except (AttributeError, OSError, RuntimeError, ValueError):
            return False
        required = {"PrimaryButton", "SecondaryButton", "CloseButton"}
        if not required.issubset(buttons):
            return False
        discard = buttons["SecondaryButton"]
        invoke = getattr(discard, "invoke", None)
        if callable(invoke):
            invoke()
        else:
            discard.click_input()
        return True

    def _snapshot_window_tokens(self) -> frozenset[int] | None:
        """Remember every window that existed before a launch.

        Returning None when the desktop cannot be enumerated is deliberate:
        close then refuses instead of guessing that every visible window of a
        reused process belongs to this run.
        """
        try:
            return frozenset(
                _window_token(wrapper) for wrapper in self._desktop_factory().windows()
            )
        except (AttributeError, OSError, RuntimeError, ValueError):
            return None

    def _new_visible_windows(
        self, executable: Path, pid: int, baseline: frozenset[int]
    ) -> list[Any]:
        """Visible, unowned windows created by this launch, never older ones.

        Windows 11 Notepad is a single-instance packaged app: launching its
        system stub hands the window to an already-running Notepad process, so
        neither the pid nor the image path of the window owner equals what this
        run launched. Ownership is therefore the window itself: it must not
        exist in the pre-launch snapshot, and its process image must be the same
        file name as the launched executable. A window this run did not create
        is never touched, because the snapshot rules it out.
        """
        key = _executable_key(executable)
        found: list[Any] = []
        for wrapper in self._desktop_factory().windows():
            info = wrapper.element_info
            window_pid = getattr(info, "process_id", None)
            owned = window_pid == pid
            if not owned and isinstance(window_pid, int) and window_pid > 0:
                image = self._process_image(window_pid)
                if image:
                    image_path = Path(image)
                    owned = _executable_key(image_path) == key or (
                        image_path.name.casefold() == executable.name.casefold()
                    )
            if (
                owned
                and _window_token(wrapper) not in baseline
                and self._is_visible(wrapper)
                and not self._has_owner(wrapper)
            ):
                found.append(wrapper)
        return sorted(found, key=_window_token)

    def close_launched_applications(self) -> tuple[str, ...]:
        """Close only windows created by applications this run launched.

        Used after a failed or cancelled run. Every attempt is bounded by the
        normal close timeout, a pre-existing window is never touched, and the
        returned plain-language messages are logged by the controller.
        """
        messages: list[str] = []
        for key in tuple(self._launched):
            result = self.close_application(json.dumps({"executable": key}))
            messages.append(result.message)
            self._launched.pop(key, None)
            self._prelaunch_handles.pop(key, None)
        return tuple(messages)

    # ---------------------------------------------------------------- wait

    def wait_window(self, target_json: str, timeout_seconds: float) -> StepResult:
        """Poll for exactly one matching top-level window within the step timeout."""
        identity = _load_parsed(target_json, "window")
        deadline = self._clock() + timeout_seconds
        last_count = 0
        while True:
            matches = [
                wrapper
                for wrapper in self._desktop_factory().windows()
                if window_matches(wrapper, identity)
            ]
            last_count = len(matches)
            if last_count == 1:
                wrapper = matches[0]
                info = wrapper.element_info
                return StepResult(
                    step_id="",
                    status=StepStatus.SUCCEEDED,
                    message="The identified window appeared.",
                    evidence=(
                        f"title={getattr(info, 'name', None)}",
                        f"process_id={getattr(info, 'process_id', None)}",
                        f"class_name={getattr(info, 'class_name', None) or 'unknown'}",
                    ),
                )
            if last_count > 1:
                return StepResult(
                    step_id="",
                    status=StepStatus.FAILED,
                    message=(
                        "More than one window matches the identity, so the wait "
                        "was refused instead of choosing one arbitrarily."
                    ),
                    evidence=(f"matches={last_count}",),
                )
            if self._clock() >= deadline:
                return StepResult(
                    step_id="",
                    status=StepStatus.FAILED,
                    message=(
                        f"The identified window did not appear within {timeout_seconds} seconds."
                    ),
                    evidence=("matches=0",),
                )
            self._sleep(self._poll_interval)

    # ------------------------------------------------- shared element lookup

    def _wait_for_window(self, window_identity: object, timeout_seconds: float = 5.0) -> list[Any]:
        """Poll briefly for the target window so post-launch steps do not race.

        An exact (normalised) title match always wins. Only when none exists may
        a relaxed, application-suffix title match be used, and then only for
        windows whose process image is an executable launched by this run, so
        a fresh 'Home - App' window can stand in for a recorded
        'search - Results : App' window without ever touching an unrelated one.
        """
        deadline = self._clock() + timeout_seconds
        while True:
            windows = self._desktop_factory().windows()
            matches = [w for w in windows if window_matches(w, window_identity)]
            if not matches and self._launched:
                matches = [
                    w
                    for w in windows
                    if window_matches(w, window_identity, relaxed_title=True)
                    and self._owned_by_launched_executable(w)
                ]
            if matches or self._clock() >= deadline:
                return matches
            self._sleep(self._poll_interval)

    def _owned_by_launched_executable(self, wrapper: Any) -> bool:
        """True when the window's process runs an executable this run launched."""
        pid = getattr(wrapper.element_info, "process_id", None)
        if not isinstance(pid, int) or pid <= 0:
            return False
        if any(pid == launched_pid for launched_pid, _close in self._launched.values()):
            return True
        image = self._process_image(pid)
        return bool(image) and _executable_key(Path(image)) in self._launched

    def _resolve_element(self, target_json: str, what: str) -> Any:
        """Return the unique element wrapper or raise a structured failure."""
        element, _window = self._resolve_element_and_window(target_json, what)
        return element

    def _resolve_element_and_window(self, target_json: str, what: str) -> tuple[Any, Any]:
        """Return the unique element and its top-level window, or fail closed."""
        target = _load_parsed(target_json, what)
        window_matches_list = self._wait_for_window(target.get("window"))
        if not window_matches_list:
            raise ExecutionError("The identified window was not found, so nothing was done.")
        if len(window_matches_list) > 1:
            raise ExecutionError("The identified window is ambiguous, so nothing was done.")
        parent = window_matches_list[0]
        candidates = [w for w in parent.descendants() if element_matches(w, target.get("element"))]
        label = _element_label(target.get("element")) or what
        window_title = _window_label(target.get("window")) or "that window"
        if not candidates:
            raise ExecutionError(f"Could not find {label} in {window_title}.")
        if len(candidates) > 1:
            raise ExecutionError(
                f"More than one {label} matches in {window_title}, so nothing was done."
            )
        element = candidates[0]
        try:
            enabled = bool(element.is_enabled())
        except (OSError, RuntimeError) as error:
            raise ExecutionError(
                f"The {what} element state could not be inspected, so nothing was done."
            ) from error
        if not enabled:
            raise ExecutionError(f"The {what} element is disabled, so the action was refused.")
        return element, parent

    @staticmethod
    def _element_center(element: Any, what: str) -> tuple[int, int]:
        """Return one element's centre, refusing a missing or degenerate box."""
        try:
            rect = element.rectangle()
            width = rect.right - rect.left
            height = rect.bottom - rect.top
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            raise ExecutionError(
                f"The {what} element bounds could not be read, so nothing was done."
            ) from error
        if width <= 0 or height <= 0:
            raise ExecutionError(
                f"The {what} element has zero or negative size, so nothing was done."
            )
        return (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2

    @staticmethod
    def _pattern(wrapper: Any, name: str) -> Any:
        """Return the UI Automation pattern interface or fail closed."""
        from pywinauto.uia_defines import (
            NoPatternInterfaceError,
        )  # local: keeps import Windows-safe

        attribute = f"iface_{name}"
        try:
            pattern = getattr(wrapper, attribute)
        except NoPatternInterfaceError as error:
            raise ExecutionError(
                f"The element does not support the {name} pattern needed for "
                "this action, so the action was refused."
            ) from error
        if pattern is None:
            raise ExecutionError(
                f"The element does not support the {name} pattern needed for "
                "this action, so the action was refused."
            )
        return pattern

    # ---------------------------------------------------------------- click

    _CLICKABLE_CONTROL_TYPES = frozenset(
        {
            "Button",
            "MenuItem",
            "CheckBox",
            "RadioButton",
            "ListItem",
            "TabItem",
            "Hyperlink",
            "TreeItem",
            "SplitButton",
            "HeaderItem",
        }
    )

    #: Text surfaces people click to place a caret. They have no meaningful
    #: Invoke pattern, so the verified centre click is used instead of refusing.
    _CENTER_CLICK_CONTROL_TYPES = frozenset({"Edit", "Document"})

    def click_element(self, target_json: str) -> StepResult:
        """Invoke/toggle/select one unique, enabled element by its UIA pattern."""
        target = _load_parsed(target_json, "click")
        interaction = target.get("interaction", "invoke")
        element = self._resolve_element(target_json, "click")
        element_type = getattr(element.element_info, "control_type", None)
        if interaction == "invoke" and element_type in self._CENTER_CLICK_CONTROL_TYPES:
            # A text surface is clicked by coordinate, never by Invoke. The
            # fallback re-resolves the same identity and refuses an ambiguous,
            # vanished or zero-size element instead of clicking a neighbour.
            return self._click_element_center_fallback(target_json, element_type, interaction)
        self._guard_clickable(element, interaction, element_type)
        try:
            if interaction == "invoke":
                try:
                    self._pattern(element, "invoke").Invoke()
                except ExecutionError:
                    return self._click_element_center_fallback(
                        target_json, element_type, interaction
                    )
            elif interaction == "toggle":
                self._pattern(element, "toggle").Toggle()
            else:
                element.select()
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The element interaction failed: {error}",
                evidence=(f"interaction={interaction}",),
            )
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message=f"The element interaction was performed ({interaction}).",
            evidence=(
                f"interaction={interaction}",
                f"control_type={element_type}",
                "click_method=pattern",
                "target_verified=true",
            ),
        )

    def _click_element_center_fallback(
        self, target_json: str, element_type: Any, interaction: str
    ) -> StepResult:
        """Fallback for clickable controls without InvokePattern (e.g. StartButton):
        re-verify window and element presence, then click the center of its bounding box.

        A coordinate is not an identity, so before clicking this re-checks that
        the top-level window under the computed point is the window the element
        was resolved in. If that cannot be read, the click is refused rather
        than risk landing in a window that covers the target.
        """
        element, resolved_window = self._resolve_element_and_window(target_json, "click")
        try:
            rect = element.rectangle()
            width = rect.right - rect.left
            height = rect.bottom - rect.top
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"Fallback click refused: could not read element bounds ({error}).",
                evidence=(f"interaction={interaction}", "click_method=coordinate_fallback"),
            )
        if width <= 0 or height <= 0:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message="Fallback click refused: the element has zero or negative size.",
                evidence=(f"interaction={interaction}", "click_method=coordinate_fallback"),
            )
        cx = (rect.left + rect.right) // 2
        cy = (rect.top + rect.bottom) // 2
        window_under_point = self._window_at_point(cx, cy)
        if window_under_point is None:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "Fallback click refused: Once could not confirm which window is under "
                    f"({cx}, {cy}), so nothing was clicked."
                ),
                evidence=(
                    f"interaction={interaction}",
                    "click_method=coordinate_fallback",
                    f"coords={cx},{cy}",
                    "topmost=unreadable",
                ),
            )
        if not _same_top_level_window(window_under_point, resolved_window):
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "Fallback click refused: another window is in front at "
                    f"({cx}, {cy}), so nothing was clicked."
                ),
                evidence=(
                    f"interaction={interaction}",
                    "click_method=coordinate_fallback",
                    f"coords={cx},{cy}",
                    "topmost=covered",
                ),
            )
        try:
            self._mouse_click(cx, cy)
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"Fallback mouse click failed at ({cx}, {cy}): {error}",
                evidence=(
                    f"interaction={interaction}",
                    "click_method=coordinate_fallback",
                    f"coords={cx},{cy}",
                ),
            )
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message=f"Clicked the element center at ({cx}, {cy}) via coordinate fallback.",
            evidence=(
                f"interaction={interaction}",
                f"control_type={element_type}",
                "click_method=coordinate_fallback",
                f"coords={cx},{cy}",
                "target_verified=true",
                "topmost=verified",
            ),
        )

    def _guard_clickable(self, element: Any, interaction: str, control_type: Any) -> None:
        """Refuse interactions the identified control cannot support."""
        if interaction == "toggle" and control_type not in ("CheckBox", "RadioButton"):
            raise ExecutionError(
                f"A {control_type or 'window'} control cannot be toggled, so the "
                "action was refused rather than sending another input."
            )
        if interaction == "invoke" and control_type not in self._CLICKABLE_CONTROL_TYPES:
            raise ExecutionError(
                f"A {control_type or 'window'} control does not support invoke; the "
                "action was refused instead of clicking a different element."
            )
        if interaction == "select":
            selector = getattr(element, "is_selected", None)
            if not callable(selector):
                raise ExecutionError(
                    "The element does not support selection, so the action was refused."
                )

    @staticmethod
    def _readback(pattern: Any) -> Any:
        """Read a Value-pattern control back through either API attribute name."""
        if hasattr(pattern, "CurrentValue"):
            return pattern.CurrentValue
        return pattern.Value

    # ------------------------------------------------------------ type text

    def type_text(self, target_json: str) -> StepResult:
        """Set text on one unique, enabled, editable value-pattern control."""
        target = _load_parsed(target_json, "text entry")
        text = str(target.get("text", ""))
        element = self._resolve_element(target_json, "text entry")
        control_type = getattr(element.element_info, "control_type", None)
        if control_type not in ("Edit", "Document", "ComboBox"):
            raise ExecutionError(
                f"A {control_type or 'window'} control is not a text input, so the "
                "text was not entered."
            )
        info = element.element_info
        if uia_element_is_password(info):
            raise ExecutionError(
                "The target control is a password field, so entering text was refused for secrecy."
            )
        value_pattern = None
        try:
            value_pattern = self._pattern(element, "value")
            value_pattern.SetValue(text)
            if self._readback_matches(value_pattern, text):
                return StepResult(
                    step_id="",
                    status=StepStatus.SUCCEEDED,
                    message="The text was entered and confirmed by reading the control.",
                    evidence=(
                        "chars=" + str(len(text)),
                        "readback_confirmed=true",
                        "input_method=value_pattern",
                    ),
                )
        except ExecutionError:
            pass  # Controls like RichEditD2DPT need focused keyboard input.
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The text could not be entered: {error}",
                evidence=("chars=" + str(len(text)),),
            )

        # The value pattern may exist but publish the value asynchronously, or
        # not implement SetValue at all. Try focused keyboard input, then read
        # the same control back; never claim a readback that did not happen.
        try:
            element.set_focus()
            element.type_keys("^a{BACKSPACE}", with_spaces=True)
            escaped = text.replace("{", "{{").replace("}", "}}")
            element.type_keys(escaped, with_spaces=True)
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The text could not be entered: {error}",
                evidence=("chars=" + str(len(text)),),
            )
        if value_pattern is not None:
            if self._readback_matches(value_pattern, text):
                return StepResult(
                    step_id="",
                    status=StepStatus.SUCCEEDED,
                    message="The text was entered and confirmed by reading the control.",
                    evidence=(
                        "chars=" + str(len(text)),
                        "readback_confirmed=true",
                        "input_method=keyboard",
                    ),
                )
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=(
                    "The control did not retain the entered text, so the action "
                    "failed instead of trusting the setting."
                ),
                evidence=("chars=" + str(len(text)), "readback_confirmed=false"),
            )
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message=(
                "The text was entered into the focused control, but this control "
                "does not expose a value to read back."
            ),
            evidence=(
                "chars=" + str(len(text)),
                "readback_confirmed=false",
                "input_method=keyboard",
            ),
        )

    @staticmethod
    def _text_readback_matches(readback: object, text: str) -> bool:
        """Compare typed text, tolerating only a control-added final line break."""
        if readback == text:
            return True
        return isinstance(readback, str) and readback.rstrip("\r\n") == text

    def _readback_matches(self, pattern: Any, text: str) -> bool:
        """Wait briefly for the control to publish the accepted value."""
        deadline = self._clock() + READBACK_TIMEOUT_SECONDS
        while True:
            try:
                if self._text_readback_matches(self._readback(pattern), text):
                    return True
            except (AttributeError, OSError, RuntimeError, ValueError):
                return False
            if self._clock() >= deadline:
                return False
            self._sleep(0.05)

    # ------------------------------------------------------------- shortcut

    def press_shortcut(self, target_json: str) -> StepResult:
        """Send one allow-listed shortcut to exactly the identified window."""
        target = _load_parsed(target_json, "shortcut")
        keys = str(target.get("keys", "")).strip().lower()
        code = SHORTCUT_CODES.get(keys)
        if code is None:
            raise ExecutionError(f"The requested shortcut {keys or '(empty)'} is not allow-listed.")
        matches = self._wait_for_window(target.get("window"))
        if not matches:
            raise ExecutionError("The identified window was not found, so no keys were sent.")
        if len(matches) > 1:
            raise ExecutionError("The identified window is ambiguous, so no keys were sent.")
        window = matches[0]
        try:
            window.set_focus()
            window.type_keys(code)
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The shortcut could not be delivered: {error}",
                evidence=(f"keys={keys}",),
            )
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message="The shortcut was sent to the identified window only.",
            evidence=(f"keys={keys}", "untargeted_injection=false"),
        )

    # ------------------------------------------------------ focus and keys

    def focus_window(self, target_json: str) -> StepResult:
        """Bring exactly one window identified by title and/or process name forward."""
        target = _load_parsed(target_json, "window focus")
        title = target.get("title")
        process_name = target.get("process_name")
        if not isinstance(title, str) or not title.strip():
            title = None
        if not isinstance(process_name, str) or not process_name.strip():
            process_name = None
        if title is None and process_name is None:
            raise ExecutionError("The focus target has no window title or process name.")
        deadline = self._clock() + WINDOW_MATCH_TIMEOUT_SECONDS
        while True:
            matches = [
                wrapper
                for wrapper in self._desktop_factory().windows()
                if self._focus_matches(wrapper, title, process_name)
            ]
            if len(matches) == 1:
                window = matches[0]
                try:
                    window.set_focus()
                except (AttributeError, OSError, RuntimeError, ValueError) as error:
                    return StepResult(
                        step_id="",
                        status=StepStatus.FAILED,
                        message=f"The identified window could not be focused: {error}",
                        evidence=(f"title={title or 'unknown'}",),
                    )
                info = window.element_info
                return StepResult(
                    step_id="",
                    status=StepStatus.SUCCEEDED,
                    message="The identified window was focused.",
                    evidence=(
                        f"title={getattr(info, 'name', None) or title or 'unknown'}",
                        f"process_id={getattr(info, 'process_id', None)}",
                    ),
                )
            if len(matches) > 1:
                return StepResult(
                    step_id="",
                    status=StepStatus.FAILED,
                    message=(
                        "More than one window matches the focus target, so focus was "
                        "refused instead of choosing one arbitrarily."
                    ),
                    evidence=(f"matches={len(matches)}",),
                )
            if self._clock() >= deadline:
                return StepResult(
                    step_id="",
                    status=StepStatus.FAILED,
                    message=(
                        "The identified window was not found within "
                        f"{WINDOW_MATCH_TIMEOUT_SECONDS:g} seconds, so focus was not changed."
                    ),
                    evidence=("matches=0",),
                )
            self._sleep(self._poll_interval)

    def _focus_matches(self, wrapper: Any, title: str | None, process_name: str | None) -> bool:
        """True when a top-level window satisfies the flat focus target."""
        if title is not None and not window_matches(wrapper, {"title": title}):
            return False
        if process_name is not None:
            pid = getattr(wrapper.element_info, "process_id", None)
            if not isinstance(pid, int) or pid <= 0:
                return False
            image = self._process_image(pid)
            if not isinstance(image, str):
                return False
            if PureWindowsPath(image).name.casefold() != process_name.casefold():
                return False
        return True

    def press_keys(self, target_json: str) -> StepResult:
        """Send one validated key combination to exactly the identified window."""
        target = _load_parsed(target_json, "key press")
        keys = str(target.get("keys", "")).strip().lower()
        code = _key_sequence(keys)
        if code is None:
            raise ExecutionError(
                f"The requested key combination {keys or '(empty)'} is not allowed, "
                "so no keys were sent."
            )
        matches = self._wait_for_window(target.get("window"))
        if not matches:
            raise ExecutionError("The identified window was not found, so no keys were sent.")
        if len(matches) > 1:
            raise ExecutionError("The identified window is ambiguous, so no keys were sent.")
        window = matches[0]
        try:
            window.set_focus()
            window.type_keys(code)
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The key combination could not be delivered: {error}",
                evidence=(f"keys={keys}",),
            )
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message="The key combination was sent to the identified window only.",
            evidence=(f"keys={keys}", "untargeted_injection=false"),
        )

    # --------------------------------------------------- pointer gestures

    def double_click_element(self, target_json: str) -> StepResult:
        """Double-click the centre of one unique, enabled element."""
        return self._pointer_gesture(
            target_json, "double-click", self._mouse_double_click, "Double-click"
        )

    def right_click_element(self, target_json: str) -> StepResult:
        """Right-click the centre of one unique, enabled element."""
        return self._pointer_gesture(
            target_json, "right-click", self._mouse_right_click, "Right-click"
        )

    def _pointer_gesture(
        self,
        target_json: str,
        what: str,
        gesture: Callable[[int, int], None],
        label: str,
    ) -> StepResult:
        """Resolve one element, focus its window, and perform a pointer gesture."""
        element, window = self._resolve_element_and_window(target_json, what)
        cx, cy = self._element_center(element, what)
        try:
            window.set_focus()
            gesture(cx, cy)
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The {what} could not be performed: {error}",
                evidence=(f"coords={cx},{cy}",),
            )
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message=f"{label} was performed at the element centre.",
            evidence=(
                f"coords={cx},{cy}",
                "target_verified=true",
                "gesture_method=coordinates",
            ),
        )

    def scroll_element(self, target_json: str) -> StepResult:
        """Send the requested wheel notches to one unique element's centre."""
        target = _load_parsed(target_json, "scroll")
        direction = target.get("direction")
        notches = target.get("notches")
        if direction not in {"up", "down"}:
            raise ExecutionError("The scroll direction must be up or down, so nothing was done.")
        if (
            not isinstance(notches, int)
            or isinstance(notches, bool)
            or not MIN_SCROLL_NOTCHES <= notches <= MAX_SCROLL_NOTCHES
        ):
            raise ExecutionError(
                f"The scroll notch count must be between {MIN_SCROLL_NOTCHES} and "
                f"{MAX_SCROLL_NOTCHES}, so nothing was done."
            )
        element, window = self._resolve_element_and_window(target_json, "scroll")
        cx, cy = self._element_center(element, "scroll")
        wheel_dist = notches if direction == "up" else -notches
        try:
            window.set_focus()
            self._mouse_scroll(cx, cy, wheel_dist)
        except (AttributeError, OSError, RuntimeError, ValueError) as error:
            return StepResult(
                step_id="",
                status=StepStatus.FAILED,
                message=f"The scroll could not be performed: {error}",
                evidence=(f"coords={cx},{cy}", f"wheel_dist={wheel_dist}"),
            )
        noun = "notch" if notches == 1 else "notches"
        return StepResult(
            step_id="",
            status=StepStatus.SUCCEEDED,
            message=f"Scrolled {direction} {notches} {noun} at the element centre.",
            evidence=(
                f"direction={direction}",
                f"notches={notches}",
                f"coords={cx},{cy}",
                "target_verified=true",
            ),
        )
