"""Tests for read-only pick mode and its controller conversion."""

from __future__ import annotations

from types import SimpleNamespace

from controller.pick import PickService
from integrations.pick_mode import (
    IDENTITY_REFUSAL,
    OWN_WINDOW_REFUSAL,
    PROTECTED_FIELD_REFUSAL,
    PickMode,
    PickRefusal,
    is_pick_combo,
)
from recorder.models import UIElementInfo


class FakeListener:
    """Record listener lifecycle instead of opening a real keyboard hook."""

    def __init__(self) -> None:
        self.started = 0
        self.stopped = 0
        self.joined = 0

    def start(self) -> None:
        self.started += 1

    def stop(self) -> None:
        self.stopped += 1

    def join(self, timeout: float = 2) -> None:
        self.joined += 1


class FakeProvider:
    """Return one fixed inspection result and count every read."""

    def __init__(
        self,
        element: UIElementInfo | None = None,
        *,
        is_self: bool = False,
    ) -> None:
        self._element = element
        self._is_self = is_self
        self.inspections: list[tuple[int, int]] = []

    def inspect_point(
        self, x: int, y: int
    ) -> tuple[UIElementInfo | None, str | None, str | None, str | None, bool]:
        self.inspections.append((x, y))
        return self._element, "Document - Notepad", "notepad.exe", None, self._is_self


def make_mode(provider: FakeProvider) -> tuple[PickMode, FakeListener]:
    listener = FakeListener()
    mode = PickMode(
        provider,
        cursor_position=lambda: (12, 34),
        listener_factory=lambda _press, _release: listener,
    )
    return mode, listener


def test_pick_returns_a_descriptor_without_clicking() -> None:
    provider = FakeProvider(UIElementInfo(automation_id="Save", control_type="Button"))
    mode, _listener = make_mode(provider)

    result = PickService().convert(mode.pick())

    assert result.accepted
    assert result.message is None
    assert provider.inspections == [(12, 34)]


def test_password_field_is_refused() -> None:
    provider = FakeProvider(UIElementInfo(automation_id="Password", is_password=True))
    mode, _listener = make_mode(provider)

    outcome = mode.pick()

    assert isinstance(outcome, PickRefusal)
    assert outcome.message == PROTECTED_FIELD_REFUSAL


def test_element_without_identity_is_refused() -> None:
    provider = FakeProvider(UIElementInfo(control_type="Pane"))
    mode, _listener = make_mode(provider)

    outcome = mode.pick()

    assert isinstance(outcome, PickRefusal)
    assert outcome.message == IDENTITY_REFUSAL


def test_once_own_window_is_refused() -> None:
    provider = FakeProvider(UIElementInfo(automation_id="Save"), is_self=True)
    mode, _listener = make_mode(provider)

    outcome = mode.pick()

    assert isinstance(outcome, PickRefusal)
    assert outcome.message == OWN_WINDOW_REFUSAL
    assert provider.inspections == [(12, 34)]


def test_hotkey_is_registered_only_while_the_panel_is_open() -> None:
    provider = FakeProvider(UIElementInfo(automation_id="Save"))
    mode, listener = make_mode(provider)
    service = PickService(mode)
    picked: list[object] = []
    mode._on_pick = picked.append

    assert not service.active
    service.start()
    assert service.active
    assert listener.started == 1

    mode._press(SimpleNamespace(name="ctrl"))
    mode._press(SimpleNamespace(name="alt"))
    mode._press(SimpleNamespace(vk=0x50))
    assert len(picked) == 1

    service.stop()
    assert not service.active
    assert listener.stopped == 1
    assert listener.joined == 1
    assert listener.started == 1  # one registration for one open panel


def test_is_pick_combo_requires_all_three_keys() -> None:
    assert is_pick_combo({"ctrl", "alt", "p"})
    assert not is_pick_combo({"ctrl", "p"})
    assert not is_pick_combo({"alt", "p"})


def test_pick_rearms_only_after_all_keys_are_released() -> None:
    provider = FakeProvider(UIElementInfo(automation_id="Save"))
    mode, _listener = make_mode(provider)
    picked: list[object] = []
    mode._on_pick = picked.append
    mode.start()

    mode._press(SimpleNamespace(name="ctrl"))
    mode._press(SimpleNamespace(name="alt"))
    mode._press(SimpleNamespace(vk=0x50))
    mode._press(SimpleNamespace(vk=0x50))  # still held: must not fire again
    assert len(picked) == 1

    for name in ("ctrl", "alt"):
        mode._release(SimpleNamespace(name=name))
    mode._press(SimpleNamespace(name="ctrl"))
    mode._press(SimpleNamespace(name="alt"))
    mode._press(SimpleNamespace(vk=0x50))
    assert len(picked) == 2
    mode.stop()


def test_no_pick_can_arrive_after_stop() -> None:
    provider = FakeProvider(UIElementInfo(automation_id="Save"))
    mode, _listener = make_mode(provider)
    picked: list[object] = []
    mode._on_pick = picked.append
    mode.start()
    mode.stop()

    mode._press(SimpleNamespace(name="ctrl"))
    mode._press(SimpleNamespace(name="alt"))
    mode._press(SimpleNamespace(vk=0x50))

    assert picked == []


def test_conversion_refuses_a_descriptor_without_identity() -> None:
    provider = FakeProvider()
    mode, _listener = make_mode(provider)
    result = PickService().convert(mode.pick())

    assert not result.accepted
    assert result.message == IDENTITY_REFUSAL
