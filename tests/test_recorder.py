"""Tests for local recording redaction, drafts, storage, and mouse capture."""

from __future__ import annotations

import json

import pytest

from engine.errors import WorkflowValidationError
from integrations.recorder import PynputRecorder, WindowEventMonitor
from recorder.drafts import build_raw_draft
from recorder.models import (
    MouseButton,
    RecordedEvent,
    RecordedEventKind,
    Recording,
    ScrollDirection,
    UIElementInfo,
)
from recorder.storage import RecordingStore


def sample_recording() -> Recording:
    return Recording(
        "recording-1",
        100,
        (
            RecordedEvent(
                1,
                101,
                RecordedEventKind.TEXT_INPUT,
                element=UIElementInfo(control_type="Edit", is_password=True),
                text="secret",
                key="s",
            ),
            RecordedEvent(2, 102, RecordedEventKind.MOUSE_CLICK, x=10, y=20),
        ),
    )


def test_recording_store_redacts_password_data(tmp_path) -> None:
    path = RecordingStore(tmp_path).save(sample_recording())

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["events"][0]["text"] is None
    assert payload["events"][0]["key"] is None


def test_recording_round_trips_and_raw_draft_is_deterministic(tmp_path) -> None:
    store = RecordingStore(tmp_path)
    recording = sample_recording()
    store.save(recording)

    loaded = store.load("recording-1")
    draft = build_raw_draft(loaded)

    assert len(draft.actions) == 2
    assert draft.actions[0].description == "Text input observed."
    assert draft.actions[1].description == "Click at (10, 20)."


def test_recording_store_delete_is_explicit(tmp_path) -> None:
    store = RecordingStore(tmp_path)
    store.save(sample_recording())
    store.delete("recording-1")

    with pytest.raises(WorkflowValidationError):
        store.load("recording-1")


# ---------------------------------------------------------------- mouse capture


class EventCollector:
    """Collect events emitted by the recorder sink in order."""

    def __init__(self) -> None:
        self.events: list[RecordedEvent] = []

    def append(self, event: RecordedEvent) -> None:
        self.events.append(event)


class FakeButton:
    """Stand-in for a pynput button, which only exposes its name."""

    def __init__(self, name: str) -> None:
        self.name = name


class FakeClock:
    """Return scripted times so double-click windows are deterministic."""

    def __init__(self, *times: float) -> None:
        self._times = list(times)
        self._last = times[-1] if times else 0.0

    def __call__(self) -> float:
        if self._times:
            self._last = self._times.pop(0)
        return self._last


