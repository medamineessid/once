"""Cloud consent is per recording, local by default, and never persisted."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel

from ai.models import AnalysisRequest, ProviderDraft
from ai.provider import deterministic_recording_provider
from controller import cloud_consent
from controller.cloud_consent import analyze_with_consent, configured_cloud_provider
from controller.service import WorkflowService
from recorder.drafts import RawDraft
from ui.dialogs.cloud_consent import (
    LOCAL_LABEL,
    NOT_SENT_TEXT,
    SEND_LABEL,
    SENT_TEXT,
    CloudConsentDialog,
)

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"


def _request() -> AnalysisRequest:
    return AnalysisRequest(RawDraft(recording_id="consent-test", actions=()))


class FakeService:
    """Records consent decisions without any provider or network access."""

    def __init__(self) -> None:
        self.allow_cloud_calls: list[bool] = []

    def analyze_recording(
        self, request: AnalysisRequest, *, allow_cloud: bool = False
    ) -> ProviderDraft:
        self.allow_cloud_calls.append(allow_cloud)
        return deterministic_recording_provider().analyze(request)


def test_no_key_uses_local_without_a_dialog(monkeypatch) -> None:
    monkeypatch.delenv("ONCE_LLM_PROVIDER", raising=False)
    monkeypatch.setattr(
        cloud_consent,
        "_KEY_LOOKUPS",
        {"gemini": lambda: None, "anthropic": lambda: None},
    )
    assert configured_cloud_provider() is None

    def forbidden_ask(provider: str, endpoint: str) -> bool:
        raise AssertionError("No consent dialog may open without a configured key")

    service = FakeService()
    proposal = analyze_with_consent(_request(), service, setup=None, ask=forbidden_ask)
    assert isinstance(proposal, ProviderDraft)
    assert service.allow_cloud_calls == [False]


def test_dialog_default_is_local(qtbot) -> None:
    dialog = CloudConsentDialog("gemini", ENDPOINT)
    qtbot.addWidget(dialog)

    assert dialog.local_button.text() == LOCAL_LABEL
    assert dialog.local_button.isDefault() is True
    assert dialog.send_button.text() == SEND_LABEL
    assert dialog.send_button.isDefault() is False

    QTimer.singleShot(0, dialog.local_button.click)
    assert dialog.ask() is False


def test_dialog_states_exactly_what_is_and_is_not_sent(qtbot) -> None:
    dialog = CloudConsentDialog("gemini", ENDPOINT)
    qtbot.addWidget(dialog)

    assert dialog.provider_text == "Provider: gemini"
    assert dialog.endpoint_text == f"Endpoint: {ENDPOINT}"
    assert dialog.sent_text == SENT_TEXT
    assert dialog.not_sent_text == NOT_SENT_TEXT
    assert "typed text" in dialog.sent_text.casefold()
    assert "application paths" in dialog.sent_text.casefold()
    assert "password fields" in dialog.not_sent_text.casefold()
    assert "screenshots" in dialog.not_sent_text.casefold()
    assert "clipboard" in dialog.not_sent_text.casefold()


@pytest.mark.parametrize("width", [960, 1600])
def test_dialog_has_no_clipped_text_or_overflow(qtbot, width: int) -> None:
    dialog = CloudConsentDialog("gemini", ENDPOINT)
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.resize(width, 430)
    qtbot.wait(30)

    for label in dialog.findChildren(QLabel):
        assert label.width() >= label.minimumSizeHint().width(), label.text()
        assert label.height() >= label.minimumSizeHint().height(), label.text()
        assert label.geometry().right() <= dialog.width(), label.text()


def test_dialog_grows_to_fit_its_layout_and_buttons_stay_apart(qtbot) -> None:
    """A word-wrapped dialog must not squeeze its last two items together."""
    dialog = CloudConsentDialog("gemini", ENDPOINT)
    qtbot.addWidget(dialog)
    dialog.show()
    qtbot.wait(60)

    layout = dialog.layout()
    assert dialog.height() >= layout.totalHeightForWidth(dialog.width())
    local, send = dialog.local_button, dialog.send_button
    gap = send.geometry().top() - local.geometry().bottom() - 1
    assert gap >= 0, f"buttons overlap by {-gap} px"


def test_local_choice_calls_the_service_with_false() -> None:
    service = FakeService()
    proposal = analyze_with_consent(
        _request(), service, setup=("gemini", ENDPOINT), ask=lambda *_: False
    )
    assert isinstance(proposal, ProviderDraft)
    assert service.allow_cloud_calls == [False]


def test_consent_choice_calls_the_service_with_true() -> None:
    service = FakeService()
    proposal = analyze_with_consent(
        _request(), service, setup=("gemini", ENDPOINT), ask=lambda *_: True
    )
    assert isinstance(proposal, ProviderDraft)
    assert service.allow_cloud_calls == [True]


def test_choice_is_not_persisted() -> None:
    seen: list[tuple[str, str]] = []

    def ask(provider: str, endpoint: str) -> bool:
        seen.append((provider, endpoint))
        return True

    service = FakeService()
    for _ in range(2):
        analyze_with_consent(_request(), service, setup=("gemini", ENDPOINT), ask=ask)

    assert seen == [("gemini", ENDPOINT), ("gemini", ENDPOINT)]
    assert service.allow_cloud_calls == [True, True]


def test_service_forwards_consent_to_the_ai_boundary(monkeypatch, tmp_path) -> None:
    seen: list[bool] = []

    def fake_analyze(request: AnalysisRequest, *, allow_cloud: bool = False) -> ProviderDraft:
        seen.append(allow_cloud)
        return deterministic_recording_provider().analyze(request)

    monkeypatch.setattr("controller.service.analyze_recording", fake_analyze)
    service = WorkflowService(workflow_directory=tmp_path / "workflows")
    proposal = service.analyze_recording(_request(), allow_cloud=False)
    assert isinstance(proposal, ProviderDraft)
    assert seen == [False]
