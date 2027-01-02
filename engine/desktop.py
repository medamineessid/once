"""Explicit approval gate for desktop-automation workflows.

A workflow that contains desktop-mutating steps becomes runnable only through
a `DesktopApproval` produced by `approve_desktop_workflow`. The gate reuses the
same policy allowlist that the executor applies at runtime, so approval and
execution cannot disagree about which step kinds are permitted, and no other
code path can issue an execution-valid approval.
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import NoReturn, TypeGuard
from weakref import WeakKeyDictionary

from engine.errors import WorkflowValidationError
from engine.replay import (
    DESKTOP_INTERACTION_POLICY,
    MUTATING_DESKTOP_KINDS,
    ReplayExecutor,
    ReplayPolicy,
)
from engine.resolve.models import Clue, SafetyClass
from engine.workflow import (
    MAX_WORKFLOW_STEPS,
    ExpectedOutcome,
    StepDescriptor,
    StepKind,
    WaitBudget,
    Workflow,
    WorkflowStep,
)

MAX_DESKTOP_STEPS = 20


#: Policy used at desktop approval and execution time: allows all desktop/read
#: steps plus non-executing REPORT observation steps so recorded drafts with
#: observation-only steps can run and report PARTIALLY_PERFORMED honestly.
DESKTOP_EXECUTION_POLICY = ReplayPolicy(
    allowed_kinds=DESKTOP_INTERACTION_POLICY.allowed_kinds | frozenset({StepKind.REPORT}),
    max_steps=MAX_WORKFLOW_STEPS,
)


@dataclass(frozen=True, eq=False, init=False)
class DesktopApproval:
    """A gate-issued desktop approval; the only input the executor accepts."""

    workflow: Workflow
    approved_at: datetime
    _token: object = field(repr=False, compare=False)

    def __init__(self, workflow: Workflow, approved_at: datetime) -> None:
        raise TypeError("DesktopApproval must be created by approve_desktop_workflow.")

    def __copy__(self) -> DesktopApproval:
        raise TypeError("Desktop approvals are not transferable.")

    def __deepcopy__(self, _memo: dict[int, object]) -> DesktopApproval:
        raise TypeError("Desktop approvals are not transferable.")

    def __reduce_ex__(self, _protocol: int) -> NoReturn:
        raise TypeError("Desktop approvals are not transferable.")


@dataclass(frozen=True)
class _DesktopApprovalRegistration:
    token: object
    workflow: Workflow
    snapshot: Workflow
    confirmed_destructive_steps: frozenset[str]


_DESKTOP_APPROVALS: WeakKeyDictionary[DesktopApproval, _DesktopApprovalRegistration] = (
    WeakKeyDictionary()
)


def _has_builtin_workflow_types(workflow: object) -> bool:
    if type(workflow) is not Workflow:
        return False
    steps = getattr(workflow, "steps", None)
    if type(steps) is not tuple:
        return False
    for step in steps:
        if type(step) is not WorkflowStep:
            return False
        if step.descriptor is not None:
            descriptor = step.descriptor
            if type(descriptor) is not StepDescriptor or type(descriptor.clues) is not tuple:
                return False
            if any(type(clue) is not Clue for clue in descriptor.clues):
                return False
        if step.expected is not None and type(step.expected) is not ExpectedOutcome:
            return False
        if step.wait is not None and type(step.wait) is not WaitBudget:
            return False
    return True


def is_desktop_approval(value: object) -> TypeGuard[DesktopApproval]:
    """Check that the factory registered this approval and its unchanged workflow."""
    if type(value) is not DesktopApproval:
        return False
    registration = _DESKTOP_APPROVALS.get(value)
    if registration is None:
        return False
    workflow = getattr(value, "workflow", None)
    return (
        getattr(value, "_token", None) is registration.token
        and workflow is registration.workflow
        and _has_builtin_workflow_types(workflow)
        and registration.snapshot == workflow
    )


def approve_desktop_workflow(
    workflow: Workflow,
    *,
    allow_observations: bool = False,
    confirmed_destructive_steps: Iterable[str] = (),
) -> DesktopApproval:
    """Validate and approve one desktop workflow for exactly these steps.

    A ``DESTRUCTIVE`` step stays refused unless a person explicitly confirms
    that exact step. The confirmation is bound to this approval only; it is
    never stored on the workflow and never reused by a later run.
    """
    if not _has_builtin_workflow_types(workflow):
        raise WorkflowValidationError("Only built-in workflow definitions can be approved.")
    snapshot = deepcopy(workflow)
    policy = DESKTOP_EXECUTION_POLICY if allow_observations else DESKTOP_INTERACTION_POLICY
    executor = ReplayExecutor(policy)
    executor.validate(snapshot)
    steps_by_id = {step.step_id: step for step in workflow.steps}
    confirmed: set[str] = set()
    for step_id in confirmed_destructive_steps:
        if not isinstance(step_id, str) or step_id not in steps_by_id:
            raise WorkflowValidationError(
                "A confirmed step is not part of this workflow, so the approval was refused."
            )
        if steps_by_id[step_id].safety is not SafetyClass.DESTRUCTIVE:
            raise WorkflowValidationError(
                f"Step {step_id} is not marked as able to delete or change data, so "
                "confirming it was refused."
            )
        confirmed.add(step_id)
    token = object()
    approval = object.__new__(DesktopApproval)
    object.__setattr__(approval, "workflow", workflow)
    object.__setattr__(approval, "approved_at", datetime.now(UTC))
    object.__setattr__(approval, "_token", token)
    _DESKTOP_APPROVALS[approval] = _DesktopApprovalRegistration(
        token=token,
        workflow=workflow,
        snapshot=snapshot,
        confirmed_destructive_steps=frozenset(confirmed),
    )
    return approval


def workflow_for_desktop_execution(approval: object) -> Workflow:
    """Return an isolated copy of the exact workflow validated by the gate."""
    if not is_desktop_approval(approval):
        raise WorkflowValidationError(
            "Only a workflow approved through the desktop approval gate can run desktop actions."
        )
    registration = _DESKTOP_APPROVALS.get(approval)
    if registration is None:
        raise WorkflowValidationError(
            "Only a workflow approved through the desktop approval gate can run desktop actions."
        )
    return deepcopy(registration.snapshot)


def confirmed_destructive_steps(approval: object) -> frozenset[str]:
    """Return the destructive step ids a person explicitly confirmed for this approval."""
    if not is_desktop_approval(approval):
        raise WorkflowValidationError(
            "Only a workflow approved through the desktop approval gate can run desktop actions."
        )
    registration = _DESKTOP_APPROVALS.get(approval)
    if registration is None:
        raise WorkflowValidationError(
            "Only a workflow approved through the desktop approval gate can run desktop actions."
        )
    return registration.confirmed_destructive_steps


def mutating_kind_names(workflow: Workflow) -> tuple[str, ...]:
    """Return the mutating step kinds a desktop workflow contains, for the UI."""
    return tuple(step.kind.value for step in workflow.steps if step.kind in MUTATING_DESKTOP_KINDS)


def requires_desktop_approval(workflow: Workflow) -> bool:
    """True when any step mutates the desktop instead of only inspecting it."""
    return any(
        isinstance(step.kind, StepKind) and step.kind in MUTATING_DESKTOP_KINDS
        for step in workflow.steps
    )
