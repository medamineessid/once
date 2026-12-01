"""Recording schema v2: old files load, new fields survive, newer files refuse."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.errors import WorkflowValidationError
from recorder.models import (
    MouseButton,
    RecordedEvent,
    RecordedEventKind,
    Recording,
    ScrollDirection,
)
from recorder.storage import RecordingStore


def _v1_event(**overrides: object) -> dict[str, object]:
    """Build one event exactly as schema v1 wrote it, with every field present."""
    event: dict[str, object] = {
        "sequence": 1,
        "timestamp_ns": 101,
        "kind": "MOUSE_CLICK",
        "window_title": "Document - Notepad",
        "process_name": "notepad.exe",
        "executable_path": "C:/Windows/System32/notepad.exe",
        "executable_sha256": None,
        "executable_signer": None,
        "element": None,
        "x": 10,
        "y": 20,
        "key": None,
        "text": None,
        "screenshot_name": None,
    }
    event.update(overrides)
    return event


def _write_v1_file(
    directory: Path, events: list[dict[str, object]] | None = None, recording_id: str = "rec-1"
) -> Path:
    """Write a v1 recording file, which has no schema_version field at all."""
    payload = {
        "recording_id": recording_id,
        "started_at_ns": 100,
        "events": events if events is not None else [_v1_event()],
    }
    path = directory / f"{recording_id}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_v1_recording_loads_with_defaulted_fields(tmp_path: Path) -> None:
    _write_v1_file(tmp_path)

    recording = RecordingStore(tmp_path).load("rec-1")

    assert recording.schema_version == 1
    event = recording.events[0]
    assert event.button is None
    assert event.click_count == 1
    assert event.scroll_direction is None
    assert event.scroll_notches == 0
    assert event.modifiers == ()
    assert event.key_name is None


def test_v2_fields_round_trip(tmp_path: Path) -> None:
    store = RecordingStore(tmp_path)
    click = RecordedEvent(
        sequence=1,
        timestamp_ns=101,
        kind=RecordedEventKind.MOUSE_CLICK,
        window_title="Document - Notepad",
        x=10,
        y=20,
        button=MouseButton.RIGHT,
        click_count=2,
        modifiers=("ctrl", "shift"),
        key_name="end",
    )
    scroll = RecordedEvent(
        sequence=2,
        timestamp_ns=102,
        kind=RecordedEventKind.SCROLL,
        window_title="Documents",
        x=30,
        y=40,
        scroll_direction=ScrollDirection.DOWN,
        scroll_notches=3,
    )
    recording = Recording("rec-1", 100, (click, scroll))

    path = store.save(recording)

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 2
    assert payload["events"][0]["button"] == "RIGHT"
    assert payload["events"][0]["click_count"] == 2
    assert payload["events"][0]["modifiers"] == ["ctrl", "shift"]
    assert payload["events"][0]["key_name"] == "end"
    assert payload["events"][1]["scroll_direction"] == "DOWN"
    assert payload["events"][1]["scroll_notches"] == 3
    assert store.load("rec-1") == recording


def test_a_newer_recording_schema_is_refused(tmp_path: Path) -> None:
    payload = {
        "schema_version": 3,
        "recording_id": "rec-1",
        "started_at_ns": 100,
        "events": [_v1_event()],
    }
    (tmp_path / "rec-1.json").write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(WorkflowValidationError, match="newer version"):
        RecordingStore(tmp_path).load("rec-1")


def test_a_corrupt_recording_is_refused_without_partial_load(tmp_path: Path) -> None:
    path = _write_v1_file(
        tmp_path,
        events=[_v1_event(), _v1_event(sequence=2, kind="NOT_A_RECORDED_KIND")],
    )
    before = path.read_text(encoding="utf-8")
    store = RecordingStore(tmp_path)

    with pytest.raises(WorkflowValidationError):
        store.load("rec-1")

    assert path.read_text(encoding="utf-8") == before
    assert store.list_ids() == ("rec-1",)


def test_saving_a_loaded_v1_recording_writes_v2(tmp_path: Path) -> None:
    _write_v1_file(tmp_path)
    store = RecordingStore(tmp_path)
    loaded = store.load("rec-1")

    path = store.save(loaded)

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 2
    assert payload["events"][0]["click_count"] == 1
    assert payload["events"][0]["modifiers"] == []


def test_v1_shortcut_is_migrated_instead_of_becoming_an_odd_key(tmp_path: Path) -> None:
    _write_v1_file(
        tmp_path,
        events=[_v1_event(kind="KEY_PRESS", key="ctrl+shift+s")],
    )

    loaded = RecordingStore(tmp_path).load("rec-1")

    assert loaded.events[0].key == "s"
    assert loaded.events[0].modifiers == ("ctrl", "shift")
    assert loaded.events[0].key_name is None


def test_key_name_must_be_text_or_missing(tmp_path: Path) -> None:
    event = _v1_event(key_name=5)
    (tmp_path / "rec-1.json").write_text(
        json.dumps(
            {"schema_version": 2, "recording_id": "rec-1", "started_at_ns": 1, "events": [event]}
        ),
        encoding="utf-8",
    )

    with pytest.raises(WorkflowValidationError, match="Could not read recording"):
        RecordingStore(tmp_path).load("rec-1")


def test_modifier_names_are_validated(tmp_path: Path) -> None:
    event = _v1_event(modifiers=["ctrl", "unknown"])
    (tmp_path / "rec-1.json").write_text(
        json.dumps(
            {"schema_version": 2, "recording_id": "rec-1", "started_at_ns": 1, "events": [event]}
        ),
        encoding="utf-8",
    )

    with pytest.raises(WorkflowValidationError, match="Could not read recording"):
        RecordingStore(tmp_path).load("rec-1")


def test_a_newer_schema_is_refused_before_garbage_events_are_parsed(tmp_path: Path) -> None:
    (tmp_path / "rec-1.json").write_text(
        json.dumps({"schema_version": 3, "recording_id": "rec-1", "events": ["not-an-event"]}),
        encoding="utf-8",
    )

    with pytest.raises(WorkflowValidationError, match="newer version"):
        RecordingStore(tmp_path).load("rec-1")
