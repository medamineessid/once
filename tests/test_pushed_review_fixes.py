"""Regressions found while reviewing the pushed User 3 branch.

Each test corresponds to one concrete defect: a recorder lock cycle, a false
consent disclosure, capture ordering, shortcut regression, or a false launch.
"""

from __future__ import annotations

import threading
from pathlib import Path

from ai.models import AnalysisRequest
from ai.provider import deterministic_recording_provider
from controller.recording import RecordingService
from engine.workflow import StepKind
from integrations.recorder import PynputRecorder
from recorder.drafts import RawDraft, RawDraftAction, build_raw_draft
from recorder.models import (
    RecordedEvent,
    RecordedEventKind,
    Recording,
    UIElementInfo,
)
from tests.test_recorder import FakeButton, FakeClock, FakePointProvider
from ui.dialogs.cloud_consent import NOT_SENT_TEXT, SENT_TEXT


class ProbeSink:
    """A sink that records whether a recorder lock was held during append."""

    def __init__(self) -> None:
        self.recorder: PynputRecorder | None = None
        self.locked_during_append: list[bool] = []
        self.events: list[RecordedEvent] = []

    def append(self, event: RecordedEvent) -> None:
        assert self.recorder is not None
        self.locked_during_append.append(self.recorder._click_lock.locked())
        self.events.append(event)


class FakeKey:
    """A pynput-like key with a stable string form and an optional character."""

    def __init__(self, name: str, char: str | None = None) -> None:
        self._name = name
        self.char = char

    def __str__(self) -> str:
        return self._name


def build_recorder(
    sink: ProbeSink,
    *,
    provider: FakePointProvider,
    double_click_seconds: float = 0.0,
    clock: FakeClock | None = None,
) -> PynputRecorder:
    recorder = PynputRecorder(
        sink,
        element_provider=provider,
        window_monitor=None,
        double_click_seconds=double_click_seconds,
        clock=clock or FakeClock(),
    )
    sink.recorder = recorder
    return recorder


def kinds(events: list[RecordedEvent]) -> list[RecordedEventKind]:
    return [event.kind for event in events]


def test_click_is_emitted_without_holding_the_click_lock() -> None:
    sink = ProbeSink()
    recorder = build_recorder(sink, provider=FakePointProvider())

    recorder._on_click(10, 20, FakeButton("left"), True)

    assert sink.events
    assert sink.locked_during_append == [False]


def test_click_before_a_key_keeps_order_with_the_default_double_click_window() -> None:
    sink = ProbeSink()
    recorder = build_recorder(
        sink,
        provider=FakePointProvider(),
        double_click_seconds=0.5,
        clock=FakeClock(1.0, 1.0),
    )

    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder._on_press(FakeKey("Key.f5"))
    recorder.stop()

    assert kinds(sink.events) == [
        RecordedEventKind.MOUSE_CLICK,
        RecordedEventKind.KEY_PRESS,
    ]


def test_shift_with_a_named_key_keeps_the_modifier() -> None:
    sink = ProbeSink()
    recorder = build_recorder(sink, provider=FakePointProvider())

    recorder._on_press(FakeKey("Key.shift"))
    recorder._on_press(FakeKey("Key.tab"))

    key_events = [event for event in sink.events if event.kind is RecordedEventKind.KEY_PRESS]
    assert len(key_events) == 1
    assert key_events[0].key_name == "tab"
    assert key_events[0].modifiers == ("shift",)


