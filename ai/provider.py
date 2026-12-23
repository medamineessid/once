"""Provider protocol and deterministic fake implementation."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path, PureWindowsPath
from typing import Protocol

from engine.errors import AIProviderError, WorkflowValidationError
from engine.safety import classify_safety, is_save_action
from engine.workflow import (
    ALLOWED_KEY_MODIFIERS,
    ALLOWED_KEY_NAMES,
    ALLOWED_SHORTCUTS,
    MAX_SCROLL_NOTCHES,
    MIN_SCROLL_NOTCHES,
    REFUSED_KEY_COMBINATIONS,
    StepKind,
    Workflow,
    WorkflowRunner,
    WorkflowStep,
)
from integrations.uia_adapter import descriptor_from_event
from recorder.drafts import RawDraftAction
from recorder.models import MouseButton, RecordedEventKind, UIElementInfo

from .models import AnalysisRequest, ProviderDraft, ProviderQuestion, ProviderResponse

_CLICKABLE_CONTROLS = frozenset(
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
_TEXT_CONTROLS = frozenset({"Edit", "Document", "ComboBox"})

OS_SHELL_PROCESSES = frozenset(
    {
        "startmenuexperiencehost.exe",
        "applicationframehost.exe",
        "shellexperiencehost.exe",
        "searchhost.exe",
        "textinputhost.exe",
        "systemsettings.exe",
        "explorer.exe",
    }
)

#: Transient shell UI opened by an unrecorded shortcut or gesture (Windows-key
#: search, touch keyboard, shell experience). The trigger is never recorded, so
#: these observations cannot replay and must not reach a draft or cloud prompt.
_TRANSIENT_SHELL_PROCESSES = frozenset(
    {
        "searchhost.exe",
        "textinputhost.exe",
        "shellexperiencehost.exe",
    }
)

MAX_INTERVIEW_TURNS = 5


class AnalysisProvider(Protocol):
    """Analyze a recording and return one bounded question or draft."""

    def analyze(self, request: AnalysisRequest) -> ProviderResponse:
        """Return a proposal without executing any workflow step."""


class FakeAnalysisProvider:
    """Deterministic provider used by tests and offline demonstrations."""

    def __init__(self, responses: Sequence[ProviderResponse]) -> None:
        self._responses = tuple(responses)
        self._index = 0

    def analyze(self, request: AnalysisRequest) -> ProviderResponse:
        """Return the next configured response and reject unbounded interviews."""
        if len(request.conversation) > MAX_INTERVIEW_TURNS:
            raise AIProviderError("The AI interview reached its question limit.")
        if self._index >= len(self._responses):
            raise AIProviderError("The fake provider has no response configured.")
        response = self._responses[self._index]
        self._index += 1
        if isinstance(response, ProviderDraft):
            try:
                WorkflowRunner.validate(response.workflow)
            except WorkflowValidationError as error:
                raise AIProviderError("The provider returned an invalid workflow draft.") from error
        return response


def deterministic_demo_provider() -> FakeAnalysisProvider:
    """Return an offline provider that proposes a real, validated workflow."""
    return FakeAnalysisProvider(
        (
            ProviderQuestion("What result should confirm that this task succeeded?"),
            ProviderDraft(
                goal="Record the observed task",
                workflow=Workflow(
                    "recorded-task",
                    "Recorded task",
                    (
                        WorkflowStep(
                            "summary",
                            "Summarize observation",
                            StepKind.REPORT,
                            "Review the recorded task before approval.",
                        ),
                        WorkflowStep(
                            "verify",
                            "Verify recorded output",
                            StepKind.VERIFY_PATH_EXISTS,
                            "Confirm the recorded output exists.",
                            "C:/work/recorded.txt",
                        ),
                    ),
                ),
            ),
        ),
    )


def deterministic_recording_provider() -> AnalysisProvider:
    """Return a local provider that maps observations into engine step drafts."""

    class RecordingProvider:
        def analyze(self, request: AnalysisRequest) -> ProviderDraft:
            steps: list[WorkflowStep] = []
            launched: set[str] = set()
            saved_applications: list[tuple[str, str, str]] = []
            last_focus: str | None = None
            actions = recording_analysis_actions(request.draft.actions)
            for index, action in enumerate(actions, start=1):
                application = _application_identity(action)
                if action.source_event is RecordedEventKind.WINDOW_OPEN:
                    # A (re)opened window starts unsaved again: drop its evidence.
                    saved_applications = [
                        saved
                        for saved in saved_applications
                        if not _same_application(saved, application, strong=False)
                    ]
                if is_save_action(action) and any(application):
                    saved_applications.append(application)
                if action.source_event is RecordedEventKind.WINDOW_FOCUS:
                    focus_target = _focus_target(action)
                    if focus_target is not None:
                        focus_key = json.dumps(focus_target, sort_keys=True)
                        if focus_key == last_focus:
                            continue
                        last_focus = focus_key
                step = _step_for_action(
                    action,
                    index,
                    launched,
                    saved_before_close=any(
                        _same_application(saved, application, strong=True)
                        for saved in saved_applications
                    ),
                )
                if step is not None:
                    steps.append(step)
            workflow = Workflow(
                workflow_id=f"recording-{request.draft.recording_id}",
                name="Recorded task draft",
                steps=tuple(steps)
                or (
                    WorkflowStep(
                        step_id="observation-empty",
                        name="No actions captured",
                        kind=StepKind.REPORT,
                        message="No usable actions were captured. Record the task again.",
                    ),
                ),
            )
            WorkflowRunner.validate(workflow)
            return ProviderDraft(
                goal="Review the recorded observations and turn them into safe steps.",
                workflow=workflow,
            )

    return RecordingProvider()


def _is_flapping_or_title_change(
    action: RawDraftAction,
    actions: Sequence[RawDraftAction],
    index: int,
) -> bool:
    """True if this WINDOW_CLOSE was caused by title changes or flapping rather than real close.

    Older recorders emitted a close/open pair when a window title changed,
    alternating between two titles for the same executable. A real close of a
    modified document carries a new title that no WINDOW_OPEN event had.
    """
    exec_path = _recorded_executable(action)
    if not exec_path:
        return False
    target_name = PureWindowsPath(exec_path).name.casefold()

    for other in actions[index + 1 :]:
        other_exec = _recorded_executable(other)
        if (
            other.source_event is RecordedEventKind.WINDOW_OPEN
            and other_exec
            and PureWindowsPath(other_exec).name.casefold() == target_name
        ):
            return True

    close_title = (action.window_title or "").strip()
    if not close_title:
        return False
    open_titles = {
        (other.window_title or "").strip()
        for other in actions
        if other.source_event is RecordedEventKind.WINDOW_OPEN
        and (other_exec := _recorded_executable(other))
        and PureWindowsPath(other_exec).name.casefold() == target_name
    }
    return close_title in open_titles and len(open_titles) > 1


def _recorded_executable(action: RawDraftAction) -> str | None:
    """The executable path the recording captured for this action, if it has one.

    The recording is the only source of application identity: Once never maps a
    process name to an application it happens to know. Without a recorded path
    the observation is kept for review and no launch or close is proposed.
    """
    for attr in ("executable_path", "executable"):
        recorded = getattr(action, attr, None)
        if isinstance(recorded, str) and recorded.strip():
            return recorded.strip()
    return None


def _application_identity(action: RawDraftAction) -> tuple[str, str, str]:
    """The recorded identity of an action's application: (executable, process, title).

    Every field is normalised the same way; an absent field stays ``""`` so a
    missing value can never accidentally equal a present one.
    """
    executable = _recorded_executable(action) or ""
    process = getattr(action, "process_name", None)
    title = getattr(action, "window_title", None)
    return (
        executable.strip().casefold(),
        process.strip().casefold() if isinstance(process, str) else "",
        title.strip().casefold() if isinstance(title, str) else "",
    )


def _same_application(
    saved: tuple[str, str, str], action: tuple[str, str, str], *, strong: bool
) -> bool:
    """True when both identities provably name the same application.

    Conflicting executable or process values never match. A match needs a
    shared executable or process value; the window title counts only as a
    fallback when neither side carries either (``strong=False``, used when
    discarding evidence on reopen, where failing to match is the unsafe
    direction). Title changes with the document, so it never identifies an
    application on its own for authorising a close (``strong=True``).
    """
    saved_exe, saved_proc, saved_title = saved
    action_exe, action_proc, action_title = action
    if saved_exe and action_exe and saved_exe != action_exe:
        return False
    if saved_proc and action_proc and saved_proc != action_proc:
        return False
    if (saved_exe and saved_exe == action_exe) or (saved_proc and saved_proc == action_proc):
        return True
    if strong:
        return False
    return bool(saved_title) and saved_title == action_title


def _action_process_names(action: RawDraftAction) -> set[str]:
    """Case-folded process and executable file names named by one action."""
    names: set[str] = set()
    process = getattr(action, "process_name", None)
    if isinstance(process, str) and process.strip():
        names.add(process.strip().casefold())
    executable = _recorded_executable(action)
    if executable:
        names.add(PureWindowsPath(executable).name.casefold())
    return names


def _action_application_keys(action: RawDraftAction) -> set[str]:
    """Stable identity keys for comparing two observations of one app."""
    keys: set[str] = set()
    executable = _recorded_executable(action)
    if executable:
        keys.add("exe:" + executable.replace("\\", "/").strip().casefold())
        keys.add("name:" + PureWindowsPath(executable).name.casefold())
    process = getattr(action, "process_name", None)
    if isinstance(process, str) and process.strip():
        keys.add("name:" + process.strip().casefold())
    return keys


def _is_clickable_control_click(action: RawDraftAction) -> bool:
    """True when an observation is a click on a named, replayable control."""
    if action.source_event is not RecordedEventKind.MOUSE_CLICK:
        return False
    if getattr(action, "button", None) is MouseButton.MIDDLE:
        return False
    if not (getattr(action, "window_title", None) or "").strip():
        return False
    element = getattr(action, "element", None)
    return (
        isinstance(element, UIElementInfo)
        and element.control_type in _CLICKABLE_CONTROLS
        and _element_target_dict(element) is not None
    )


def _same_text_entry_target(left: RawDraftAction, right: RawDraftAction) -> bool:
    """True when two adjacent TEXT_INPUT actions are chunks of one typing run."""
    if left.element != right.element:
        return False
    left_exe = (_recorded_executable(left) or "").strip().casefold()
    right_exe = (_recorded_executable(right) or "").strip().casefold()
    if left_exe and right_exe and left_exe != right_exe:
        return False
    left_proc = left.process_name.strip().casefold() if isinstance(left.process_name, str) else ""
    right_proc = (
        right.process_name.strip().casefold() if isinstance(right.process_name, str) else ""
    )
    if left_proc and right_proc and left_proc != right_proc:
        return False
    if left_exe or right_exe or left_proc or right_proc:
        return bool((left_exe and left_exe == right_exe) or (left_proc and left_proc == right_proc))
    return (left.window_title or "").strip() == (right.window_title or "").strip()


def _merge_adjacent_text_inputs(
    actions: Sequence[RawDraftAction],
) -> tuple[RawDraftAction, ...]:
    """Join timer-split chunks of one typing run into one TEXT_INPUT action.

    The recorder flushes typed text after a short idle pause, so slow typing
    produced several TEXT_INPUT actions for one field. Replay replaced the field
    for each chunk and matched changing window titles; the chunks now become one
    action with the first chunk's window title (the state before typing) and the
    joined text.
    """
    merged: list[RawDraftAction] = []
    for action in actions:
        if (
            merged
            and action.source_event is RecordedEventKind.TEXT_INPUT
            and merged[-1].source_event is RecordedEventKind.TEXT_INPUT
            and _same_text_entry_target(merged[-1], action)
        ):
            previous = merged[-1]
            combined = (previous.text or "") + (action.text or "")
            title = (previous.window_title or "").strip()
            description = (
                f"Text input in {title}: '{combined[:60]}'."
                if title
                else "Non-password text input observed."
            )
            merged[-1] = replace(previous, text=combined, description=description)
            continue
        merged.append(action)
    return tuple(merged)


def recording_analysis_actions(
    actions: Sequence[RawDraftAction],
) -> tuple[RawDraftAction, ...]:
    """Return only observations that can describe replayable user intent.

    The recorder sees shell chrome and window bookkeeping as well as real user
    actions. Filtering here keeps both the local draft and the optional cloud
    prompt free of observations that cannot replay:

    - transient shell UI (Win search, touch keyboard, shell experience) is
      dropped entirely because the shortcut that opened it is never recorded;
    - other OS-shell observations are dropped except clicks on real named
      controls, so taskbar Start, Start-menu tile and Settings close clicks
      still become steps;
    - window title changes and flapping closes are recorder artifacts;
    - window focus of an application this draft already launches is redundant;
    - a mouse click recorded after its window closed is the fading title-bar
      close button, not a fresh user action;
    - adjacent TEXT_INPUT chunks on one control (the recorder's idle-flush split
      of slow typing) are joined into one typing action.
    """
    raw_actions = tuple(actions)
    kept: list[RawDraftAction] = []
    launched: set[str] = set()
    closed: set[str] = set()
    for index, action in enumerate(raw_actions):
        names = _action_process_names(action)
        if names & _TRANSIENT_SHELL_PROCESSES:
            continue
        if action.source_event is RecordedEventKind.WINDOW_TITLE_CHANGED:
            continue
        if names & OS_SHELL_PROCESSES:
            if _is_clickable_control_click(action) or (
                "explorer.exe" in names and action.source_event is RecordedEventKind.SCROLL
            ):
                kept.append(action)
            continue
        keys = _action_application_keys(action)
        if action.source_event is RecordedEventKind.WINDOW_OPEN:
            launched.update(keys)
            closed.difference_update(keys)
        elif action.source_event is RecordedEventKind.WINDOW_CLOSE:
            if _is_flapping_or_title_change(action, raw_actions, index):
                continue
            closed.update(keys)
        elif action.source_event is RecordedEventKind.WINDOW_FOCUS:
            if keys & launched:
                continue
        elif action.source_event is RecordedEventKind.MOUSE_CLICK and keys & closed:
            continue
        kept.append(action)
    return _merge_adjacent_text_inputs(kept)


def _step_for_action(
    action: RawDraftAction,
    index: int,
    launched: set[str],
    *,
    saved_before_close: bool = False,
) -> WorkflowStep | None:
    """Build one step and attach the safety class the recorder's evidence supports."""
    step = _build_step_for_action(action, index, launched)
    if step is None:
        return None
    return replace(
        step,
        safety=classify_safety(step, saved_before_close=saved_before_close),
    )


