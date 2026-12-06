"""Independently probe the per-use cloud consent gate.

The probe uses a fake poster, so no request can leave the machine. It asks:

1. With no consent, does analysis stay local with zero poster calls?
2. With consent, a fake key, and a fake provider answer, is there exactly one call?

Verdicts:

``0 network calls / 1 network call``  consent gate works
``CONSENT GATE MISSING``              analyze_recording has no allow_cloud parameter
``CONSENT PROBE FAILED``              a call happened without consent, or none with it

Run from the repository root::

    ./.venv/Scripts/python.exe scripts/probe_consent.py
"""

from __future__ import annotations

import inspect
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from ai.analyze_recording import analyze_recording  # noqa: E402
from ai.models import AnalysisRequest  # noqa: E402
from recorder.drafts import RawDraft  # noqa: E402

Poster = Callable[[str, dict[str, str], bytes], bytes]

PROVIDER_KEYS = ("GEMINI_API_KEY", "ANTHROPIC_API_KEY")


class FakeCredentials:
    """A fake key source; the value is never used for a real request."""

    def get(self, name: str) -> str:
        return "probe-key" if name in PROVIDER_KEYS else ""


def request() -> AnalysisRequest:
    """A minimal redacted recording: one observed action, no screenshots."""
    return AnalysisRequest(RawDraft("consent-probe", ()))


class RefusingPoster:
    """Fail loudly if anything tries to send recording data without consent."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str], body: bytes) -> bytes:
        self.calls.append(url)
        raise AssertionError(f"Network call without consent: {url}")


class CountingPoster:
    """A fixed, provider-shaped answer; counts how often it was requested."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str], body: bytes) -> bytes:
        self.calls.append(url)
        answer = {
            "goal": "Review the recorded observations.",
            "workflow": {
                "workflow_id": "consent-probe-workflow",
                "name": "Consent probe draft",
                "steps": [
                    {
                        "step_id": "step-1",
                        "name": "Observation",
                        "kind": "REPORT",
                        "message": "Observation recorded.",
                    }
                ],
            },
        }
        payload = {"candidates": [{"content": {"parts": [{"text": json.dumps(answer)}]}}]}
        return json.dumps(payload).encode("utf-8")


def consent_gate_present(function: Callable[..., Any]) -> bool:
    """True only when callers can explicitly deny or allow cloud analysis."""
    return "allow_cloud" in inspect.signature(function).parameters


def verdict(no_consent_calls: int, consent_calls: int) -> tuple[str, int]:
    """Return the printed verdict and the process exit code."""
    if no_consent_calls == 0 and consent_calls == 1:
        return "0 network calls / 1 network call", 0
    return "CONSENT PROBE FAILED", 1


def call_analysis(options: dict[str, Any]) -> Any:
    """Call with runtime options; the gate is checked before any call is made.

    Building the options at runtime keeps this probe analysable both before and
    after ``analyze_recording`` gains its ``allow_cloud`` parameter.
    """
    return analyze_recording(request(), **options)


def main() -> int:
    if not consent_gate_present(analyze_recording):
        print("CONSENT GATE MISSING")
        return 1

    refusing = RefusingPoster()
    try:
        local_draft = call_analysis({"allow_cloud": False, "poster": refusing})
    except AssertionError:
        print("CONSENT PROBE FAILED: data left the machine without consent")
        return 1
    print(f"no consent: {len(refusing.calls)} network calls")
    if not getattr(local_draft, "workflow", None):
        print("CONSENT PROBE FAILED: no local draft returned")
        return 1

    poster = CountingPoster()
    call_analysis(
        {
            "allow_cloud": True,
            "credentials": FakeCredentials(),
            "poster": poster,
        }
    )
    print(f"with consent: {len(poster.calls)} network call")
    message, code = verdict(0, len(poster.calls))
    print(message)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
