"""Raw, non-runnable drafts derived from recorded observations."""

from __future__ import annotations

from dataclasses import dataclass

from .models import (
    MouseButton,
    RecordedEvent,
    RecordedEventKind,
    Recording,
    ScrollDirection,
    UIElementInfo,
)

_MODIFIER_LABELS = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift"}


@dataclass(frozen=True)
class RawDraftAction:
    """An observed action that still requires analysis and user approval."""

    sequence: int
    description: str
    source_event: RecordedEventKind
    process_name: str | None = None
    window_title: str | None = None
    executable_path: str | None = None
    executable_sha256: str | None = None
    element: UIElementInfo | None = None
    key: str | None = None
    text: str | None = None
    button: MouseButton | None = None
    click_count: int = 1
    scroll_direction: ScrollDirection | None = None
    scroll_notches: int = 0
    modifiers: tuple[str, ...] = ()
    key_name: str | None = None
    x: int | None = None
    y: int | None = None


@dataclass(frozen=True)
class RawDraft:
    """A deterministic observation summary, not an executable workflow."""

    recording_id: str
    actions: tuple[RawDraftAction, ...]


def build_raw_draft(recording: Recording) -> RawDraft:
    """Convert a redacted event log into a stable, reviewable raw draft."""
    actions = tuple(
        RawDraftAction(
            sequence=event.sequence,
            description=_describe(event),
            source_event=event.kind,
            process_name=event.process_name,
            window_title=event.window_title,
            executable_path=event.executable_path,
            executable_sha256=event.executable_sha256,
            element=event.element,
            key=event.key,
            text=event.text,
            button=event.button,
            click_count=event.click_count,
            scroll_direction=event.scroll_direction,
            scroll_notches=event.scroll_notches,
            modifiers=event.modifiers,
            key_name=event.key_name,
            x=event.x,
            y=event.y,
        )
        for event in recording.events
    )
    return RawDraft(recording.recording_id, actions)


def _element_label(event: RecordedEvent) -> str | None:
    """Return a readable element name, or None when only a position is known."""
    if event.element is None:
        return None
    label = (
        event.element.name or event.element.automation_id or event.element.class_name or ""
    ).strip()
    if not label:
        return None
    control = (event.element.control_type or "element").strip().casefold()
    return f"'{label}' {control}"


def _key_label(key: str) -> str:
    """Spell one key the way a person would say it in a review sentence."""
    if key.startswith("arrow") and key[5:] in {"up", "down", "left", "right"}:
        return f"{key[5:].capitalize()} arrow"
    if len(key) == 1 and key.isalnum():
        return key.upper()
    if key.startswith("f") and key[1:].isdigit():
        return key.upper()
    return key.replace("_", " ").capitalize()


def _key_sentence(event: RecordedEvent) -> str:
    key = event.key_name or event.key or ""
    modifiers = tuple(_MODIFIER_LABELS.get(name, name.title()) for name in event.modifiers)
    pressed = "+".join((*modifiers, _key_label(key))) if key else "a key"
    where = f" in {event.window_title}" if event.window_title else ""
    return f"Press {pressed}{where}."


def _describe(event: RecordedEvent) -> str:
    if event.kind is RecordedEventKind.MOUSE_CLICK:
        label = _element_label(event)
        where = f" in {event.window_title}" if event.window_title else ""
        if event.click_count == 2:
            action = "Double-click"
        elif event.button is MouseButton.RIGHT:
            action = "Right-click"
        elif event.button is MouseButton.MIDDLE:
            action = "Middle-click"
        else:
            action = "Click"
        if label is not None:
            return f"{action} the {label}{where}."
        return f"{action} at ({event.x}, {event.y}){where}."
    if event.kind is RecordedEventKind.SCROLL:
        direction = event.scroll_direction.value.casefold() if event.scroll_direction else "unknown"
        label = _element_label(event)
        over = f" over the {label}" if label is not None else ""
        where = f" in {event.window_title}" if event.window_title else ""
        noun = "notch" if event.scroll_notches == 1 else "notches"
        return f"Scroll {direction} {event.scroll_notches} {noun}{over}{where}."
    if event.kind is RecordedEventKind.KEY_PRESS:
        if event.key or event.key_name:
            return _key_sentence(event)
        return "Key press observed."
    if event.kind is RecordedEventKind.TEXT_INPUT:
        if event.text is None:
            return "Text input observed."
        if event.window_title:
            return f"Text input in {event.window_title}: '{event.text[:60]}'."
        return "Non-password text input observed."
    if event.kind is RecordedEventKind.WINDOW_OPEN:
        title = event.window_title or "untitled window"
        who = event.process_name or "an application"
        return f"A {who} window opened: {title}."
    if event.kind is RecordedEventKind.WINDOW_CLOSE:
        title = event.window_title or "untitled window"
        who = event.process_name or "an application"
        return f"The {who} window closed: {title}."
    if event.kind is RecordedEventKind.WINDOW_TITLE_CHANGED:
        title = event.window_title or "untitled window"
        who = event.process_name or "an application"
        return f"The {who} window title changed to: {title}."
    if event.kind is RecordedEventKind.WINDOW_FOCUS:
        title = event.window_title or "untitled window"
        return f"Switch to the '{title}' window."
    return f"Window focus observed: {event.window_title or 'unknown window'}."