def _build_step_for_action(
    action: RawDraftAction,
    index: int,
    launched: set[str],
) -> WorkflowStep | None:
    """Turn one observation into a validated engine step deterministically."""
    step_id = f"observation-{action.sequence}"
    name = f"Observation {index}"
    executable = _recorded_executable(action)
    exe_name = Path(executable).name.lower() if executable else ""
    if action.source_event is RecordedEventKind.WINDOW_OPEN:
        if executable is None:
            return WorkflowStep(
                step_id,
                name,
                StepKind.REPORT,
                f"{action.description} (executable path not recorded)",
            )
        if exe_name in OS_SHELL_PROCESSES:
            return WorkflowStep(
                step_id,
                name,
                StepKind.REPORT,
                f"{action.description} (OS shell process ignored for application lifecycle)",
            )
        if executable not in launched:
            launched.add(executable)
            return WorkflowStep(
                step_id,
                f"Open {Path(executable).stem}",
                StepKind.LAUNCH_APPLICATION,
                f"Launch {Path(executable).stem}.",
                target=json.dumps({"executable": executable}),
            )
        return WorkflowStep(
            step_id,
            name,
            StepKind.REPORT,
            f"{action.description} The application is already part of this draft.",
        )
    if action.source_event is RecordedEventKind.WINDOW_CLOSE:
        if executable is None:
            return WorkflowStep(
                step_id,
                name,
                StepKind.REPORT,
                f"{action.description} (executable path not recorded)",
            )
        if exe_name in OS_SHELL_PROCESSES:
            return WorkflowStep(
                step_id,
                name,
                StepKind.REPORT,
                f"{action.description} (OS shell process ignored for application lifecycle)",
            )
        if executable in launched:
            return WorkflowStep(
                step_id,
                f"Close {Path(executable).stem}",
                StepKind.CLOSE_APPLICATION,
                f"Close {Path(executable).stem}.",
                target=json.dumps({"executable": executable}),
            )
        return WorkflowStep(
            step_id,
            name,
            StepKind.REPORT,
            (
                f"{action.description} This draft does not launch "
                f"{Path(executable).stem}, so nothing is allowed to close it."
            ),
        )
    if action.source_event is RecordedEventKind.WINDOW_TITLE_CHANGED:
        # A title change is the application reacting to the user's own typing,
        # not a step the user took. It stays in the recorded evidence but never
        # becomes a step, so a draft reads as the task, not as a log.
        return None
    if action.source_event is RecordedEventKind.WINDOW_FOCUS:
        focus_step = _semantic_focus_step(action, step_id)
        if focus_step is not None:
            return focus_step
    if action.source_event is RecordedEventKind.SCROLL:
        scroll_step = _semantic_scroll_step(action, step_id)
        if scroll_step is not None:
            return scroll_step
    if action.source_event is RecordedEventKind.MOUSE_CLICK:
        if action.button is MouseButton.MIDDLE:
            return _middle_click_report(action, step_id, name)
        element = getattr(action, "element", None)
        auto_id = getattr(element, "automation_id", None) or ""
        if auto_id.strip() == "Close" and executable in launched:
            return WorkflowStep(step_id, name, StepKind.REPORT, action.description)
        click_step = _semantic_click_step(action, step_id, name)
        if click_step is not None:
            return click_step
    if action.source_event is RecordedEventKind.TEXT_INPUT:
        type_step = _semantic_type_step(action, step_id, name)
        if type_step is not None:
            return type_step
    if action.source_event is RecordedEventKind.KEY_PRESS:
        shortcut_step = _semantic_shortcut_step(action, step_id, name)
        if shortcut_step is not None:
            return shortcut_step
        keys_step = _semantic_press_keys_step(action, step_id)
        if keys_step is not None:
            return keys_step
    return WorkflowStep(step_id, name, StepKind.REPORT, action.description)