class FakePointProvider:
    """Describe a fixed element under every point, without UI Automation."""

    def __init__(self, element: UIElementInfo | None = None, *, is_self: bool = False) -> None:
        self._element = element
        self._is_self = is_self

    def inspect_point(
        self, x: int, y: int
    ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
        return self._element, None, None, None, self._is_self

    def inspect_focused(
        self,
    ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
        return (
            self._element,
            "Document - Notepad",
            "notepad.exe",
            None,
            self._is_self,
        )


def make_recorder(
    collector: EventCollector,
    *,
    double_click_seconds: float = 0.0,
    clock: FakeClock | None = None,
    provider: FakePointProvider | None = None,
):
    return PynputRecorder(
        collector,
        element_provider=provider if provider is not None else FakePointProvider(),
        window_monitor=None,
        double_click_seconds=double_click_seconds,
        clock=clock or FakeClock(),
    )


def test_left_click_records_left_button() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_click(10, 20, FakeButton("left"), True)

    assert [event.kind for event in collector.events] == [RecordedEventKind.MOUSE_CLICK]
    assert collector.events[0].button is MouseButton.LEFT
    assert collector.events[0].click_count == 1


def test_right_click_records_right_button() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_click(10, 20, FakeButton("right"), True)

    assert collector.events[0].button is MouseButton.RIGHT


def test_middle_click_is_recorded_as_middle() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_click(10, 20, FakeButton("middle"), True)

    assert collector.events[0].button is MouseButton.MIDDLE


def test_unsupported_mouse_button_is_ignored() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_click(10, 20, FakeButton("x1"), True)

    assert collector.events == []


def test_two_fast_clicks_become_one_double_click() -> None:
    collector = EventCollector()
    recorder = make_recorder(
        collector,
        double_click_seconds=0.5,
        clock=FakeClock(0.0, 0.1),
    )

    recorder._on_click(10, 20, FakeButton("left"), True)
    assert collector.events == []
    recorder._on_click(12, 21, FakeButton("left"), True)

    assert [event.click_count for event in collector.events] == [2]


def test_two_slow_clicks_stay_two_clicks() -> None:
    collector = EventCollector()
    recorder = make_recorder(
        collector,
        double_click_seconds=0.5,
        clock=FakeClock(0.0, 2.0),
    )

    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder.stop()

    assert [event.click_count for event in collector.events] == [1, 1]


def test_stop_flushes_a_pending_click() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector, double_click_seconds=5.0)

    recorder._on_click(10, 20, FakeButton("left"), True)
    assert collector.events == []
    recorder.stop()

    assert [event.kind for event in collector.events] == [RecordedEventKind.MOUSE_CLICK]


def test_scroll_down_three_notches() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_scroll(10, 20, 0, -360)

    assert [event.kind for event in collector.events] == [RecordedEventKind.SCROLL]
    event = collector.events[0]
    assert event.scroll_direction is ScrollDirection.DOWN
    assert event.scroll_notches == 3


def test_scroll_is_capped_at_ten_notches() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_scroll(10, 20, 0, -3600)

    assert collector.events[0].scroll_notches == 10


def test_uia_password_property_is_read_even_when_the_name_is_empty() -> None:
    from integrations.recorder import _to_element_info

    class Element:
        def GetCurrentPropertyValue(self, property_id: int) -> bool:
            assert property_id == 30019
            return True

    class Info:
        automation_id = ""
        control_type = "Edit"
        name = ""
        class_name = ""
        element = Element()

    info = _to_element_info(Info())

    assert info.is_password is True


def test_uia_password_property_accepts_variant_boolean_true() -> None:
    from integrations.recorder import _to_element_info

    class Element:
        def GetCurrentPropertyValue(self, property_id: int) -> int:
            assert property_id == 30019
            return -1

    class Info:
        automation_id = ""
        control_type = "Edit"
        name = ""
        class_name = ""
        element = Element()

    assert _to_element_info(Info()).is_password is True


def test_unreadable_password_property_keeps_an_ordinary_control_usable() -> None:
    from integrations.recorder import _to_element_info

    class BrokenElement:
        def GetCurrentPropertyValue(self, _property_id: int) -> bool:
            raise RuntimeError("UI Automation refused the property read")

    class Info:
        automation_id = "notes"
        control_type = "Edit"
        name = "Notes"
        class_name = ""
        element = BrokenElement()

    info = _to_element_info(Info())

    assert info.is_password is False


def test_password_click_is_skipped() -> None:
    collector = EventCollector()
    provider = FakePointProvider(UIElementInfo(control_type="Edit", is_password=True))
    recorder = make_recorder(collector, provider=provider)

    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder.stop()

    assert collector.events == []


# -------------------------------------------------------- keyboard and focus capture


class FakeKey:
    """Stand-in for a pynput key: stable ``str()`` plus an optional ``char``."""

    def __init__(self, name: str, char: str | None = None) -> None:
        self._name = name
        self.char = char

    def __str__(self) -> str:
        return self._name


def _keys(collector: EventCollector, kind: RecordedEventKind) -> list[RecordedEvent]:
    return [event for event in collector.events if event.kind is kind]


def test_ctrl_end_is_recorded_as_a_combo() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_press(FakeKey("Key.ctrl"))
    recorder._on_press(FakeKey("Key.end"))

    combos = _keys(collector, RecordedEventKind.KEY_PRESS)
    assert len(combos) == 1
    assert combos[0].key == "end"
    assert combos[0].modifiers == ("ctrl",)
    assert combos[0].text is None


def test_alt_f_is_recorded_as_a_combo() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_press(FakeKey("Key.alt"))
    recorder._on_press(FakeKey("'f'", "f"))

    combos = _keys(collector, RecordedEventKind.KEY_PRESS)
    assert len(combos) == 1
    assert combos[0].key == "f"
    assert combos[0].modifiers == ("alt",)


def test_ctrl_letter_arriving_as_control_code_is_normalised() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_press(FakeKey("Key.ctrl"))
    recorder._on_press(FakeKey("'\\x13'", "\x13"))  # pynput ctrl+s

    combos = _keys(collector, RecordedEventKind.KEY_PRESS)
    assert len(combos) == 1
    assert combos[0].key == "s"
    assert combos[0].modifiers == ("ctrl",)


def test_f5_is_recorded_as_a_named_key() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_press(FakeKey("Key.f5"))

    named = _keys(collector, RecordedEventKind.KEY_PRESS)
    assert len(named) == 1
    assert named[0].key_name == "f5"
    assert named[0].modifiers == ()


def test_arrow_keys_are_recorded() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    for name in ("Key.up", "Key.down", "Key.left", "Key.right"):
        recorder._on_press(FakeKey(name))

    assert [event.key_name for event in _keys(collector, RecordedEventKind.KEY_PRESS)] == [
        "arrowup",
        "arrowdown",
        "arrowleft",
        "arrowright",
    ]


def test_shift_letter_stays_text() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_press(FakeKey("Key.shift"))
    recorder._on_press(FakeKey("'a'", "a"))
    recorder.stop()

    assert _keys(collector, RecordedEventKind.KEY_PRESS) == []
    typed = _keys(collector, RecordedEventKind.TEXT_INPUT)
    assert len(typed) == 1
    assert typed[0].text == "a"


def test_ctrl_letter_is_not_appended_to_text() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_press(FakeKey("Key.ctrl"))
    recorder._on_press(FakeKey("'a'", "a"))
    recorder.stop()

    assert _keys(collector, RecordedEventKind.TEXT_INPUT) == []
    assert len(_keys(collector, RecordedEventKind.KEY_PRESS)) == 1


def test_win_combo_is_not_recorded_as_replayable() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_press(FakeKey("Key.cmd", "a"))
    recorder._on_press(FakeKey("'a'", "a"))
    recorder.stop()

    assert collector.events == []
    assert recorder._windows_key_down is True  # release is required to clear the guard


def test_password_field_clears_the_buffer_and_skips_the_key() -> None:
    collector = EventCollector()
    provider = FakePointProvider(UIElementInfo(control_type="Edit", is_password=True))
    recorder = make_recorder(collector, provider=provider)

    recorder._on_press(FakeKey("'s'", "s"))
    recorder._on_press(FakeKey("Key.f5"))
    recorder.stop()

    assert collector.events == []


def test_arbitrary_click_key_scroll_order_is_preserved() -> None:
    collector = EventCollector()
    recorder = make_recorder(collector)

    recorder._on_click(10, 20, FakeButton("left"), True)
    recorder._on_press(FakeKey("Key.f5"))
    recorder._on_scroll(10, 20, 0, -120)

    assert [event.kind for event in collector.events] == [
        RecordedEventKind.MOUSE_CLICK,
        RecordedEventKind.KEY_PRESS,
        RecordedEventKind.SCROLL,
    ]
    assert [event.sequence for event in collector.events] == [1, 2, 3]


def test_focus_change_emits_a_window_focus_event() -> None:
    collector = EventCollector()
    titles = iter(("a.txt - Notepad", "b.txt - Notepad", "b.txt - Notepad"))

    def foreground() -> tuple[str, str, bool]:
        return "notepad.exe", next(titles, "b.txt - Notepad"), False

    monitor = WindowEventMonitor(
        collector,
        window_lister=lambda: (),
        foreground=foreground,
        interval_seconds=0.0,
        sleep=lambda _seconds: None,
    )
    monitor.start()
    for _ in range(10_000):
        if _keys(collector, RecordedEventKind.WINDOW_FOCUS):
            break
    monitor.stop()

    focused = _keys(collector, RecordedEventKind.WINDOW_FOCUS)
    assert len(focused) == 1
    assert focused[0].window_title == "b.txt - Notepad"
    assert focused[0].process_name == "notepad.exe"


def test_once_own_window_is_ignored_for_focus() -> None:
    collector = EventCollector()

    monitor = WindowEventMonitor(
        collector,
        window_lister=lambda: (),
        foreground=lambda: ("once.exe", "Once", True),
        interval_seconds=0.0,
        sleep=lambda _seconds: None,
    )
    monitor.start()
    for _ in range(1000):
        if collector.events:
            break
    monitor.stop()

    assert _keys(collector, RecordedEventKind.WINDOW_FOCUS) == []


# -------------------------------------------------------- plain draft descriptions


def draft_sentence(event: RecordedEvent) -> str:
    recording = Recording("recording-1", 100, (event,))
    return build_raw_draft(recording).actions[0].description


def test_double_click_description_is_a_plain_sentence() -> None:
    sentence = draft_sentence(
        RecordedEvent(
            1,
            101,
            RecordedEventKind.MOUSE_CLICK,
            element=UIElementInfo(name="Save", control_type="Button"),
            window_title="Document - Notepad",
            button=MouseButton.LEFT,
            click_count=2,
        )
    )

    assert sentence == "Double-click the 'Save' button in Document - Notepad."


def test_right_click_description_names_the_file() -> None:
    sentence = draft_sentence(
        RecordedEvent(
            1,
            101,
            RecordedEventKind.MOUSE_CLICK,
            element=UIElementInfo(name="report.txt", control_type="ListItem"),
            window_title="Documents",
            button=MouseButton.RIGHT,
        )
    )

    assert sentence == "Right-click the 'report.txt' listitem in Documents."


def test_middle_click_description_is_honest() -> None:
    sentence = draft_sentence(
        RecordedEvent(1, 101, RecordedEventKind.MOUSE_CLICK, x=10, y=20, button=MouseButton.MIDDLE)
    )

    assert sentence == "Middle-click at (10, 20)."


def test_scroll_description_names_direction_count_and_target() -> None:
    sentence = draft_sentence(
        RecordedEvent(
            1,
            101,
            RecordedEventKind.SCROLL,
            element=UIElementInfo(name="file list", control_type="List"),
            window_title="Documents",
            scroll_direction=ScrollDirection.DOWN,
            scroll_notches=3,
        )
    )

    assert sentence == "Scroll down 3 notches over the 'file list' list in Documents."


def test_ctrl_end_description_is_a_shortcut_sentence() -> None:
    sentence = draft_sentence(
        RecordedEvent(
            1,
            101,
            RecordedEventKind.KEY_PRESS,
            window_title="Document - Notepad",
            modifiers=("ctrl",),
            key="end",
        )
    )

    assert sentence == "Press Ctrl+End in Document - Notepad."


def test_f5_description_is_a_shortcut_sentence() -> None:
    sentence = draft_sentence(
        RecordedEvent(1, 101, RecordedEventKind.KEY_PRESS, window_title="Notepad", key_name="f5")
    )

    assert sentence == "Press F5 in Notepad."


def test_focus_description_names_the_window() -> None:
    sentence = draft_sentence(
        RecordedEvent(1, 101, RecordedEventKind.WINDOW_FOCUS, window_title="Calculator")
    )

    assert sentence == "Switch to the 'Calculator' window."


def test_draft_action_carries_the_capture_fields() -> None:
    event = RecordedEvent(
        1,
        101,
        RecordedEventKind.MOUSE_CLICK,
        x=10,
        y=20,
        button=MouseButton.RIGHT,
        click_count=2,
        modifiers=("ctrl", "alt"),
        key_name="f5",
        scroll_direction=ScrollDirection.UP,
        scroll_notches=4,
    )

    action = build_raw_draft(Recording("recording-1", 100, (event,))).actions[0]

    assert action.button is MouseButton.RIGHT
    assert action.click_count == 2
    assert action.scroll_direction is ScrollDirection.UP
    assert action.scroll_notches == 4
    assert action.modifiers == ("ctrl", "alt")
    assert action.key_name == "f5"


def test_no_description_contains_an_enum_name() -> None:
    events = (
        RecordedEvent(1, 101, RecordedEventKind.MOUSE_CLICK, x=1, y=2, click_count=2),
        RecordedEvent(
            2,
            102,
            RecordedEventKind.SCROLL,
            scroll_direction=ScrollDirection.UP,
            scroll_notches=1,
        ),
        RecordedEvent(3, 103, RecordedEventKind.KEY_PRESS, key_name="arrowdown"),
        RecordedEvent(4, 104, RecordedEventKind.WINDOW_FOCUS, window_title="Calculator"),
    )

    descriptions = " ".join(
        action.description
        for action in build_raw_draft(Recording("recording-1", 100, events)).actions
    )

    for forbidden in ("MOUSE_CLICK", "SCROLL", "KEY_PRESS", "WINDOW_FOCUS", "MouseButton"):
        assert forbidden not in descriptions
