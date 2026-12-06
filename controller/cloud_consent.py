"""Controller policy for optional cloud analysis; no choice is persisted."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Protocol

from ai.analyze_recording import (
    ANTHROPIC_MESSAGES_URL,
    DEFAULT_PROVIDER,
    GEMINI_GENERATE_URL,
    SUPPORTED_PROVIDERS,
)
from ai.credentials import configured_anthropic_key, configured_gemini_key
from ai.models import AnalysisRequest, ProviderDraft

EndpointLookup = Callable[[str], str | None]
ConsentAsk = Callable[[str, str], bool]


class AnalysisService(Protocol):
    """The controller service boundary used for recording analysis."""

    def analyze_recording(
        self, request: AnalysisRequest, *, allow_cloud: bool = False
    ) -> ProviderDraft: ...


_ENDPOINTS: dict[str, str] = {
    "gemini": GEMINI_GENERATE_URL,
    "anthropic": ANTHROPIC_MESSAGES_URL,
}
_KEY_LOOKUPS: dict[str, Callable[[], str | None]] = {
    "gemini": configured_gemini_key,
    "anthropic": configured_anthropic_key,
}


def configured_cloud_provider(
    *,
    provider: str | None = None,
    key_lookup: EndpointLookup | None = None,
) -> tuple[str, str] | None:
    """Return ``(provider, endpoint)`` only when a key is configured.

    A missing provider name, an unknown provider, or a missing key all mean
    "stay local". Nothing here reads or writes a consent preference.
    """
    selected = (provider or os.environ.get("ONCE_LLM_PROVIDER") or DEFAULT_PROVIDER).strip().lower()
    if selected not in SUPPORTED_PROVIDERS:
        return None
    has_key = key_lookup or (lambda name: bool(_KEY_LOOKUPS[name]()))
    if not has_key(selected):
        return None
    endpoint = _ENDPOINTS[selected]
    return selected, endpoint


def analyze_with_consent(
    request: AnalysisRequest,
    service: AnalysisService,
    *,
    setup: tuple[str, str] | None,
    ask: ConsentAsk,
) -> ProviderDraft:
    """Analyse locally by default; ask only when a cloud key is configured.

    ``ask`` is supplied by the UI and is never called when no provider is
    configured. The answer is used for this request only and is not stored.
    """
    if setup is None:
        return service.analyze_recording(request, allow_cloud=False)
    provider, endpoint = setup
    allow_cloud = ask(provider, endpoint)
    return service.analyze_recording(request, allow_cloud=allow_cloud)