def _element_target_dict(element: UIElementInfo) -> dict[str, str] | None:
    """Build a validated UIA element selector dict from element identity fields."""
    auto_id = (element.automation_id or "").strip()
    cls_name = (element.class_name or "").strip()
    elem_name = (element.name or "").strip()
    if not auto_id and not cls_name and not elem_name:
        return None
    result: dict[str, str] = {}
    if auto_id:
        result["automation_id"] = auto_id
    if element.control_type and element.control_type.strip():
        result["control_type"] = element.control_type.strip()
    if cls_name:
        result["class_name"] = cls_name
    if not auto_id and elem_name:
        result["name"] = elem_name
    return result


def _focus_target(action: RawDraftAction) -> dict[str, str] | None:
    """Build the flat focus target, or refuse when no window identity exists."""
    title = (getattr(action, "window_title", None) or "").strip()
    process_name = (getattr(action, "process_name", None) or "").strip()
    target: dict[str, str] = {}
    if title:
        target["title"] = title
    if process_name:
        target["process_name"] = process_name
    return target or None


def _semantic_focus_step(action: RawDraftAction, step_id: str) -> WorkflowStep | None:
    """Convert a recorded focus change into a read-only FOCUS_WINDOW step."""
    target = _focus_target(action)
    if target is None:
        return None
    label = target.get("title") or target["process_name"]
    return WorkflowStep(
        step_id,
        f"Focus {label}"[:80],
        StepKind.FOCUS_WINDOW,
        action.description,
        target=json.dumps(target),
        descriptor=descriptor_from_event(action),
        safety=classify_safety(action),
    )


