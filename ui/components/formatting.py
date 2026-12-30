"""Presentation formatting shared by the activity, home, and editor pages.

These helpers are pure functions: no widget access, no time or locale
guesswork beyond an optional injected ``now`` so tests stay deterministic.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date, datetime

#: Human labels and chip kinds for workflow run statuses.
_STATUS_DISPLAY: dict[str, tuple[str, str]] = {
    "SUCCEEDED": ("Succeeded", "ok"),
    "PARTIALLY_PERFORMED": ("Partly performed", "warn"),
    # A run that only looked and reported: finished, not an error (see
    # docs/contracts/run-outcomes.md).
    "OBSERVATION_ONLY": ("Observation only — nothing was performed", "neutral"),
    "FAILED": ("Failed", "fail"),
    "CANCELLED": ("Cancelled", "neutral"),
    "RUNNING": ("Running…", "warn"),
    "INTERRUPTED": ("Interrupted", "warn"),
    "COMPLETED": ("Completed", "ok"),
}


def status_display(raw: str, results: Iterable[object] | None = None) -> tuple[str, str]:
    """Return ``(human label, chip kind)`` for a raw run status string."""
    if raw == "PARTIALLY_PERFORMED" and results is not None:
        items = tuple(results)
        done = sum(
            1
            for r in items
            if getattr(getattr(r, "status", None), "value", "") in ("SUCCEEDED", "VERIFIED")
        )
        return (f"{done} of {len(items)} steps ran", "warn")
    return _STATUS_DISPLAY.get(raw, (raw or "Unknown", "neutral"))


def failure_reason(results: Iterable[object] | None) -> str:
    """Return a concise single-line failure reason from the first failed step."""
    if results is None:
        return ""
    for item in results:
        status_val = getattr(getattr(item, "status", None), "value", "")
        if status_val == "FAILED":
            msg = " ".join(str(getattr(item, "message", "") or "").split())
            if msg:
                return msg if len(msg) <= 120 else msg[:117] + "..."
    return ""


def friendly_run_name(service: object | None, workflow_id: str) -> str:
    """Return a human-readable automation name for a run, never a raw ID if avoidable."""
    if service is not None:
        saved_name = getattr(service, "workflow_name", lambda _wid: None)(workflow_id)
        if isinstance(saved_name, str) and saved_name.strip():
            return saved_name.strip()
    if workflow_id.startswith("recording-"):
        return "Recorded automation"
    return workflow_id


_ACTION_LABELS: dict[str, str] = {
    "LAUNCH_APPLICATION": "Open app",
    "CLOSE_APPLICATION": "Close app",
    "CLICK_UI_ELEMENT": "Click element",
    "DOUBLE_CLICK_UI_ELEMENT": "Double-click",
    "RIGHT_CLICK_UI_ELEMENT": "Right-click",
    "SCROLL_UI_ELEMENT": "Scroll",
    "TYPE_TEXT": "Type text",
    "PRESS_SHORTCUT": "Press shortcut",
    "PRESS_KEYS": "Press keys",
    "FOCUS_WINDOW": "Switch window",
    "WAIT_WINDOW": "Wait for window",
    "INSPECT_WINDOW": "Check window",
    "INSPECT_UI_ELEMENT": "Check element",
    "INSPECT_PATH": "Check file or folder",
    "VERIFY_PATH_EXISTS": "Verify file exists",
    "VERIFY_FILE_TEXT": "Verify file text",
    "LAUNCH_BROWSER": "Open browser",
    "NAVIGATE_BROWSER": "Go to page",
    "INSPECT_PAGE": "Check page",
    "FIND_PAGE_ELEMENT": "Find page element",
    "INTERACT_PAGE_ELEMENT": "Click page element",
    "WAIT_PAGE": "Wait for page",
    "REPORT": "Note",
    "FAIL": "Stop on error",
}

_DEBUG_SUFFIXES = (
    " (OS shell process ignored for application lifecycle)",
    " (Window title change observation; not an application close)",
    " (executable path not recorded)",
)

#: Retry bookkeeping the engine appends to a message; it is not user-facing.
_ATTEMPT_SUFFIX = re.compile(r"\s*after \d+ attempt(?:\(s\)|s)?\.?\s*$")


_STEP_STATUS_LABELS: dict[str, str] = {
    "SUCCEEDED": "Done",
    "VERIFIED": "Verified",
    "FAILED": "Failed",
    "SKIPPED": "Skipped",
    "CANCELLED": "Cancelled",
    "OBSERVED": "Note only",
    "RUNNING": "Running",
    "PENDING": "Pending",
}


def friendly_step_status(raw: str) -> str:
    """Return a plain-English label for an internal StepStatus value."""
    return _STEP_STATUS_LABELS.get(raw, raw.replace("_", " ").capitalize())


def friendly_action_label(kind_value: str) -> str:
    """Map an internal StepKind string to a plain-English action label."""
    return _ACTION_LABELS.get(kind_value, kind_value.replace("_", " ").capitalize())


def strip_observation_prefix(text: str) -> str:
    """Remove internal 'Observation N' / 'Observation N:' prefixes from copy."""
    import re

    cleaned = re.sub(r"^Observation\s+\d+\s*:?\s*", "", text.strip())
    return cleaned


def clean_step_message(message: str) -> str:
    """Remove internal debug suffixes and normalize single quotes to double quotes."""
    cleaned = message.strip()
    for suffix in _DEBUG_SUFFIXES:
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)].rstrip()
    cleaned = _ATTEMPT_SUFFIX.sub("", cleaned).rstrip()
    if cleaned and not cleaned.endswith((".", "!", "?")):
        cleaned += "."
    # Show captured UI text in double quotes so it reads as data, not UI copy.
    cleaned = re.sub(r"'([^']+)'", r'"\1"', cleaned)
    return cleaned


# A malformed target payload is expected input for a recorder draft.
_TARGET_PARSE_ERRORS = (TypeError, ValueError)


def _executable_stem(executable: str) -> str:
    """The application name from a POSIX or Windows path on any host OS."""
    from pathlib import Path, PureWindowsPath

    if "\\" in executable or (len(executable) > 1 and executable[1] == ":"):
        return PureWindowsPath(executable).stem
    return Path(executable).stem


def friendly_step_display(step: object) -> tuple[str, str, str]:
    """Return ``(friendly_title, action_label, clean_description)`` for a WorkflowStep."""
    import json
    from pathlib import Path

    kind_val = getattr(getattr(step, "kind", None), "value", str(getattr(step, "kind", "")))
    action_label = friendly_action_label(kind_val)
    raw_name = strip_observation_prefix(str(getattr(step, "name", "") or ""))
    raw_msg = clean_step_message(str(getattr(step, "message", "") or ""))
    target_raw = getattr(step, "target", None)

    title = raw_name
    if not title:
        if target_raw:
            try:
                target = json.loads(target_raw)
                if kind_val in ("LAUNCH_APPLICATION", "CLOSE_APPLICATION") and target.get(
                    "executable"
                ):
                    verb = "Open" if kind_val == "LAUNCH_APPLICATION" else "Close"
                    title = f'{verb} "{Path(target["executable"]).stem}"'
                elif kind_val == "CLICK_UI_ELEMENT" and isinstance(target.get("element"), dict):
                    elem = target["element"]
                    label = elem.get("name") or elem.get("automation_id") or "button"
                    title = f'Click "{label}"'
                elif kind_val == "TYPE_TEXT":
                    title = "Type text"
                elif kind_val == "PRESS_SHORTCUT" and target.get("keys"):
                    title = f'Press "{target["keys"]}"'
            except _TARGET_PARSE_ERRORS:
                pass
        if not title:
            title = raw_msg or action_label

    # Format Click/Close names so captured UI labels sit in quotes
    if title.startswith("Click ") and not title.startswith('Click "'):
        title = f'Click "{title[6:]}"'
    elif title.startswith("Close ") and not title.startswith('Close "'):
        title = f'Close "{title[6:]}"'

    return title, action_label, raw_msg


#: Desktop steps that target one control, so their saved identity matters.
_ELEMENT_STEP_KINDS = frozenset(
    {
        "CLICK_UI_ELEMENT",
        "DOUBLE_CLICK_UI_ELEMENT",
        "RIGHT_CLICK_UI_ELEMENT",
        "SCROLL_UI_ELEMENT",
        "TYPE_TEXT",
    }
)


def _target_mapping(step: object) -> dict:
    """Parse a step target for presentation, returning {} on malformed input."""
    import json

    raw = getattr(step, "target", None)
    if not isinstance(raw, str) or not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except _TARGET_PARSE_ERRORS:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _plain_element(element: object) -> str:
    """Name a control without exposing an automation ID or raw target JSON."""
    if not isinstance(element, dict):
        return "the recorded control"
    kind = element.get("control_type")
    kind_text = (
        kind.replace("_", " ").strip().lower()
        if isinstance(kind, str) and kind.strip()
        else "control"
    )
    name = element.get("name")
    if isinstance(name, str) and name.strip():
        return f'the "{name.strip()}" {kind_text}'
    return f"the recorded {kind_text}"


def _plain_window(window: object) -> str:
    """Name a window by title, or say it is the recorded window."""
    if isinstance(window, dict):
        title = window.get("title")
        if isinstance(title, str) and title.strip():
            return f'"{title.strip()}"'
    return "the recorded window"


#: Plain words for target clues. The raw enum names never reach visible text.
_CLUE_WORDS: dict[str, str] = {
    "NAME": "name",
    "ROLE": "role",
    "LABEL_TEXT": "label",
    "CONTAINER_TEXT": "nearby text",
    "AUTOMATION_ID": "control id",
    "DOM_ID": "page id",
    "DOMAIN": "website",
    "PROCESS": "program",
    "ORDINAL": "position among matches",
    "POSITION": "screen position",
}

#: Title-case labels for describing one saved target in a sentence.
_CLUE_LABELS: dict[str, str] = {
    "NAME": "Name",
    "ROLE": "Role",
    "LABEL_TEXT": "Label",
    "CONTAINER_TEXT": "Nearby text",
    "AUTOMATION_ID": "Control id",
    "DOM_ID": "Page id",
    "DOMAIN": "Website",
    "PROCESS": "Program",
    "ORDINAL": "Position among matches",
    "POSITION": "Screen position",
}

#: Clues a person reads as the control's own description.
_HUMAN_CLUE_KINDS: tuple[str, ...] = ("NAME", "LABEL_TEXT", "ROLE", "CONTAINER_TEXT")
_COMPARED_CLUE_KINDS: tuple[str, ...] = (
    "NAME",
    "ROLE",
    "LABEL_TEXT",
    "CONTAINER_TEXT",
    "AUTOMATION_ID",
)


def _parse_differed_clue(text: str) -> tuple[str, str, str | None, str | None] | None:
    """Split a resolver ``differed`` line without backtracking regexes.

    Returns ``(kind, "changed", before, after)`` or
    ``(kind, "missing", None, None)``; unrecognised text returns ``None``.
    """
    kind, separator, rest = text.partition(":")
    if not separator or not kind or any(ch != "_" and not "A" <= ch <= "Z" for ch in kind):
        return None
    rest = rest.strip()
    if rest == "not found":
        return kind, "missing", None, None
    marker = 'recorded "'
    if not rest.startswith(marker):
        return None
    before_and_after = rest[len(marker) :]
    if not before_and_after.endswith('"'):
        return None
    inner = before_and_after[:-1]
    search_end = len(inner)
    while True:
        index = inner.rfind('",', 0, search_end)
        if index < 0:
            return None
        found_rest = inner[index + 2 :].lstrip()
        if found_rest.startswith('found "'):
            return kind, "changed", inner[:index], found_rest[len('found "') :]
        search_end = index


def _clue_items(descriptor: object | None) -> list[tuple[str, str]]:
    """Return ``(raw kind, clean value)`` pairs, skipping empty clues."""
    items: list[tuple[str, str]] = []
    for clue in getattr(descriptor, "clues", ()) or ():
        kind = getattr(clue, "kind", "")
        raw_kind = str(getattr(kind, "value", kind) or "").strip().upper()
        value = " ".join(str(getattr(clue, "value", "") or "").split())
        if raw_kind and value:
            items.append((raw_kind, value))
    return items


def _short_value(value: str, limit: int = 100) -> str:
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def plain_target_description(
    descriptor: object | None, *, fallback: str = "the recorded target"
) -> str:
    """Describe a saved target in words, never as JSON or an enum name."""
    items = _clue_items(descriptor)
    if not items:
        return fallback
    human = [item for item in items if item[0] in _HUMAN_CLUE_KINDS]
    identifying = [
        item for item in items if item[0] in {"AUTOMATION_ID", "DOM_ID", "DOMAIN", "PROCESS"}
    ]
    chosen = human or identifying[:1] or items[:1]
    seen: set[tuple[str, str]] = set()
    pieces: list[str] = []
    for raw_kind, value in chosen:
        if (raw_kind, value) in seen:
            continue
        seen.add((raw_kind, value))
        label = _CLUE_LABELS.get(raw_kind, "Detail")
        pieces.append(f'{label}: "{_short_value(value)}"')
        if len(pieces) == 4:
            break
    return " · ".join(pieces) if pieces else fallback


def _join_words(words: list[str]) -> str:
    if not words:
        return ""
    if len(words) == 1:
        return words[0]
    if len(words) == 2:
        return f"{words[0]} and {words[1]}"
    return f"{', '.join(words[:-1])} and {words[-1]}"


def _strategy_words_from_resolution(resolution: object) -> list[str]:
    words: list[str] = []
    for kind in getattr(resolution, "strategy", ()) or ():
        raw_kind = str(getattr(kind, "value", kind) or "").strip().upper()
        word = _CLUE_WORDS.get(raw_kind)
        if word and word not in words:
            words.append(word)
    return words


def _strategy_words_from_descriptor(descriptor: object | None) -> list[str]:
    words: list[str] = []
    items = _clue_items(descriptor)
    for raw_kind, _value in items:
        if raw_kind not in _CLUE_WORDS or raw_kind in {"ORDINAL", "POSITION"}:
            continue
        word = _CLUE_WORDS[raw_kind]
        if word not in words:
            words.append(word)
    if words:
        return words
    for raw_kind, _value in items:
        word = _CLUE_WORDS.get(raw_kind)
        if word and word not in words:
            words.append(word)
    return words


def _differed_evidence(resolution: object) -> list[str]:
    lines: list[str] = []
    for raw_line in getattr(resolution, "differed", ()) or ():
        parsed = _parse_differed_clue(str(raw_line).strip())
        if parsed is None:
            continue
        kind, change, before, after = parsed
        word = _CLUE_WORDS.get(kind)
        if not word:
            continue
        if change == "changed":
            lines.append(f'The {word} changed from "{before}" to "{after}".')
        else:
            lines.append(f"The {word} was not found on the control.")
    return lines


def _descriptor_change_evidence(
    old_descriptor: object | None, new_descriptor: object | None
) -> list[str]:
    if old_descriptor is None or new_descriptor is None:
        return []
    old_values: dict[str, list[str]] = {}
    new_values: dict[str, list[str]] = {}
    for raw_kind, value in _clue_items(old_descriptor):
        old_values.setdefault(raw_kind, [])
        if value not in old_values[raw_kind]:
            old_values[raw_kind].append(value)
    for raw_kind, value in _clue_items(new_descriptor):
        new_values.setdefault(raw_kind, [])
        if value not in new_values[raw_kind]:
            new_values[raw_kind].append(value)
    lines: list[str] = []
    for raw_kind in _COMPARED_CLUE_KINDS:
        before = old_values.get(raw_kind, [])
        after = new_values.get(raw_kind, [])
        if not before or not after or before == after:
            continue
        word = _CLUE_WORDS[raw_kind]
        old_text = _short_value(", ".join(before))
        new_text = _short_value(", ".join(after))
        lines.append(f'The {word} changed from "{old_text}" to "{new_text}".')
    return lines


def plain_target_evidence(
    new_descriptor: object | None,
    old_descriptor: object | None = None,
    *,
    source: str | None = None,
    resolution: object | None = None,
) -> tuple[str, ...]:
    """Why a repaired target was used, in plain sentences.

    Uses the recorded resolution when a run still carries one, and otherwise
    derives the same plain facts from the saved target clues and the old/new
    target comparison. ``source`` is the saved target's origin.
    """
    lines: list[str] = []
    strategy_words = _strategy_words_from_resolution(resolution) if resolution is not None else []
    if not strategy_words:
        strategy_words = _strategy_words_from_descriptor(new_descriptor)
    if strategy_words:
        lines.append(f"Found by {_join_words(strategy_words)}.")
    changes: list[str] = []
    if resolution is not None:
        changes = _differed_evidence(resolution)
    if not changes:
        changes = _descriptor_change_evidence(old_descriptor, new_descriptor)
    lines.extend(changes[:4])
    if source in {"pick", "manual"} and new_descriptor is not None:
        lines.append("You chose this target.")
    return tuple(dict.fromkeys(line for line in lines if line))


def step_effect_sentence(step: object) -> str:
    """One plain sentence saying what a recorded step will do.

    The sentence is built from the saved target but never shows JSON, an
    automation ID, a step ID, or an enum name. Unknown shapes fall back to a
    neutral sentence rather than leaking the raw target.
    """
    kind_val = getattr(getattr(step, "kind", None), "value", str(getattr(step, "kind", "")))
    target = _target_mapping(step)
    element = _plain_element(target.get("element"))
    window = _plain_window(target.get("window"))

    if kind_val == "LAUNCH_APPLICATION":
        executable = target.get("executable")
        if isinstance(executable, str) and executable.strip():
            return f'It will open "{_executable_stem(executable)}".'
        return "It will open the recorded application."
    if kind_val == "CLOSE_APPLICATION":
        return "It will close the recorded application."
    if kind_val == "CLICK_UI_ELEMENT":
        return f"It will click {element} in {window}."
    if kind_val == "DOUBLE_CLICK_UI_ELEMENT":
        return f"It will double-click {element} in {window}."
    if kind_val == "RIGHT_CLICK_UI_ELEMENT":
        return f"It will right-click {element} in {window}."
    if kind_val == "SCROLL_UI_ELEMENT":
        direction = target.get("direction")
        notches = target.get("notches")
        if (
            direction in {"up", "down"}
            and isinstance(notches, int)
            and not isinstance(notches, bool)
        ):
            noun = "notch" if notches == 1 else "notches"
            return f"It will scroll {direction} {notches} {noun} in {element}."
        return f"It will scroll {element}."
    if kind_val == "TYPE_TEXT":
        return f"It will type the recorded text into {element} in {window}."
    if kind_val in {"PRESS_SHORTCUT", "PRESS_KEYS"}:
        keys = target.get("keys")
        if isinstance(keys, str) and keys.strip():
            return f'It will press "{keys.strip()}" in {window}.'
        return "It will press the recorded keys."
    if kind_val == "FOCUS_WINDOW":
        title = target.get("title")
        if isinstance(title, str) and title.strip():
            return f'It will switch to "{title.strip()}".'
        return "It will switch to the recorded application."
    if kind_val == "WAIT_WINDOW":
        return f"It will wait for {window} to appear."
    if kind_val == "REPORT":
        return "It will keep a note for context; nothing is performed."
    if kind_val == "FAIL":
        return "It will stop and show the recorded message."
    if kind_val == "INSPECT_WINDOW":
        return f"It will check that {window} is open."
    if kind_val in {"INSPECT_UI_ELEMENT", "INSPECT_PAGE", "FIND_PAGE_ELEMENT"}:
        return "It will check the recorded element without changing it."
    if kind_val in {"INSPECT_PATH", "VERIFY_PATH_EXISTS", "VERIFY_FILE_TEXT"}:
        return "It will check the recorded file or folder without changing it."
    if kind_val == "LAUNCH_BROWSER":
        return "It will open the browser."
    if kind_val == "NAVIGATE_BROWSER":
        return "It will open the recorded page."
    if kind_val == "INTERACT_PAGE_ELEMENT":
        return "It will click the recorded page element."
    return "Once will perform this recorded step."


def step_review_notes(step: object, *, replayable: bool | None = None) -> tuple[str, ...]:
    """Honesty marks a reviewer must see beside a recorded step.

    A step Once cannot repeat is marked as an observation. A replayable step
    without a saved identity descriptor is marked as position-only, because
    its target may not survive a layout or theme change.
    """
    if replayable is False:
        return ("Once recorded this but cannot repeat it.",)
    kind_val = getattr(getattr(step, "kind", None), "value", str(getattr(step, "kind", "")))
    if kind_val in _ELEMENT_STEP_KINDS:
        descriptor = getattr(step, "descriptor", None)
        clues = getattr(descriptor, "clues", ()) if descriptor is not None else ()
        if not clues:
            return (
                "Once will find this control by its position. It may not survive a layout change.",
            )
    return ()


def run_status_display(run: object) -> tuple[str, str]:
    """Return ``(human label, chip kind)`` for a WorkflowRun object."""
    status_value = getattr(getattr(run, "status", None), "value", "Unknown")
    return status_display(status_value, getattr(run, "results", None))


def human_timestamp(value: datetime | None, now: datetime | None = None) -> str:
    """Render a timestamp for humans: "today at 10:04" or "01 Jan 2025, 09:30"."""
    if value is None:
        return ""
    local = value.astimezone()
    reference = (now or datetime.now()).astimezone().date()
    if local.date() == reference:
        return local.strftime("today at %H:%M")
    return local.strftime("%d %b %Y, %H:%M")


def human_duration(started_at: datetime | None, finished_at: datetime | None) -> str:
    """Elapsed time of one run, in words a person can read at a glance."""
    if started_at is None or finished_at is None:
        return ""
    seconds = max(0.0, (finished_at - started_at).total_seconds())
    if seconds < 1:
        return "under a second"
    if seconds < 60:
        return f"{seconds:.1f} seconds"
    minutes, rest = divmod(int(seconds), 60)
    if minutes < 60:
        return f"{minutes} min {rest} s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min"


def friendly_or_id(name: str | None, workflow_id: str, today: date | None = None) -> str:
    """Prefer a workflow's saved name; fall back to its raw identifier."""
    cleaned = (name or "").strip()
    return cleaned if cleaned else workflow_id


