"""Local JSON recording storage with explicit deletion."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from engine.errors import WorkflowValidationError
from engine.fs import atomic_write_text

from .models import (
    RECORDING_SCHEMA_VERSION,
    MouseButton,
    RecordedEvent,
    RecordedEventKind,
    Recording,
    ScrollDirection,
    UIElementInfo,
)
from .redaction import redact_events


def _button(value: object) -> MouseButton | None:
    """Read a stored mouse button, refusing unknown values."""
    return MouseButton(value) if value is not None else None


def _scroll_direction(value: object) -> ScrollDirection | None:
    """Read a stored scroll direction, refusing unknown values."""
    return ScrollDirection(value) if value is not None else None


def _modifiers(value: object) -> tuple[str, ...]:
    """Read stored modifier names, refusing anything but a list of names."""
    if value is None:
        return ()
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError("modifiers must be a list of names")
    return tuple(value)


def _count(value: object, default: int) -> int:
    """Read a stored integer count, refusing non-integers."""
    if value is None:
        return default
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("count must be an integer")
    return value


class RecordingStore:
    """Persist redacted recording event logs below an explicit local directory."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._directory.mkdir(parents=True, exist_ok=True)

    def _path_for(self, recording_id: str) -> Path:
        """Resolve one recording file, refusing names that leave the folder."""
        if (
            not recording_id
            or recording_id in {".", ".."}
            or "/" in recording_id
            or "\\" in recording_id
            or Path(recording_id).name != recording_id
        ):
            raise WorkflowValidationError("Recording name is not valid.")
        directory = self._directory.resolve()
        candidate = (self._directory / f"{recording_id}.json").resolve()
        if not candidate.is_relative_to(directory):
            raise WorkflowValidationError("Recording is not stored in the Once data folder.")
        return candidate

    def save(self, recording: Recording) -> Path:
        """Redact and save one recording as UTF-8 JSON in the current schema."""
        safe = Recording(
            recording.recording_id,
            recording.started_at_ns,
            redact_events(recording.events),
            schema_version=RECORDING_SCHEMA_VERSION,
        )
        path = self._path_for(safe.recording_id)
        payload = {
            "schema_version": safe.schema_version,
            "recording_id": safe.recording_id,
            "started_at_ns": safe.started_at_ns,
            "events": [asdict(event) for event in safe.events],
        }
        try:
            atomic_write_text(
                path,
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            )
        except OSError as error:
            raise WorkflowValidationError(f"Could not save recording: {path}.") from error
        return path

    def load(self, recording_id: str) -> Recording:
        """Load one recording and reject malformed, newer, or unknown JSON."""
        path = self._path_for(recording_id)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise WorkflowValidationError(f"Could not read recording: {path}.") from error
        if not isinstance(data, dict):
            raise WorkflowValidationError(f"Could not read recording: {path}.")
        schema_version = data.get("schema_version", 1)
        if not isinstance(schema_version, int) or isinstance(schema_version, bool):
            raise WorkflowValidationError(f"Could not read recording: {path}.")
        if schema_version > RECORDING_SCHEMA_VERSION:
            raise WorkflowValidationError(
                "This recording was made by a newer version of Once. Update Once to open it."
            )
        if schema_version < 1:
            raise WorkflowValidationError(f"Could not read recording: {path}.")
        try:
            events = tuple(
                RecordedEvent(
                    sequence=item["sequence"],
                    timestamp_ns=item["timestamp_ns"],
                    kind=RecordedEventKind(item["kind"]),
                    window_title=item["window_title"],
                    process_name=item.get("process_name"),
                    executable_path=item.get("executable_path"),
                    executable_sha256=item.get("executable_sha256"),
                    executable_signer=item.get("executable_signer"),
                    element=(
                        UIElementInfo(**item["element"]) if item["element"] is not None else None
                    ),
                    x=item["x"],
                    y=item["y"],
                    key=item["key"],
                    text=item["text"],
                    screenshot_name=item["screenshot_name"],
                    button=_button(item.get("button")),
                    click_count=_count(item.get("click_count"), 1),
                    scroll_direction=_scroll_direction(item.get("scroll_direction")),
                    scroll_notches=_count(item.get("scroll_notches"), 0),
                    modifiers=_modifiers(item.get("modifiers")),
                    key_name=item.get("key_name"),
                )
                for item in data["events"]
            )
            recording = Recording(
                data["recording_id"],
                data["started_at_ns"],
                events,
                schema_version=schema_version,
            )
        except (
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
            OSError,
            UnicodeError,
        ) as error:
            raise WorkflowValidationError(f"Could not read recording: {path}.") from error
        if recording.recording_id != recording_id:
            raise WorkflowValidationError("Recording ID does not match its file name.")
        return recording

    def delete(self, recording_id: str) -> None:
        """Delete one explicitly selected local recording."""
        try:
            self._path_for(recording_id).unlink()
        except FileNotFoundError as error:
            raise WorkflowValidationError(f"Recording was not found: {recording_id}.") from error

    def list_ids(self) -> tuple[str, ...]:
        """Return saved recording IDs in deterministic order."""
        return tuple(
            sorted((path.stem for path in self._directory.glob("*.json")), key=str.casefold)
        )