def _middle_click_report(action: RawDraftAction, step_id: str, fallback_name: str) -> WorkflowStep:
    """Keep a middle-click visible for review without proposing a replay."""
    return WorkflowStep(
        step_id,
        fallback_name,
        StepKind.REPORT,
        (
            f"{action.description} Middle-click is recorded as an observation only; "
            "Once will not replay it."
        )[:500],
        descriptor=descriptor_from_event(action),
        safety=classify_safety(action),
    )


def _semantic_scroll_step(action: RawDraftAction, step_id: str) -> WorkflowStep | None:
    """Convert a bounded vertical scroll with a resolvable element into a step."""
    window_title = (getattr(action, "window_title", None) or "").strip()
    element = getattr(action, "element", None)
    direction = getattr(action, "scroll_direction", None)
    direction_text = str(getattr(direction, "value", direction or "")).strip().casefold()
    notches = getattr(action, "scroll_notches", 0)
    if (
        not window_title
        or not isinstance(element, UIElementInfo)
        or direction_text not in {"up", "down"}
        or not isinstance(notches, int)
        or isinstance(notches, bool)
        or not MIN_SCROLL_NOTCHES <= notches <= MAX_SCROLL_NOTCHES
    ):
        return None
    elem_dict = _element_target_dict(element)
    if elem_dict is None:
        return None
    return WorkflowStep(
        step_id,
        f"Scroll {direction_text} {notches}"[:80],
        StepKind.SCROLL_UI_ELEMENT,
        action.description,
        target=json.dumps(
            {
                "window": {"title": window_title},
                "element": elem_dict,
                "direction": direction_text,
                "notches": notches,
            }
        ),
        descriptor=descriptor_from_event(action),
        safety=classify_safety(action),
    )


