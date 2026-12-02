"""Conservative safety classification for recorded or proposed actions."""

from __future__ import annotations

from engine.resolve.models import SafetyClass


def classify_safety(action: object) -> SafetyClass:
    """Classify an action-like object without executing it.

    Unknown actions fail closed as destructive. A middle-button click is
    observation-only. Right/double clicks, scrolling, text, and key actions are
    reversible desktop mutations in this interface contract.
    """

    kind = str(getattr(action, "kind", "")).strip().upper()
    button = str(getattr(action, "button", "")).strip().upper()

    if kind in {"REPORT", "WINDOW_FOCUS", "WINDOW_TITLE_CHANGED"}:
        return SafetyClass.READ_ONLY
    if kind == "MOUSE_CLICK" and button == "MIDDLE":
        return SafetyClass.READ_ONLY
    if kind in {
        "MOUSE_CLICK",
        "SCROLL",
        "KEY_PRESS",
        "TEXT_INPUT",
        "DOUBLE_CLICK",
        "RIGHT_CLICK",
    }:
        return SafetyClass.REVERSIBLE
    return SafetyClass.DESTRUCTIVE