def test_password_click_does_not_discard_the_previous_real_click() -> None:
    class PasswordAfterFirst:
        def __init__(self) -> None:
            self._count = 0

        def inspect_point(
            self, x: int, y: int
        ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
            self._count += 1
            if self._count == 1:
                return None, "Form", None, None, False
            return (
                UIElementInfo(control_type="Edit", is_password=True),
                "Form",
                None,
                None,
                False,
            )

    sink = ProbeSink()
    recorder = build_recorder(
        sink,
        provider=PasswordAfterFirst(),  # type: ignore[arg-type]
        double_click_seconds=0.5,
        clock=FakeClock(1.0, 1.0),
    )

    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder._on_click(30, 40, FakeButton("left"), True)
    recorder.stop()

    clicks = [event for event in sink.events if event.kind is RecordedEventKind.MOUSE_CLICK]
    assert [event.click_count for event in clicks] == [1]


def test_double_click_requires_the_same_window() -> None:
    class SwitchingProvider:
        def __init__(self) -> None:
            self._count = 0

        def inspect_point(
            self, x: int, y: int
        ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
            self._count += 1
            return None, "Window A" if self._count == 1 else "Window B", None, None, False

    sink = ProbeSink()
    recorder = build_recorder(
        sink,
        provider=SwitchingProvider(),  # type: ignore[arg-type]
        double_click_seconds=0.5,
        clock=FakeClock(1.0, 1.0),
    )

    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder.stop()

    clicks = [event for event in sink.events if event.kind is RecordedEventKind.MOUSE_CLICK]
    assert [event.click_count for event in clicks] == [1, 1]
    assert [event.window_title for event in clicks] == ["Window A", "Window B"]


def test_scrolling_over_an_app_does_not_claim_it_was_launched() -> None:
    provider = FakePointProvider()
    provider.inspect_point = (  # type: ignore[method-assign]
        lambda x, y: (
            None,
            "Bank - Chrome",
            "chrome.exe",
            str(Path("C:/Program Files/Chrome/chrome.exe")),
            False,
        )
    )
    sink = ProbeSink()
    recorder = build_recorder(sink, provider=provider)

    recorder._on_scroll(10, 20, 0, -120)

    assert kinds(sink.events) == [RecordedEventKind.SCROLL]


def test_stop_does_not_hold_the_service_lock_while_joining_a_recorder(tmp_path) -> None:
    event = RecordedEvent(1, 1, RecordedEventKind.MOUSE_CLICK, window_title="App")

    class JoinProbeRecorder:
        def __init__(self, sink: ProbeSink) -> None:
            self._sink = sink

        def start(self) -> None:
            return None

        def stop(self) -> None:
            received = threading.Event()

            def emit() -> None:
                self._sink.append(event)
                received.set()

            thread = threading.Thread(target=emit, daemon=True)
            thread.start()
            thread.join(timeout=2)
            assert received.is_set(), "append blocked while stop held the service lock"

    service = RecordingService(tmp_path, recorder_factory=JoinProbeRecorder)  # type: ignore[arg-type]
    service.start("stop-lock-probe")
    recording = service.stop()
    assert len(recording.events) == 1


def test_password_events_are_redacted_before_a_draft_is_built(tmp_path) -> None:
    event = RecordedEvent(
        1,
        1,
        RecordedEventKind.TEXT_INPUT,
        element=UIElementInfo(control_type="Edit", is_password=True),
        text="my-secret",
        key="m",
    )

    class OneEventRecorder:
        def __init__(self, sink: ProbeSink) -> None:
            self._sink = sink

        def start(self) -> None:
            self._sink.append(event)

        def stop(self) -> None:
            return None

    service = RecordingService(tmp_path, recorder_factory=OneEventRecorder)  # type: ignore[arg-type]
    service.start("redact-probe")
    recording = service.stop()

    assert recording.events[0].text is None
    assert recording.events[0].key is None
    assert "my-secret" not in build_raw_draft(recording).actions[0].description


def test_provider_maps_v2_shortcut_fields_to_allowlisted_steps() -> None:
    events = (
        RecordedEvent(
            1,
            1,
            RecordedEventKind.KEY_PRESS,
            key="s",
            modifiers=("ctrl",),
            window_title="Document - Notepad",
        ),
        RecordedEvent(
            2,
            2,
            RecordedEventKind.KEY_PRESS,
            key_name="enter",
            window_title="Document - Notepad",
        ),
    )
    draft = RawDraft("shortcut-probe", tuple(build_raw_draft(Recording("r", 0, events)).actions))
    proposal = deterministic_recording_provider().analyze(AnalysisRequest(draft))

    shortcuts = [step for step in proposal.workflow.steps if step.kind is StepKind.PRESS_SHORTCUT]
    assert len(shortcuts) == 2
    assert [step.target for step in shortcuts] == [
        '{"window": {"title": "Document - Notepad"}, "keys": "ctrl+s"}',
        '{"window": {"title": "Document - Notepad"}, "keys": "enter"}',
    ]


def test_provider_still_accepts_legacy_shortcut_keys() -> None:
    action = RawDraftAction(
        sequence=1,
        description="Press Ctrl+S.",
        source_event=RecordedEventKind.KEY_PRESS,
        window_title="Document - Notepad",
        key="ctrl+s",
    )
    proposal = deterministic_recording_provider().analyze(
        AnalysisRequest(RawDraft("legacy", (action,)))
    )
    assert [step.kind for step in proposal.workflow.steps] == [StepKind.PRESS_SHORTCUT]


def test_consent_disclosure_names_typed_text_as_sent() -> None:
    assert "typed text" in SENT_TEXT.casefold()
    assert "typed text" not in NOT_SENT_TEXT.casefold()