def _semantic_click_step(
    action: RawDraftAction, step_id: str, fallback_name: str
) -> WorkflowStep | None:
    """Convert a UIA-identified control click into its exact click kind."""
    window_title = (getattr(action, "window_title", None) or "").strip()
    element = getattr(action, "element", None)
    if not window_title or not isinstance(element, UIElementInfo):
        return None
    if element.control_type not in _CLICKABLE_CONTROLS:
        return None
    elem_dict = _element_target_dict(element)
    if elem_dict is None:
        return None
    if element.control_type in ("CheckBox", "RadioButton"):
        interaction = "toggle"
    elif element.control_type in ("ListItem", "TabItem", "TreeItem"):
        interaction = "select"
    else:
        interaction = "invoke"
    if action.click_count == 2:
        kind = StepKind.DOUBLE_CLICK_UI_ELEMENT
        verb = "Double-click"
    elif action.button is MouseButton.RIGHT:
        kind = StepKind.RIGHT_CLICK_UI_ELEMENT
        verb = "Right-click"
    else:
        kind = StepKind.CLICK_UI_ELEMENT
        verb = "Click"
    auto_id = (element.automation_id or "").strip()
    label = (element.name or element.automation_id or element.class_name or "control").strip()
    close_keywords = ("close", "fermer", "fermer paramètres", "fermer la fenêtre")
    if auto_id == "Close" or label.lower() in close_keywords:
        step_name = f"Close {window_title}"
    else:
        step_name = f"{verb} {label}"[:80] if label else fallback_name
    target = json.dumps(
        {
            "window": {"title": window_title},
            "element": elem_dict,
            "interaction": interaction,
        }
    )
    return WorkflowStep(
        step_id,
        step_name,
        kind,
        f"{verb} {element.control_type} '{label}' in {window_title}."[:500],
        target=target,
        descriptor=descriptor_from_event(action),
        safety=classify_safety(action),
    )


