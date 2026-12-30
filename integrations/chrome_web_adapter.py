"""Descriptor-driven replay adapter for the isolated Chrome provider.

The adapter turns the page element records observed over Chrome DevTools into
resolver candidates: DOM id, role, accessible name, nearest container label and
the element's site domain (for links, the validated link host; otherwise the
current page host). The existing resolver decides whether one candidate clearly
wins; this module never chooses by position or selector.

When a recorded descriptor carries a site clue and an element has no site
identity, that element is not offered as a candidate. If the page cannot be read
through DevTools, the adapter stops the step instead of falling back to a CSS
selector, so replay never guesses.
"""

from __future__ import annotations

import json
from typing import Any

from engine.errors import ExecutionError
from engine.resolve import Candidate, Clue, ClueKind
from engine.workflow import StepKind, StepResult, StepStatus, WorkflowStep
from integrations.chrome_devtools import BrowserError

#: Step kinds this adapter can resolve and perform on a web page.
WEB_STEP_KINDS: frozenset[StepKind] = frozenset({StepKind.INTERACT_PAGE_ELEMENT})

_FIELD_BY_KIND: dict[ClueKind, str] = {
    ClueKind.DOM_ID: "dom_id",
    ClueKind.ROLE: "role",
    ClueKind.NAME: "name",
    ClueKind.CONTAINER_TEXT: "container",
    ClueKind.DOMAIN: "domain",
}

_CLUE_GROUPS: dict[str, tuple[ClueKind, str]] = {
    "dom_id": (ClueKind.DOM_ID, "web.id"),
    "role": (ClueKind.ROLE, "web.role"),
    "name": (ClueKind.NAME, "web.name"),
    "container": (ClueKind.CONTAINER_TEXT, "web.container"),
    "domain": (ClueKind.DOMAIN, "web.domain"),
}

_READ_ERRORS = (BrowserError, ExecutionError, OSError, RuntimeError, ValueError)


def web_element_clues(record: dict[str, Any], *, ordinal: int | None = None) -> tuple[Clue, ...]:
    """Return independent clues for one page element record."""
    clues: list[Clue] = []
    for field in ("dom_id", "role", "name", "container", "domain"):
        value = record.get(field)
        if isinstance(value, str) and value.strip():
            kind, group = _CLUE_GROUPS[field]
            clues.append(Clue(kind, value.strip(), group))
    if ordinal is not None:
        clues.append(Clue(ClueKind.ORDINAL, str(ordinal), "web.ordinal"))
    return tuple(clues)


def web_element_identity(candidate: Candidate) -> dict[str, str]:
    """The observed identity fields used to re-find a chosen candidate."""
    identity = {"dom_id": "", "role": "", "name": "", "container": "", "domain": ""}
    for clue in candidate.clues:
        field = _FIELD_BY_KIND.get(clue.kind)
        if field is not None and not identity[field] and clue.value.strip():
            identity[field] = clue.value.strip()
    if not identity["dom_id"] and not identity["name"]:
        raise ExecutionError("Once cannot identify that element again by anything but its place.")
    return identity


class ChromeWebTargetAdapter:
    """Resolve, re-find and perform one descriptor step on a Chrome page."""

    def __init__(
        self,
        provider: Any,
        target_json: str,
        *,
        kinds: frozenset[StepKind] = WEB_STEP_KINDS,
    ) -> None:
        self._provider = provider
        self._target_json = target_json
        self._kinds = kinds
        self._last_readback = ""

    # ------------------------------------------------------------ adapter API

    def handles(self, step: WorkflowStep) -> bool:
        return step.kind in self._kinds

    def candidates(self, step: WorkflowStep) -> tuple[Candidate, ...]:
        """Observe the active page through DevTools and list its elements."""
        try:
            records = self._provider.web_page_elements(self._target_json)
        except _READ_ERRORS as error:
            raise ExecutionError(
                "The browser page could not be inspected through DevTools, so "
                f"Once stopped instead of guessing: {error}"
            ) from error
        if not isinstance(records, list):
            raise ExecutionError(
                "The browser page did not return readable elements through "
                "DevTools, so Once stopped instead of guessing."
            )
        descriptor = step.descriptor
        needs_domain = descriptor is not None and any(
            clue.kind is ClueKind.DOMAIN for clue in descriptor.clues
        )
        found: list[Candidate] = []
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                continue
            clues = web_element_clues(record, ordinal=index)
            if needs_domain and not any(clue.kind is ClueKind.DOMAIN for clue in clues):
                # Site identity is unavailable for this element: never risk
                # matching a same-named result from another site.
                continue
            found.append(
                Candidate(
                    candidate_id=f"web-{index}",
                    clues=clues,
                    ordinal=index,
                    enabled=bool(record.get("enabled", False)),
                )
            )
        return tuple(found)

    def observe(self, step: WorkflowStep) -> str:
        """Return the last typed readback, or the bounded page observation."""
        if self._last_readback:
            return self._last_readback
        try:
            return str(self._provider.web_page_observation(self._target_json))
        except _READ_ERRORS:
            return ""

    def perform(self, step: WorkflowStep, candidate: Candidate) -> StepResult:
        """Re-find the chosen element and click or type in the page."""
        try:
            target = json.loads(self._target_json)
        except (TypeError, ValueError):
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The browser step target is not valid JSON, so nothing was done.",
            )
        if not isinstance(target, dict):
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The browser step target must be a JSON object, so nothing was done.",
            )
        interaction = target.get("interaction", "click")
        if interaction not in {"click", "type"}:
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The page interaction is not supported, so nothing was done.",
            )
        text = target.get("text", "") if interaction == "type" else ""
        if not isinstance(text, str):
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The text to enter is malformed, so nothing was done.",
            )
        try:
            identity = web_element_identity(candidate)
        except ExecutionError as error:
            return StepResult(step.step_id, StepStatus.FAILED, str(error))
        try:
            outcome = self._provider.web_perform_action(
                self._target_json, identity, interaction, text
            )
        except _READ_ERRORS as error:
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The page action could not be completed through DevTools, so "
                f"nothing else was done: {error}",
            )
        if not isinstance(outcome, dict):
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The page action returned no result, so nothing was trusted.",
            )
        count = outcome.get("count", 0)
        if count == 0:
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The element is no longer on the page, so nothing was done.",
            )
        if count != 1:
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "More than one element now matches, so Once refused rather than guessing.",
            )
        refused = outcome.get("refused")
        if refused == "disabled":
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The element is disabled, so the action was refused.",
            )
        if refused == "password":
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The element is a password field; entering text was refused.",
            )
        if refused == "not editable":
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The element is not a text input, so typing was refused.",
            )
        evidence: list[str] = []
        if identity["domain"]:
            evidence.append(f"domain={identity['domain']}")
        if interaction == "click":
            evidence.extend(["clicked=true", "target_verified=true"])
            return StepResult(
                step.step_id,
                StepStatus.SUCCEEDED,
                "The page element was clicked.",
                evidence=tuple(evidence),
            )
        if outcome.get("readback") != text:
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "The element did not retain the entered text, so the step "
                "failed instead of trusting the write.",
                evidence=("readback_confirmed=false",),
            )
        self._last_readback = text
        evidence.extend([f"chars={len(text)}", "readback_confirmed=true"])
        return StepResult(
            step.step_id,
            StepStatus.SUCCEEDED,
            "The text was entered and read back from the element.",
            evidence=tuple(evidence),
        )