#: Names that carry no information: a saved draft or an untouched editor name.
GENERIC_AUTOMATION_NAMES: frozenset[str] = frozenset(
    {
        "",
        "automation",
        "new automation",
        "untitled",
        "untitled automation",
        "recorded task draft",
        "recorded automation",
        "draft",
    }
)


def is_generic_automation_name(name: str | None) -> bool:
    """True when a saved name says nothing about what the automation does."""
    return (name or "").strip().casefold() in GENERIC_AUTOMATION_NAMES


def _meaningful_phrases(steps: Iterable[object]) -> list[str]:
    """Short verb phrases for the steps that actually act on the desktop."""
    import json

    phrases: list[str] = []
    for step in steps:
        kind_val = getattr(getattr(step, "kind", None), "value", "")
        if kind_val in ("REPORT", "FAIL"):
            continue
        target_raw = getattr(step, "target", None)
        executable = ""
        if target_raw:
            try:
                target = json.loads(target_raw)
            except _TARGET_PARSE_ERRORS:
                target = {}
            if isinstance(target, dict) and target.get("executable"):
                executable = _executable_stem(str(target["executable"]))
        if kind_val == "LAUNCH_APPLICATION" and executable:
            phrases.append(f"Open {executable}")
        elif kind_val == "CLOSE_APPLICATION":
            continue  # closing is the end of the story, not its name
        elif kind_val == "TYPE_TEXT":
            phrases.append("type text")
        elif kind_val == "CLICK_UI_ELEMENT":
            title = friendly_step_display(step)[0]
            phrases.append(title[0].lower() + title[1:])
        elif kind_val == "PRESS_SHORTCUT":
            phrases.append("press a shortcut")
        elif kind_val == "LAUNCH_BROWSER":
            phrases.append("open the browser")
        elif kind_val == "NAVIGATE_BROWSER":
            phrases.append("open a page")
        else:
            title = friendly_step_display(step)[0]
            if title:
                phrases.append(title[0].lower() + title[1:])
        if len(phrases) == 2:
            break
    return phrases


def derived_automation_title(steps: Iterable[object]) -> str:
    """Name an automation after what it does: "Open Notepad, type text".

    Used when the saved name is generic, so a list of drafts reads as real
    tasks instead of a column of "New automation" rows.
    """
    phrases = _meaningful_phrases(steps)
    if not phrases:
        return ""
    title = ", ".join(phrases)
    return title if len(title) <= 80 else title[:77] + "..."


def automation_display_name(
    saved_name: str | None,
    steps: Iterable[object] | None = None,
    *,
    fallback: str = "",
) -> str:
    """The name a person should see: saved name, else derived, else fallback."""
    cleaned = (saved_name or "").strip()
    if cleaned and not is_generic_automation_name(cleaned):
        return cleaned
    if steps is not None:
        derived = derived_automation_title(steps)
        if derived:
            return derived
    return cleaned or fallback