def _semantic_type_step(
    action: RawDraftAction, step_id: str, fallback_name: str
) -> WorkflowStep | None:
    """Convert non-password UIA text entry into TYPE_TEXT."""
    window_title = (getattr(action, "window_title", None) or "").strip()
    element = getattr(action, "element", None)
    text = getattr(action, "text", None)
    if (
        not window_title
        or not isinstance(element, UIElementInfo)
        or element.is_password
        or element.control_type not in _TEXT_CONTROLS
        or not isinstance(text, str)
        or not text
    ):
        return None
    elem_dict = _element_target_dict(element)
    if elem_dict is None:
        return None
    bounded_text = text[:500]
    label = (element.name or element.automation_id or element.control_type or "field").strip()
    step_name = f"Type in {label}"[:80] if label else fallback_name
    target = json.dumps(
        {
            "window": {"title": window_title},
            "element": elem_dict,
            "text": bounded_text,
        }
    )
    return WorkflowStep(
        step_id,
        step_name,
        StepKind.TYPE_TEXT,
        f"Enter text into '{label}' in {window_title}."[:500],
        target=target,
        descriptor=descriptor_from_event(action),
        safety=classify_safety(action),
    )


def _recorded_shortcut_key(action: RawDraftAction) -> str | None:
    """Return the allowlisted shortcut spelling from v1 or v2 event fields.

    v1 stored ``key="ctrl+s"``. v2 stores ``key="s", modifiers=("ctrl",)`` or
    ``key_name="enter"``. Both shapes must produce the same replayable step.
    """
    raw_key = getattr(action, "key", None)
    raw_name = getattr(action, "key_name", None)
    raw = raw_name if isinstance(raw_name, str) and raw_name.strip() else raw_key
    base = raw.strip().casefold() if isinstance(raw, str) else ""
    if not base:
        return None
    raw_modifiers = getattr(action, "modifiers", ()) or ()
    modifiers = tuple(
        name.casefold()
        for name in raw_modifiers
        if isinstance(name, str) and name.casefold() in {"ctrl", "alt", "shift"}
    )
    if modifiers:
        ordered = tuple(name for name in ("ctrl", "alt", "shift") if name in modifiers)
        candidate = "+".join((*ordered, base))
    else:
        candidate = base
    return candidate if candidate in ALLOWED_SHORTCUTS else None


