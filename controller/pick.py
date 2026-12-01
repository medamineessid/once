"""Controller service that turns a read-only pick into a workflow descriptor."""

from __future__ import annotations

from dataclasses import dataclass

from engine.workflow import StepDescriptor
from integrations.pick_mode import (
    IDENTITY_REFUSAL,
    PickMode,
    PickOutcome,
    PickRefusal,
)
from integrations.uia_adapter import descriptor_from_element


@dataclass(frozen=True)
class PickResult:
    """The descriptor to attach, or a plain sentence explaining why not."""

    descriptor: StepDescriptor | None
    message: str | None = None

    @property
    def accepted(self) -> bool:
        return self.descriptor is not None


class PickService:
    """Panel-scoped pick mode plus the controller-only descriptor conversion."""

    def __init__(self, mode: PickMode | None = None) -> None:
        self._mode = mode

    def bind(self, mode: PickMode) -> None:
        """Attach the panel's pick mode. The hotkey is still off until start()."""
        self._mode = mode

    def start(self) -> None:
        """Register the hotkey while the repair panel is open."""
        if self._mode is not None:
            self._mode.start()

    def stop(self) -> None:
        """Unregister the hotkey when the repair panel closes."""
        if self._mode is not None:
            self._mode.stop()

    @property
    def active(self) -> bool:
        return self._mode is not None and self._mode.active

    def convert(self, outcome: PickOutcome) -> PickResult:
        """Convert one pick outcome using the shared UIA descriptor helper."""
        if isinstance(outcome, PickRefusal):
            return PickResult(None, outcome.message)
        descriptor = descriptor_from_element(
            outcome.element,
            position=(outcome.x, outcome.y),
            process=outcome.process_name,
        )
        if descriptor is None:
            return PickResult(None, IDENTITY_REFUSAL)
        return PickResult(descriptor)

    def pick(self) -> PickResult:
        """Pick now and convert the result in one call."""
        if self._mode is None:
            return PickResult(None, "Pick mode is not available.")
        return self.convert(self._mode.pick())
