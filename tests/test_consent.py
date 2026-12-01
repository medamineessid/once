"""Pilot decision D-S2: cloud analysis needs explicit per-use consent.

The fake posters make any unexpected request fail the test, so these checks
hold at the real network boundary, not just at the UI.
"""

from __future__ import annotations

import inspect
import json

from ai.analyze_recording import analyze_recording
from ai.models import AnalysisRequest, ProviderDraft
from recorder.drafts import RawDraft

ANSWER = {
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


class FakeCredentials:
    """A fake key source; the value never leaves the machine."""

    def get(self, name: str) -> str:
        return "probe-key" if name == "GEMINI_API_KEY" else ""


class RefusingPoster:
    """Fail loudly if anything tries to send recording data without consent."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str], body: bytes) -> bytes:
        self.calls.append(url)
        raise AssertionError(f"Network call without consent: {url}")


class CountingPoster:
    """A fixed, provider-shaped answer; counts requests."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, url: str, headers: dict[str, str], body: bytes) -> bytes:
        self.calls.append(url)
        envelope = {"candidates": [{"content": {"parts": [{"text": json.dumps(ANSWER)}]}}]}
        return json.dumps(envelope).encode("utf-8")


def _request() -> AnalysisRequest:
    return AnalysisRequest(RawDraft("consent-test", ()))


def test_allow_cloud_defaults_to_false() -> None:
    parameter = inspect.signature(analyze_recording).parameters["allow_cloud"]
    assert parameter.default is False


def test_analyze_recording_defaults_to_local_without_any_request() -> None:
    poster = RefusingPoster()
    proposal = analyze_recording(_request(), poster=poster)
    assert isinstance(proposal, ProviderDraft)
    assert poster.calls == []


def test_denied_consent_stays_local_even_with_a_configured_key(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "configured-key")
    poster = RefusingPoster()
    proposal = analyze_recording(_request(), allow_cloud=False, poster=poster)
    assert isinstance(proposal, ProviderDraft)
    assert poster.calls == []


def test_analyze_recording_uses_cloud_only_when_allowed() -> None:
    poster = CountingPoster()
    proposal = analyze_recording(
        _request(),
        allow_cloud=True,
        credentials=FakeCredentials(),
        poster=poster,
    )
    assert isinstance(proposal, ProviderDraft)
    assert len(poster.calls) == 1