def _semantic_shortcut_step(
    action: RawDraftAction, step_id: str, fallback_name: str
) -> WorkflowStep | None:
    """Convert an allowlisted shortcut in a known window into PRESS_SHORTCUT."""
    window_title = (getattr(action, "window_title", None) or "").strip()
    key = _recorded_shortcut_key(action)
    if not window_title or key is None:
        return None
    step_name = f"Press {key.upper()}"[:80] if key else fallback_name
    target = json.dumps(
        {
            "window": {"title": window_title},
            "keys": key,
        }
    )
    return WorkflowStep(
        step_id,
        step_name,
        StepKind.PRESS_SHORTCUT,
        f"Send shortcut {key} to {window_title}."[:500],
        target=target,
        descriptor=descriptor_from_event(action),
        safety=classify_safety(action),
    )


def _recorded_key_combination(action: RawDraftAction) -> str | None:
    """Return a valid expanded key combination, or ``None`` when it is refused.

    v1 may store the whole combination in ``key``; v2 stores the base key and
    separate modifiers. The engine owns the key grammar and refusal list, so
    this function only normalises what the recorder captured before handing it
    to the same validator that will check the step.
    """
    raw_key = getattr(action, "key_name", None)
    if not isinstance(raw_key, str) or not raw_key.strip():
        raw_key = getattr(action, "key", None)
    if not isinstance(raw_key, str) or not raw_key.strip():
        return None
    parts = raw_key.strip().casefold().split("+")
    base = parts[-1]
    embedded = parts[:-1]
    if any(modifier not in ALLOWED_KEY_MODIFIERS for modifier in embedded):
        return None
    raw_modifiers = getattr(action, "modifiers", ()) or ()
    modifiers: list[str] = []
    for name in raw_modifiers:
        if not isinstance(name, str) or name.casefold() not in ALLOWED_KEY_MODIFIERS:
            return None
        modifiers.append(name.casefold())
    all_modifiers = (*embedded, *modifiers)
    if len(set(all_modifiers)) != len(all_modifiers):
        return None
    ordered = tuple(name for name in ("ctrl", "alt", "shift") if name in all_modifiers)
    candidate = "+".join((*ordered, base)) if ordered else base
    canonical = "+".join([*sorted(ordered), base])
    refused = {
        "+".join([*sorted(combination.split("+")[:-1]), combination.split("+")[-1]])
        for combination in REFUSED_KEY_COMBINATIONS
    }
    if candidate in REFUSED_KEY_COMBINATIONS or canonical in refused:
        return None
    if base not in ALLOWED_KEY_NAMES and not (len(base) == 1 and base.isascii() and base.isalnum()):
        return None
    return candidate


def _semantic_press_keys_step(action: RawDraftAction, step_id: str) -> WorkflowStep | None:
    """Convert an expanded recorded key press into PRESS_KEYS."""
    window_title = (getattr(action, "window_title", None) or "").strip()
    keys = _recorded_key_combination(action)
    if not window_title or keys is None:
        return None
    return WorkflowStep(
        step_id,
        f"Press {keys.upper()}"[:80],
        StepKind.PRESS_KEYS,
        f"Press {keys} in {window_title}."[:500],
        target=json.dumps({"window": {"title": window_title}, "keys": keys}),
        descriptor=descriptor_from_event(action),
        safety=classify_safety(action),
    )
