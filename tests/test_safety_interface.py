from __future__ import annotations

from engine.resolve.models import SafetyClass
from engine.safety import classify_safety


class _Action:
    def __init__(self, kind: str, button: str | None = None) -> None:
        self.kind = kind
        self.button = button


def test_safety_classifier_is_conservative_for_unknown_actions() -> None:
    assert classify_safety(_Action("unknown")) is SafetyClass.DESTRUCTIVE


def test_safety_classifier_distinguishes_observation_and_mutation() -> None:
    assert classify_safety(_Action("MOUSE_CLICK", "MIDDLE")) is SafetyClass.READ_ONLY
    assert classify_safety(_Action("MOUSE_CLICK", "RIGHT")) is SafetyClass.REVERSIBLE
    assert classify_safety(_Action("KEY_PRESS")) is SafetyClass.REVERSIBLE
