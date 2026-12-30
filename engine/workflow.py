"""Deterministic orchestration of declarative workflow steps."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from .errors import ExecutionError, WorkflowValidationError
from .resolve.models import Clue, ClueKind, SafetyClass, Surface, TargetDescriptor

RETRY_DELAY_SECONDS = 0.4
MAX_WORKFLOW_STEPS = 100
MAX_TEXT_LENGTH = 500
MAX_DESCRIPTOR_CLUES = 32
MAX_CLUE_VALUE_LENGTH = 500
MAX_EXPECTED_VALUE_LENGTH = 500
MIN_POLL_INTERVAL_SECONDS = 0.05
MAX_POLL_INTERVAL_SECONDS = 2.0


class StepKind(StrEnum):
    """Built-in step behaviours available without external integrations."""

    REPORT = "REPORT"
    FAIL = "FAIL"
    INSPECT_PATH = "INSPECT_PATH"
    VERIFY_PATH_EXISTS = "VERIFY_PATH_EXISTS"
    INSPECT_WINDOW = "INSPECT_WINDOW"
    INSPECT_UI_ELEMENT = "INSPECT_UI_ELEMENT"
    LAUNCH_APPLICATION = "LAUNCH_APPLICATION"
    WAIT_WINDOW = "WAIT_WINDOW"
    CLICK_UI_ELEMENT = "CLICK_UI_ELEMENT"
    DOUBLE_CLICK_UI_ELEMENT = "DOUBLE_CLICK_UI_ELEMENT"
    RIGHT_CLICK_UI_ELEMENT = "RIGHT_CLICK_UI_ELEMENT"
    SCROLL_UI_ELEMENT = "SCROLL_UI_ELEMENT"
    TYPE_TEXT = "TYPE_TEXT"
    PRESS_SHORTCUT = "PRESS_SHORTCUT"
    PRESS_KEYS = "PRESS_KEYS"
    FOCUS_WINDOW = "FOCUS_WINDOW"
    VERIFY_FILE_TEXT = "VERIFY_FILE_TEXT"
    CLOSE_APPLICATION = "CLOSE_APPLICATION"
    LAUNCH_BROWSER = "LAUNCH_BROWSER"
    NAVIGATE_BROWSER = "NAVIGATE_BROWSER"
    INSPECT_PAGE = "INSPECT_PAGE"
    FIND_PAGE_ELEMENT = "FIND_PAGE_ELEMENT"
    INTERACT_PAGE_ELEMENT = "INTERACT_PAGE_ELEMENT"
    WAIT_PAGE = "WAIT_PAGE"


class PostconditionKind(StrEnum):
    """Built-in checks that may be required after a step succeeds."""

    PATH_EXISTS = "PATH_EXISTS"


class StepStatus(StrEnum):
    """Lifecycle state of one workflow step."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    VERIFIED = "VERIFIED"
    INCONCLUSIVE = "INCONCLUSIVE"
    #: The step recorded an observation only; nothing was performed.
    OBSERVED = "OBSERVED"


#: Step statuses that let a run continue to its next step.
CONTINUING_STEP_STATUSES: frozenset[StepStatus] = frozenset(
    {StepStatus.SUCCEEDED, StepStatus.VERIFIED, StepStatus.OBSERVED}
)

#: Step statuses that prove a step really performed or verified something.
PERFORMED_STEP_STATUSES: frozenset[StepStatus] = frozenset(
    {StepStatus.SUCCEEDED, StepStatus.VERIFIED}
)


class WorkflowStatus(StrEnum):
    """Lifecycle state of a workflow run."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    #: The run finished, nothing failed, and nothing was performed.
    OBSERVATION_ONLY = "OBSERVATION_ONLY"
    #: At least one step was performed and at least one step was observation-only.
    PARTIALLY_PERFORMED = "PARTIALLY_PERFORMED"


class ExpectedKind(StrEnum):
    """What an action promises to change, checked after it runs."""

    PATH_EXISTS = "PATH_EXISTS"
    TEXT_APPEARS = "TEXT_APPEARS"
    TEXT_DISAPPEARS = "TEXT_DISAPPEARS"
    VALUE_EQUALS = "VALUE_EQUALS"
    URL_MATCHES = "URL_MATCHES"
    ELEMENT_ENABLED = "ELEMENT_ENABLED"
    WINDOW_TITLE = "WINDOW_TITLE"
    FOCUSED_ELEMENT = "FOCUSED_ELEMENT"


#: Expected outcomes that cannot be verified without saying what to look for.
VALUE_REQUIRED_EXPECTATIONS: frozenset[ExpectedKind] = frozenset(
    {
        ExpectedKind.TEXT_APPEARS,
        ExpectedKind.TEXT_DISAPPEARS,
        ExpectedKind.VALUE_EQUALS,
        ExpectedKind.URL_MATCHES,
        ExpectedKind.WINDOW_TITLE,
        ExpectedKind.FOCUSED_ELEMENT,
    }
)


@dataclass(frozen=True)
class ExpectedOutcome:
    """The observable result a step must produce to count as successful."""

    kind: ExpectedKind
    value: str = ""


class WaitCondition(StrEnum):
    """The observable condition a bounded wait polls for."""

    ELEMENT_PRESENT = "ELEMENT_PRESENT"
    ELEMENT_ENABLED = "ELEMENT_ENABLED"
    TEXT_APPEARS = "TEXT_APPEARS"


@dataclass(frozen=True)
class WaitBudget:
    """A bounded poll instead of a fixed sleep (docs/SMART_REPLAY.md §8)."""

    condition: WaitCondition
    timeout_seconds: float = 15.0
    poll_interval_seconds: float = 0.2


@dataclass(frozen=True)
class StepDescriptor:
    """What a recorded step meant, as independent clues (never just a point)."""

    surface: Surface
    clues: tuple[Clue, ...]
    position_hint: tuple[int, int] | None = None

    def to_target(self, safety: SafetyClass) -> TargetDescriptor:
        """Return the resolver's view of this descriptor with the step's safety."""
        return TargetDescriptor(
            surface=self.surface,
            clues=self.clues,
            safety=safety,
            position_hint=self.position_hint,
        )


#: Step kinds that provably cannot change anything on the machine.
READ_ONLY_STEP_KINDS: frozenset[StepKind] = frozenset(
    {
        StepKind.REPORT,
        StepKind.FAIL,
        StepKind.INSPECT_PATH,
        StepKind.VERIFY_PATH_EXISTS,
        StepKind.INSPECT_WINDOW,
        StepKind.INSPECT_UI_ELEMENT,
        StepKind.VERIFY_FILE_TEXT,
        StepKind.INSPECT_PAGE,
        StepKind.FIND_PAGE_ELEMENT,
        StepKind.WAIT_PAGE,
        StepKind.WAIT_WINDOW,
    }
)


@dataclass(frozen=True)
class WorkflowStep:
    """A bounded, declarative step with no executable user-supplied code."""

    step_id: str
    name: str
    kind: StepKind
    message: str
    target: str | None = None
    max_attempts: int = 1
    postcondition: PostconditionKind | None = None
    timeout_seconds: float = 30.0
    descriptor: StepDescriptor | None = None
    expected: ExpectedOutcome | None = None
    safety: SafetyClass | None = None
    wait: WaitBudget | None = None

    def __post_init__(self) -> None:
        """Normalise the intent fields so the two encodings cannot disagree.

        ``postcondition`` is the schema 1-3 spelling of ``expected``. Whichever
        one a caller supplies, the other is derived here, so a workflow loaded
        from an old file and a workflow built from a new one compare equal.

        An undeclared safety class is derived from the kind: read-only kinds are
        provably harmless, everything else must be confirmed by a person.
        """
        if self.safety is None:
            derived = (
                SafetyClass.READ_ONLY
                if self.kind in READ_ONLY_STEP_KINDS
                else SafetyClass.DESTRUCTIVE
            )
            object.__setattr__(self, "safety", derived)
        if self.postcondition is not None and self.expected is None:
            object.__setattr__(self, "expected", ExpectedOutcome(ExpectedKind.PATH_EXISTS, ""))
        if (
            self.expected is not None
            and self.expected.kind is ExpectedKind.PATH_EXISTS
            and self.postcondition is None
        ):
            object.__setattr__(self, "postcondition", PostconditionKind.PATH_EXISTS)


@dataclass(frozen=True)
class Workflow:
    """A named, ordered workflow definition."""

    workflow_id: str
    name: str
    steps: tuple[WorkflowStep, ...]


#: Exact wording for a step an earlier run already completed.
NOT_REPEATED_MESSAGE = "Not repeated: completed in an earlier run."

#: Step fields a repair target depends on. Changing any of them makes a saved
#: target stale, so the fingerprint covers exactly these and nothing else.
_FINGERPRINT_STEP_FIELDS = (
    "step_id",
    "name",
    "kind",
    "message",
    "target",
    "max_attempts",
    "postcondition",
    "timeout_seconds",
    "descriptor",
    "expected",
    "safety",
    "wait",
)


def _descriptor_payload(descriptor: StepDescriptor | None) -> dict[str, object] | None:
    """Return the canonical, JSON-ready form of a step descriptor."""
    if descriptor is None:
        return None
    return {
        "surface": descriptor.surface.value,
        "clues": [
            {"kind": clue.kind.value, "value": clue.value, "group": clue.group}
            for clue in descriptor.clues
        ],
        "position_hint": list(descriptor.position_hint) if descriptor.position_hint else None,
    }


def _fingerprint_payload(step: WorkflowStep) -> dict[str, object]:
    """Return the executed fields of one step, in a stable JSON-ready shape."""
    return {
        "step_id": step.step_id,
        "name": step.name,
        "kind": step.kind.value,
        "message": step.message,
        "target": step.target,
        "max_attempts": step.max_attempts,
        "postcondition": None if step.postcondition is None else step.postcondition.value,
        "timeout_seconds": step.timeout_seconds,
        "descriptor": _descriptor_payload(step.descriptor),
        "expected": (
            None
            if step.expected is None
            else {"kind": step.expected.kind.value, "value": step.expected.value}
        ),
        "safety": None if step.safety is None else step.safety.value,
        "wait": (
            None
            if step.wait is None
            else {
                "condition": step.wait.condition.value,
                "timeout_seconds": step.wait.timeout_seconds,
                "poll_interval_seconds": step.wait.poll_interval_seconds,
            }
        ),
    }


def workflow_fingerprint(workflow: Workflow) -> str:
    """Return the identity of a workflow's executed steps.

    A saved repair target is only valid for the exact steps it was picked
    against. Any change to a step order or an executed field produces a
    different fingerprint, so a stale target is refused instead of applied.
    """
    payload = [_fingerprint_payload(step) for step in workflow.steps]
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class StepResolution:
    """Why a target was chosen, kept for the run report and the Activity page.

    ``strategy`` names the clue kinds that identified the candidate, ``differed``
    says what no longer matches the recording, so a report can explain a
    resolution months later without replaying it.
    """

    decision: str
    strategy: tuple[str, ...]
    confidence: int
    alternatives: tuple[str, ...]
    differed: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class StepResult:
    """The observable result of one step."""

    step_id: str
    status: StepStatus
    message: str
    evidence: tuple[str, ...] = ()
    resolution: StepResolution | None = None


@dataclass(frozen=True)
class WorkflowRun:
    """A complete immutable snapshot of workflow execution state."""

    run_id: str
    workflow_id: str
    status: WorkflowStatus
    results: tuple[StepResult, ...]
    started_at: datetime
    finished_at: datetime


def _final_status(results: Sequence[StepResult], *, performed_any: bool) -> WorkflowStatus:
    """Decide a finished run's status from its real results (see run-outcomes.md).

    Failures keep priority; otherwise a run that performed nothing is honest
    about it instead of claiming success, and a mixed run reports
    PARTIALLY_PERFORMED.
    """
    if any(result.status is StepStatus.FAILED for result in results):
        return WorkflowStatus.FAILED
    if not performed_any:
        return WorkflowStatus.OBSERVATION_ONLY
    if any(result.status is StepStatus.OBSERVED for result in results):
        return WorkflowStatus.PARTIALLY_PERFORMED
    return WorkflowStatus.SUCCEEDED


CancelCheck = Callable[[], bool]
ProgressCallback = Callable[[StepResult], None]


class SmartReplayProvider(Protocol):
    """Optional smart-replay layer consulted only for descriptor steps."""

    def handles(self, step: WorkflowStep) -> bool: ...

    def run_step(self, step: WorkflowStep, cancel_check: CancelCheck) -> StepResult: ...


WindowInspector = Callable[[str], tuple[str, ...]]
UIElementInspector = Callable[[str], tuple[str, ...]]

#: Per-step wait/launch bound; keeps desktop interactions from running unbounded.
MIN_STEP_TIMEOUT_SECONDS = 0.5
MAX_STEP_TIMEOUT_SECONDS = 60.0
DEFAULT_STEP_TIMEOUT_SECONDS = 30.0

MAX_ARGUMENT_COUNT = 16
MAX_ARGUMENT_LENGTH = 200
MAX_TEXT_FILE_BYTES = 65_536

ALLOWED_SHORTCUTS: tuple[str, ...] = (
    "ctrl+s",
    "ctrl+a",
    "ctrl+c",
    "ctrl+v",
    "ctrl+x",
    "ctrl+z",
    "ctrl+y",
    "enter",
    "escape",
    "tab",
)

ALLOWED_KEY_NAMES: frozenset[str] = frozenset(
    {
        "enter",
        "escape",
        "tab",
        "space",
        "backspace",
        "delete",
        "insert",
        "home",
        "end",
        "pageup",
        "pagedown",
        "arrowup",
        "arrowdown",
        "arrowleft",
        "arrowright",
        *(f"f{number}" for number in range(1, 13)),
    }
)
ALLOWED_KEY_MODIFIERS: frozenset[str] = frozenset({"ctrl", "alt", "shift"})
#: Combinations that log out, switch away, close, or interrupt the whole
#: desktop. They are refused by name, whatever order the recording used.
REFUSED_KEY_COMBINATIONS: frozenset[str] = frozenset(
    {
        "alt+f4",
        "alt+tab",
        "ctrl+alt+delete",
        "ctrl+shift+escape",
    }
)


def _canonical_key_combination(combination: str) -> str:
    """Sort the modifiers so their order cannot hide a refused combination."""
    parts = combination.split("+")
    return "+".join([*sorted(parts[:-1]), parts[-1]])


#: The same combinations with modifiers sorted, so extra or reordered
#: modifiers cannot slip past the named refusal.
_REFUSED_KEY_COMBINATIONS_CANONICAL: frozenset[str] = frozenset(
    _canonical_key_combination(combination) for combination in REFUSED_KEY_COMBINATIONS
)
MIN_SCROLL_NOTCHES = 1
MAX_SCROLL_NOTCHES = 10

ALLOWED_INTERACTIONS: frozenset[str] = frozenset({"invoke", "toggle", "select"})
#: URL schemes the NAVIGATE_BROWSER step may use. Anything else (file:, ftp:,
#: chrome:, javascript:, data:, custom app schemes) is refused at validation.
ALLOWED_URL_SCHEMES: frozenset[str] = frozenset({"http", "https"})

MAX_URL_LENGTH = 2_048
MAX_PAGE_TEXT_CHARS = 20_000
MAX_PAGE_ELEMENT_TEXT_CHARS = 2_000
MAX_SELECTOR_LENGTH = 256
MAX_BROWSER_TEXT_VALUE_LENGTH = 500

VALID_CDP_PORT_MIN = 1024
VALID_CDP_PORT_MAX = 65_535

PAGE_CONDITION_FIELDS = frozenset({"title", "url", "text"})

PAGE_INTERACTIONS = frozenset({"click", "type"})

#: Browser step kinds that require the isolated DevTools provider.
BROWSER_PROVIDER_KINDS = frozenset(
    {
        StepKind.LAUNCH_BROWSER,
        StepKind.NAVIGATE_BROWSER,
        StepKind.INSPECT_PAGE,
        StepKind.FIND_PAGE_ELEMENT,
        StepKind.INTERACT_PAGE_ELEMENT,
        StepKind.WAIT_PAGE,
    }
)

#: Step kinds that require a desktop interaction provider (OS/adapter layer).
DESKTOP_PROVIDER_KINDS = frozenset(
    {
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
        StepKind.WAIT_WINDOW,
        StepKind.CLICK_UI_ELEMENT,
        StepKind.DOUBLE_CLICK_UI_ELEMENT,
        StepKind.RIGHT_CLICK_UI_ELEMENT,
        StepKind.SCROLL_UI_ELEMENT,
        StepKind.TYPE_TEXT,
        StepKind.PRESS_SHORTCUT,
        StepKind.PRESS_KEYS,
        StepKind.FOCUS_WINDOW,
    }
)

#: Provider kinds that change state, so a READ_ONLY safety label on one of them
#: is inconsistent and must fail closed. SCROLL_UI_ELEMENT and FOCUS_WINDOW are
#: deliberately absent: their documented class is READ_ONLY.
_STATE_CHANGING_STEP_KINDS = frozenset(
    {
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
        StepKind.CLICK_UI_ELEMENT,
        StepKind.DOUBLE_CLICK_UI_ELEMENT,
        StepKind.RIGHT_CLICK_UI_ELEMENT,
        StepKind.TYPE_TEXT,
        StepKind.PRESS_SHORTCUT,
        StepKind.PRESS_KEYS,
        StepKind.LAUNCH_BROWSER,
        StepKind.NAVIGATE_BROWSER,
        StepKind.INTERACT_PAGE_ELEMENT,
    }
)

#: Visible desktop/browser actions that get the small inter-step pacing pause.
_PACED_DESKTOP_KINDS = _STATE_CHANGING_STEP_KINDS | frozenset(
    {StepKind.SCROLL_UI_ELEMENT, StepKind.FOCUS_WINDOW}
)


@dataclass(frozen=True)
class ApprovedApplication:
    """One application the user approved, identified by its executable path.

    The record comes from the approved-application registry in storage, so this
    module knows no application name, install location, or executable.
    """

    executable: Path
    sha256: str
    display_name: str
    approved: bool
    close_supported: bool = True


class ApplicationApprovals(Protocol):
    """Read-only view of the approved-application registry (storage-backed)."""

    def find(self, executable: Path) -> ApprovedApplication | None: ...


class DesktopActions:
    """Adapter contract for the desktop interaction provider.

    Every method receives the fully validated JSON target of one step and
    returns a deterministic StepResult; providers must fail closed through
    FAILED/INCONCLUSIVE results instead of raising for expected refusals.
    """

    def launch_application(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def close_application(self, target_json: str) -> StepResult:
        """Close only windows of the process this run launched for that name."""
        raise NotImplementedError

    def wait_window(self, target_json: str, timeout_seconds: float) -> StepResult:
        raise NotImplementedError

    def click_element(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def double_click_element(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def right_click_element(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def scroll_element(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def type_text(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def press_shortcut(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def press_keys(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def focus_window(self, target_json: str) -> StepResult:
        raise NotImplementedError


class BrowserActions:
    """Adapter contract for the isolated-browser (DevTools) provider.

    The browser target inside every JSON is `{"cdp_port": <int>}` and refers
    only to a browser instance this engine launched with an isolated profile,
    never to the user's ordinary browser session.
    """

    def launch_browser(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def navigate(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def inspect_page(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def find_page_element(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def interact_page_element(self, target_json: str) -> StepResult:
        raise NotImplementedError

    def wait_page(self, target_json: str, timeout_seconds: float) -> StepResult:
        raise NotImplementedError


def _validate_window_target(step: WorkflowStep) -> None:
    if not step.target:
        raise WorkflowValidationError(f"Step {step.step_id} needs a window target.")
    try:
        target = json.loads(step.target)
    except json.JSONDecodeError as error:
        raise WorkflowValidationError(
            f"Step {step.step_id} has an invalid window target."
        ) from error
    _validate_window_identity(step, target)


def _validate_window_identity(step: WorkflowStep, target: object) -> None:
    if not isinstance(target, dict) or not set(target).issubset(
        {"title", "process_id", "class_name", "automation_id"}
    ):
        raise WorkflowValidationError(f"Step {step.step_id} has unknown window target fields.")
    if not any(field in target for field in ("title", "process_id", "class_name", "automation_id")):
        raise WorkflowValidationError(
            f"Step {step.step_id} needs a window title, process ID, or class name."
        )
    if "title" in target and (not isinstance(target["title"], str) or not target["title"].strip()):
        raise WorkflowValidationError(f"Step {step.step_id} needs a window title.")
    if "process_id" in target and (
        not isinstance(target["process_id"], int) or target["process_id"] < 1
    ):
        raise WorkflowValidationError(f"Step {step.step_id} has an invalid process ID.")
    for field in ("title", "class_name", "automation_id"):
        if field in target and not isinstance(target[field], str):
            raise WorkflowValidationError(f"Step {step.step_id} has an invalid {field}.")


def _validate_ui_element_target(step: WorkflowStep) -> None:
    if not step.target:
        raise WorkflowValidationError(f"Step {step.step_id} needs a UI element target.")
    try:
        target = json.loads(step.target)
    except json.JSONDecodeError as error:
        raise WorkflowValidationError(
            f"Step {step.step_id} has an invalid UI element target."
        ) from error
    if not isinstance(target, dict) or set(target) != {"window", "element"}:
        raise WorkflowValidationError(
            f"Step {step.step_id} needs window and element target fields."
        )
    window = target["window"]
    element = target["element"]
    if not isinstance(window, dict) or not isinstance(element, dict):
        raise WorkflowValidationError(f"Step {step.step_id} has invalid UI target fields.")
    _validate_window_identity(step, window)
    _validate_element_identity(step, element)


def _load_target(step: WorkflowStep, target: str | None) -> dict:
    """Parse a step's JSON target, rejecting empty or non-object targets."""
    if not target:
        raise WorkflowValidationError(f"Step {step.step_id} needs a target.")
    try:
        parsed = json.loads(target)
    except json.JSONDecodeError as error:
        raise WorkflowValidationError(f"Step {step.step_id} has an invalid target.") from error
    if not isinstance(parsed, dict):
        raise WorkflowValidationError(f"Step {step.step_id} target must be a JSON object.")
    return parsed


def _validate_element_identity(step: WorkflowStep, element: object) -> None:
    if not isinstance(element, dict) or not set(element).issubset(
        {"automation_id", "control_type", "class_name", "name"}
    ):
        raise WorkflowValidationError(f"Step {step.step_id} has unknown element target fields.")
    automation_id = element.get("automation_id")
    class_name = element.get("class_name")
    name = element.get("name")
    for field in ("automation_id", "control_type", "class_name", "name"):
        if field in element and not isinstance(element[field], str):
            raise WorkflowValidationError(f"Step {step.step_id} has an invalid element {field}.")
    if (
        not (isinstance(automation_id, str) and automation_id.strip())
        and not (isinstance(class_name, str) and class_name.strip())
        and not (isinstance(name, str) and name.strip())
    ):
        raise WorkflowValidationError(
            f"Step {step.step_id} needs an element automation_id or class_name; "
            "otherwise the element cannot be identified reliably."
        )


def _validate_element_target(step: WorkflowStep, target: object, allowed: frozenset[str]) -> None:
    unknown = set(target) - allowed
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown target fields: {', '.join(sorted(unknown))}."
        )
    _validate_window_identity(step, target.get("window"))
    _validate_element_identity(step, target.get("element"))


def _require_bounded_string(step: WorkflowStep, container: object, field: str) -> str:
    value = container.get(field) if isinstance(container, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise WorkflowValidationError(f"Step {step.step_id} needs a {field}.")
    if len(value) > MAX_TEXT_LENGTH:
        raise WorkflowValidationError(f"Step {step.step_id} {field} is too long.")
    return value


def _validate_executable_path(step: WorkflowStep, value: object, what: str) -> Path:
    """Validate one absolute .exe path, which a recording supplies instead of a name."""
    if not isinstance(value, str) or not value.strip():
        raise WorkflowValidationError(
            f"Step {step.step_id} needs the executable path of the application to {what}."
        )
    if len(value) > 260:
        raise WorkflowValidationError(f"Step {step.step_id} executable path is too long.")
    path = Path(value)
    if not path.is_absolute():
        raise WorkflowValidationError(f"Step {step.step_id} executable must be an absolute path.")
    if path.suffix.lower() != ".exe":
        raise WorkflowValidationError(f"Step {step.step_id} executable must be a .exe application.")
    if any(part == ".." for part in path.parts):
        raise WorkflowValidationError(
            f"Step {step.step_id} executable path must not traverse parent folders."
        )
    return path


def _validate_close_target(step: WorkflowStep) -> None:
    """Closing is process-directed only: the pid of the executable this run launched."""
    target = _load_target(step, step.target)
    unknown = set(target) - {"executable"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown close fields: {', '.join(sorted(unknown))}."
        )
    _validate_executable_path(step, target.get("executable"), "close")


def _validate_launch_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"executable", "arguments"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown launch fields: {', '.join(sorted(unknown))}."
        )
    _validate_executable_path(step, target.get("executable"), "launch")
    arguments = target.get("arguments", [])
    if not isinstance(arguments, list) or len(arguments) > MAX_ARGUMENT_COUNT:
        raise WorkflowValidationError(
            f"Step {step.step_id} must pass at most {MAX_ARGUMENT_COUNT} arguments as a list."
        )
    for argument in arguments:
        if not isinstance(argument, str) or not argument:
            raise WorkflowValidationError(
                f"Step {step.step_id} arguments must be non-empty strings."
            )
        if len(argument) > MAX_ARGUMENT_LENGTH:
            raise WorkflowValidationError(
                f"Step {step.step_id} arguments must be at most {MAX_ARGUMENT_LENGTH} characters."
            )


def _validate_browser_target(target: object, step: WorkflowStep) -> dict:
    """Parse and validate the isolated-browser identity used by browser steps."""
    if not isinstance(target, dict):
        raise WorkflowValidationError(f"Step {step.step_id} browser target must be a JSON object.")
    unknown = set(target) - {"cdp_port"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown browser fields: {', '.join(sorted(unknown))}."
        )
    port = target.get("cdp_port")
    if (
        not isinstance(port, int)
        or isinstance(port, bool)
        or not (VALID_CDP_PORT_MIN <= port <= VALID_CDP_PORT_MAX)
    ):
        raise WorkflowValidationError(
            f"Step {step.step_id} needs a DevTools port between {VALID_CDP_PORT_MIN} "
            f"and {VALID_CDP_PORT_MAX}. Only browsers launched by this workflow carry one."
        )
    return target


def _validate_launch_browser_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"executable", "headed"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown browser launch fields: {', '.join(sorted(unknown))}."
        )
    if "headed" in target and not isinstance(target["headed"], bool):
        raise WorkflowValidationError(f"Step {step.step_id} headed must be true or false.")
    # Which browser this is (and whether it may be driven) belongs to the
    # browser provider that owns it, never to a name check in the engine.
    _validate_executable_path(step, target.get("executable"), "launch")


def _validate_page_url(value: object, step: WorkflowStep) -> str:
    """Validate one page URL: allowed scheme, host required, bounded size."""
    from urllib.parse import urlsplit

    if not isinstance(value, str) or not value.strip():
        raise WorkflowValidationError(f"Step {step.step_id} needs a URL to navigate to.")
    if len(value) > MAX_URL_LENGTH:
        raise WorkflowValidationError(f"Step {step.step_id} URL is too long.")
    if any(character in value for character in "\r\n\t ") or any(
        ord(character) < 32 for character in value
    ):
        raise WorkflowValidationError(
            f"Step {step.step_id} URL contains whitespace or control characters."
        )
    try:
        parts = urlsplit(value)
    except ValueError as error:
        raise WorkflowValidationError(f"Step {step.step_id} URL is malformed.") from error
    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_URL_SCHEMES:
        raise WorkflowValidationError(
            f"Step {step.step_id} URL scheme must be one of: "
            f"{', '.join(sorted(ALLOWED_URL_SCHEMES))}."
        )
    if not parts.hostname:
        raise WorkflowValidationError(f"Step {step.step_id} URL needs a host name.")
    if parts.username is not None or parts.password is not None:
        raise WorkflowValidationError(
            f"Step {step.step_id} URL must not embed user names or passwords."
        )
    return value


def _validate_navigate_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"browser", "url", "new_tab"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown navigation fields: {', '.join(sorted(unknown))}."
        )
    _validate_browser_target(target.get("browser"), step)
    target["url"] = _validate_page_url(target.get("url"), step)
    if "new_tab" in target and not isinstance(target["new_tab"], bool):
        raise WorkflowValidationError(f"Step {step.step_id} new_tab must be true or false.")


def _validate_inspect_page_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"browser", "include_text"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown inspection fields: {', '.join(sorted(unknown))}."
        )
    _validate_browser_target(target.get("browser"), step)
    if "include_text" in target and not isinstance(target["include_text"], bool):
        raise WorkflowValidationError(f"Step {step.step_id} include_text must be true or false.")


def _validate_selector(selector: object, step: WorkflowStep) -> str:
    if not isinstance(selector, str) or not selector.strip():
        raise WorkflowValidationError(f"Step {step.step_id} needs a CSS selector.")
    if len(selector) > MAX_SELECTOR_LENGTH:
        raise WorkflowValidationError(f"Step {step.step_id} selector is too long.")
    lowered = selector.lower()
    for scheme in ("javascript:", "data:", "file:", "vbscript:"):
        if scheme in lowered:
            raise WorkflowValidationError(
                f"Step {step.step_id} selector contains a forbidden scheme."
            )
    return selector


def _validate_find_element_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"browser", "selector"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown element fields: {', '.join(sorted(unknown))}."
        )
    _validate_browser_target(target.get("browser"), step)
    _validate_selector(target.get("selector"), step)


def _validate_interact_element_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"browser", "selector", "interaction", "text"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown interaction fields: {', '.join(sorted(unknown))}."
        )
    _validate_browser_target(target.get("browser"), step)
    _validate_selector(target.get("selector"), step)
    interaction = target.get("interaction", "click")
    if interaction not in PAGE_INTERACTIONS:
        raise WorkflowValidationError(
            f"Step {step.step_id} page interaction must be one of: "
            f"{', '.join(sorted(PAGE_INTERACTIONS))}."
        )
    if interaction == "type":
        text = target.get("text")
        if not isinstance(text, str) or not text:
            raise WorkflowValidationError(f"Step {step.step_id} needs text to enter.")
        if len(text) > MAX_BROWSER_TEXT_VALUE_LENGTH:
            raise WorkflowValidationError(f"Step {step.step_id} text is too long.")


def _validate_wait_page_target(step: WorkflowStep) -> None:
    from urllib.parse import urlsplit

    target = _load_target(step, step.target)
    unknown = set(target) - {"browser", "conditions", "timeout_seconds"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown wait fields: {', '.join(sorted(unknown))}."
        )
    _validate_browser_target(target.get("browser"), step)
    conditions = target.get("conditions")
    if not isinstance(conditions, dict):
        raise WorkflowValidationError(
            f"Step {step.step_id} needs conditions among: "
            f"{', '.join(sorted(PAGE_CONDITION_FIELDS))}."
        )
    unexpected = set(conditions) - PAGE_CONDITION_FIELDS
    if "selector" in unexpected:
        raise WorkflowValidationError(
            f"Step {step.step_id} condition selector is not supported for "
            "WAIT_PAGE; wait for text or use FIND_PAGE_ELEMENT instead."
        )
    if unexpected:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown wait conditions: {', '.join(sorted(unexpected))}."
        )
    if not conditions:
        raise WorkflowValidationError(
            f"Step {step.step_id} needs conditions among: "
            f"{', '.join(sorted(PAGE_CONDITION_FIELDS))}."
        )
    expected = conditions.get("title")
    url = conditions.get("url")
    text = conditions.get("text")
    selector = conditions.get("selector")
    for value, label in ((expected, "title"), (text, "text")):
        if value is not None and (not isinstance(value, str) or not value):
            raise WorkflowValidationError(f"Step {step.step_id} condition {label} must be text.")
    if url is not None:
        parts = urlsplit(url if isinstance(url, str) else "")
        if not isinstance(url, str) or (
            parts.scheme not in ALLOWED_URL_SCHEMES and url != "about:blank"
        ):
            raise WorkflowValidationError(
                f"Step {step.step_id} condition url must be an http(s) URL or about:blank."
            )
    if selector is not None:
        _validate_selector(selector, step)


def _validate_click_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    _validate_element_target(step, target, {"window", "element", "interaction"} | frozenset())
    interaction = target.get("interaction", "invoke")
    if interaction not in ALLOWED_INTERACTIONS:
        raise WorkflowValidationError(
            f"Step {step.step_id} interaction must be one of: "
            f"{', '.join(sorted(ALLOWED_INTERACTIONS))}."
        )


def _validate_type_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    _validate_element_target(step, target, {"window", "element", "text"})
    text = target.get("text")
    if not isinstance(text, str) or not text:
        raise WorkflowValidationError(f"Step {step.step_id} needs text to enter.")
    if len(text) > MAX_TEXT_LENGTH:
        raise WorkflowValidationError(f"Step {step.step_id} text is too long.")


def _validate_shortcut_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"window", "keys"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown shortcut fields: {', '.join(sorted(unknown))}."
        )
    _validate_window_identity(step, target.get("window"))
    keys = target.get("keys")
    if not isinstance(keys, str) or keys.strip().lower() not in ALLOWED_SHORTCUTS:
        raise WorkflowValidationError(
            f"Step {step.step_id} only allows these key combinations: "
            f"{', '.join(ALLOWED_SHORTCUTS)}."
        )


def _validate_press_keys_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"window", "keys"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown key fields: {', '.join(sorted(unknown))}."
        )
    _validate_window_identity(step, target.get("window"))
    keys = target.get("keys")
    if not isinstance(keys, str):
        raise WorkflowValidationError(f"Step {step.step_id} needs a key combination.")
    normalized = keys.strip().lower()
    parts = normalized.split("+")
    if not 1 <= len(parts) <= 4:
        raise WorkflowValidationError(f"Step {step.step_id} has an invalid key combination.")
    modifiers = parts[:-1]
    key = parts[-1]
    if any(modifier not in ALLOWED_KEY_MODIFIERS for modifier in modifiers):
        raise WorkflowValidationError(f"Step {step.step_id} has an invalid key modifier.")
    if len(set(modifiers)) != len(modifiers):
        raise WorkflowValidationError(f"Step {step.step_id} repeats a key modifier.")
    ordered = _canonical_key_combination(normalized)
    if ordered in _REFUSED_KEY_COMBINATIONS_CANONICAL:
        raise WorkflowValidationError(f"Step {step.step_id} refuses key combination {keys}.")
    if key not in ALLOWED_KEY_NAMES and not (len(key) == 1 and key.isascii() and key.isalnum()):
        raise WorkflowValidationError(f"Step {step.step_id} has an unknown key name.")


def _validate_scroll_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"window", "element", "direction", "notches"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown scroll fields: {', '.join(sorted(unknown))}."
        )
    _validate_element_target(step, target, {"window", "element", "direction", "notches"})
    direction = target.get("direction")
    if direction not in {"up", "down"}:
        raise WorkflowValidationError(f"Step {step.step_id} scroll direction must be up or down.")
    notches = target.get("notches")
    if (
        not isinstance(notches, int)
        or isinstance(notches, bool)
        or not MIN_SCROLL_NOTCHES <= notches <= MAX_SCROLL_NOTCHES
    ):
        raise WorkflowValidationError(
            f"Step {step.step_id} notches must be between "
            f"{MIN_SCROLL_NOTCHES} and {MAX_SCROLL_NOTCHES}."
        )


def _validate_focus_window_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"title", "process_name"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown window-focus fields: {', '.join(sorted(unknown))}."
        )
    title = target.get("title")
    process_name = target.get("process_name")
    if not title and not process_name:
        raise WorkflowValidationError(
            f"Step {step.step_id} needs a window title or a process name to focus."
        )
    for field, value in (("title", title), ("process_name", process_name)):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise WorkflowValidationError(f"Step {step.step_id} has an invalid {field}.")


def _validate_verify_file_text_target(step: WorkflowStep) -> None:
    target = _load_target(step, step.target)
    unknown = set(target) - {"path", "contains"}
    if unknown:
        raise WorkflowValidationError(
            f"Step {step.step_id} has unknown text-verification fields: "
            f"{', '.join(sorted(unknown))}."
        )
    path_value = target.get("path")
    if not isinstance(path_value, str) or not path_value.strip():
        raise WorkflowValidationError(f"Step {step.step_id} needs a path to verify.")
    if len(path_value) > 260:
        raise WorkflowValidationError(f"Step {step.step_id} path is too long.")
    if not Path(path_value).is_absolute():
        raise WorkflowValidationError(f"Step {step.step_id} path must be absolute.")
    if any(part == ".." for part in Path(path_value).parts):
        raise WorkflowValidationError(f"Step {step.step_id} path must not traverse parent folders.")
    _require_bounded_string(step, target, "contains")


def _validate_step_intent(step: WorkflowStep) -> None:
    """Validate the smart-replay fields: descriptor, expected outcome, wait.

    Every check fails closed: an unreadable descriptor is refused rather than
    degraded into a coordinate click (docs/SMART_REPLAY.md §3, §4, §8).
    """
    if step.safety is not None and not isinstance(step.safety, SafetyClass):
        raise WorkflowValidationError(f"Step {step.step_id} has an unknown safety class.")
    if step.expected is not None:
        if not isinstance(step.expected.kind, ExpectedKind):
            raise WorkflowValidationError(f"Step {step.step_id} has an unknown expected outcome.")
        if len(step.expected.value) > MAX_EXPECTED_VALUE_LENGTH:
            raise WorkflowValidationError(f"Step {step.step_id} expected outcome is too long.")
        needs_value = step.expected.kind in VALUE_REQUIRED_EXPECTATIONS
        if needs_value and not step.expected.value.strip():
            raise WorkflowValidationError(
                f"Step {step.step_id} must say what it expects to see for "
                f"{step.expected.kind.value}."
            )
        if not needs_value and step.expected.value:
            raise WorkflowValidationError(
                f"Step {step.step_id} expected {step.expected.kind.value} takes no value."
            )
        if step.postcondition is not None and step.expected.kind is not ExpectedKind.PATH_EXISTS:
            raise WorkflowValidationError(
                f"Step {step.step_id} sets both a postcondition and a different "
                "expected outcome. Keep one."
            )
    if step.descriptor is not None:
        _validate_descriptor(step, step.descriptor)
    if step.wait is not None:
        _validate_wait(step, step.wait)


def _validate_descriptor(step: WorkflowStep, descriptor: StepDescriptor) -> None:
    if not isinstance(descriptor.surface, Surface):
        raise WorkflowValidationError(f"Step {step.step_id} has an unknown target surface.")
    if not descriptor.clues:
        raise WorkflowValidationError(
            f"Step {step.step_id} needs at least one recorded clue to find its target."
        )
    if len(descriptor.clues) > MAX_DESCRIPTOR_CLUES:
        raise WorkflowValidationError(f"Step {step.step_id} records too many clues.")
    for clue in descriptor.clues:
        if not isinstance(clue.kind, ClueKind):
            raise WorkflowValidationError(f"Step {step.step_id} has an unknown clue kind.")
        if not isinstance(clue.value, str):
            raise WorkflowValidationError(f"Step {step.step_id} clue values must be text.")
        if len(clue.value) > MAX_CLUE_VALUE_LENGTH:
            raise WorkflowValidationError(f"Step {step.step_id} has a clue that is too long.")
    if all(clue.kind is ClueKind.POSITION for clue in descriptor.clues):
        raise WorkflowValidationError(
            f"Step {step.step_id} records only a position. A recorded point may "
            "help but never identify a target on its own."
        )
    hint = descriptor.position_hint
    if hint is not None and (
        len(hint) != 2
        or any(isinstance(value, bool) or not isinstance(value, int) for value in hint)
    ):
        raise WorkflowValidationError(
            f"Step {step.step_id} position hint must be two whole numbers."
        )


def _validate_wait(step: WorkflowStep, wait: WaitBudget) -> None:
    if not isinstance(wait.condition, WaitCondition):
        raise WorkflowValidationError(f"Step {step.step_id} has an unknown wait condition.")
    for value, label, low, high in (
        (
            wait.timeout_seconds,
            "timeout_seconds",
            MIN_STEP_TIMEOUT_SECONDS,
            MAX_STEP_TIMEOUT_SECONDS,
        ),
        (
            wait.poll_interval_seconds,
            "poll_interval_seconds",
            MIN_POLL_INTERVAL_SECONDS,
            MAX_POLL_INTERVAL_SECONDS,
        ),
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise WorkflowValidationError(f"Step {step.step_id} wait {label} must be a number.")
        if not low <= value <= high:
            raise WorkflowValidationError(
                f"Step {step.step_id} wait {label} must be between {low} and {high}."
            )


class WorkflowRunner:
    """Execute known step kinds in order and retain an inspectable run result."""

    def __init__(self, sleep: Callable[[float], None] | None = None) -> None:
        self._sleep = sleep or time.sleep

    @staticmethod
    def validate(workflow: Workflow) -> None:
        """Reject malformed definitions before any step can start."""
        if not workflow.workflow_id.strip():
            raise WorkflowValidationError("Workflow ID must not be empty.")
        if not workflow.name.strip():
            raise WorkflowValidationError("Workflow name must not be empty.")
        if len(workflow.steps) > MAX_WORKFLOW_STEPS:
            raise WorkflowValidationError(
                f"Workflow cannot contain more than {MAX_WORKFLOW_STEPS} steps."
            )

        step_ids: set[str] = set()
        for step in workflow.steps:
            if not step.step_id.strip():
                raise WorkflowValidationError("Every workflow step needs an ID.")
            if step.step_id in step_ids:
                raise WorkflowValidationError(f"Step ID is duplicated: {step.step_id}.")
            if not step.name.strip():
                raise WorkflowValidationError(f"Step {step.step_id} needs a name.")
            if not isinstance(step.kind, StepKind):
                raise WorkflowValidationError(f"Step {step.step_id} has an unknown kind.")
            if len(step.name) > MAX_TEXT_LENGTH or len(step.message) > MAX_TEXT_LENGTH:
                raise WorkflowValidationError(
                    f"Step {step.step_id} contains text that is too long."
                )
            if not isinstance(step.max_attempts, int) or not 1 <= step.max_attempts <= 3:
                raise WorkflowValidationError(
                    f"Step {step.step_id} must allow between 1 and 3 attempts."
                )
            if not isinstance(step.timeout_seconds, (int, float)) or isinstance(
                step.timeout_seconds, bool
            ):
                raise WorkflowValidationError(
                    f"Step {step.step_id} timeout_seconds must be a number."
                )
            if not MIN_STEP_TIMEOUT_SECONDS <= step.timeout_seconds <= MAX_STEP_TIMEOUT_SECONDS:
                raise WorkflowValidationError(
                    f"Step {step.step_id} timeout_seconds must be between "
                    f"{MIN_STEP_TIMEOUT_SECONDS} and {MAX_STEP_TIMEOUT_SECONDS}."
                )
            if step.postcondition is not None and not isinstance(
                step.postcondition, PostconditionKind
            ):
                raise WorkflowValidationError(f"Step {step.step_id} has an unknown postcondition.")
            if step.postcondition is not None and step.kind in (
                StepKind.LAUNCH_APPLICATION,
                StepKind.WAIT_WINDOW,
                StepKind.CLICK_UI_ELEMENT,
                StepKind.DOUBLE_CLICK_UI_ELEMENT,
                StepKind.RIGHT_CLICK_UI_ELEMENT,
                StepKind.SCROLL_UI_ELEMENT,
                StepKind.TYPE_TEXT,
                StepKind.PRESS_SHORTCUT,
                StepKind.PRESS_KEYS,
                StepKind.FOCUS_WINDOW,
                StepKind.VERIFY_FILE_TEXT,
                StepKind.LAUNCH_BROWSER,
                StepKind.NAVIGATE_BROWSER,
                StepKind.INSPECT_PAGE,
                StepKind.FIND_PAGE_ELEMENT,
                StepKind.INTERACT_PAGE_ELEMENT,
                StepKind.WAIT_PAGE,
            ):
                raise WorkflowValidationError(
                    f"Step {step.step_id} cannot carry a postcondition; its target "
                    "is not a plain path. Use a separate VERIFY_PATH_EXISTS or "
                    "VERIFY_FILE_TEXT step instead."
                )
            _validate_step_intent(step)
            if step.postcondition is not None and not step.target:
                raise WorkflowValidationError(
                    f"Step {step.step_id} needs a target for its postcondition."
                )
            if step.kind in (StepKind.INSPECT_PATH, StepKind.VERIFY_PATH_EXISTS) and (
                not step.target or not Path(step.target).is_absolute()
            ):
                raise WorkflowValidationError(f"Step {step.step_id} needs an absolute target path.")
            if step.kind is StepKind.INSPECT_WINDOW:
                _validate_window_target(step)
            if step.kind is StepKind.INSPECT_UI_ELEMENT:
                _validate_ui_element_target(step)
            if step.kind is StepKind.LAUNCH_APPLICATION:
                _validate_launch_target(step)
            if step.kind is StepKind.CLOSE_APPLICATION:
                _validate_close_target(step)
            if step.kind is StepKind.LAUNCH_BROWSER:
                _validate_launch_browser_target(step)
            if step.kind is StepKind.NAVIGATE_BROWSER:
                _validate_navigate_target(step)
            if step.kind is StepKind.INSPECT_PAGE:
                _validate_inspect_page_target(step)
            if step.kind is StepKind.FIND_PAGE_ELEMENT:
                _validate_find_element_target(step)
            if step.kind is StepKind.INTERACT_PAGE_ELEMENT:
                _validate_interact_element_target(step)
            if step.kind is StepKind.WAIT_PAGE:
                _validate_wait_page_target(step)
            if step.kind is StepKind.WAIT_WINDOW:
                _validate_window_target(step)
            if step.kind is StepKind.CLICK_UI_ELEMENT:
                _validate_click_target(step)
            if step.kind in (
                StepKind.DOUBLE_CLICK_UI_ELEMENT,
                StepKind.RIGHT_CLICK_UI_ELEMENT,
            ):
                _validate_click_target(step)
            if step.kind is StepKind.SCROLL_UI_ELEMENT:
                _validate_scroll_target(step)
            if step.kind is StepKind.TYPE_TEXT:
                _validate_type_target(step)
            if step.kind is StepKind.PRESS_SHORTCUT:
                _validate_shortcut_target(step)
            if step.kind is StepKind.PRESS_KEYS:
                _validate_press_keys_target(step)
            if step.kind is StepKind.FOCUS_WINDOW:
                _validate_focus_window_target(step)
            if step.kind is StepKind.VERIFY_FILE_TEXT:
                _validate_verify_file_text_target(step)
            step_ids.add(step.step_id)

    def run(
        self,
        workflow: Workflow,
        *,
        cancel_check: CancelCheck | None = None,
        run_id: str | None = None,
        allowed_root: Path | None = None,
        progress_callback: ProgressCallback | None = None,
        window_inspector: WindowInspector | None = None,
        ui_element_inspector: UIElementInspector | None = None,
        desktop_actions: DesktopActions | None = None,
        browser_actions: BrowserActions | None = None,
        smart_replay: SmartReplayProvider | None = None,
        start_at_step_id: str | None = None,
        overrides: Mapping[str, StepDescriptor] | None = None,
        confirmed_destructive_steps: frozenset[str] = frozenset(),
        step_pacing_seconds: float = 0.0,
    ) -> WorkflowRun:
        """Run a workflow until completion, failure, or cancellation.

        A retry passes ``start_at_step_id`` and the target ``overrides`` the
        user just approved. Steps before that point are recorded SKIPPED with
        NOT_REPEATED_MESSAGE: they are never re-run and never reported as
        succeeded, so the report cannot claim work the retry did not do.
        """
        self.validate(workflow)
        start_index, applied = self._resolve_start(workflow, start_at_step_id, overrides)
        started_at = datetime.now(UTC)
        results: list[StepResult] = [
            StepResult(step.step_id, StepStatus.SKIPPED, NOT_REPEATED_MESSAGE)
            for step in workflow.steps[:start_index]
        ]
        performed_any = False
        is_cancelled = cancel_check or (lambda: False)

        def completed(status: WorkflowStatus) -> WorkflowRun:
            return WorkflowRun(
                run_id=run_id or str(uuid4()),
                workflow_id=workflow.workflow_id,
                status=status,
                results=tuple(results),
                started_at=started_at,
                finished_at=datetime.now(UTC),
            )

        for index, step in enumerate(workflow.steps):
            if index < start_index:
                continue
            if is_cancelled():
                results.extend(
                    StepResult(
                        step_id=remaining.step_id,
                        status=StepStatus.SKIPPED,
                        message="Skipped because the workflow was cancelled.",
                    )
                    for remaining in workflow.steps[index:]
                )
                return completed(WorkflowStatus.CANCELLED)

            effective = applied.get(step.step_id, step)
            result = self._run_with_retries(
                effective,
                allowed_root,
                is_cancelled,
                window_inspector,
                ui_element_inspector,
                desktop_actions,
                browser_actions,
                smart_replay,
                confirmed_destructive=step.step_id in confirmed_destructive_steps,
            )
            if step.step_id in applied:
                # The evidence names the step whose target was replaced, so a
                # reviewer can see which target actually ran.
                result = replace(
                    result,
                    evidence=(*result.evidence, f"override_applied={step.step_id}"),
                )
            results.append(result)
            if progress_callback is not None:
                progress_callback(result)
            if result.status in PERFORMED_STEP_STATUSES and step.kind is not StepKind.REPORT:
                performed_any = True
            if (
                step_pacing_seconds > 0
                and result.status in PERFORMED_STEP_STATUSES
                and effective.kind in _PACED_DESKTOP_KINDS
                and index + 1 < len(workflow.steps)
                and not is_cancelled()
            ):
                # Human-credible pacing between visible desktop actions: one
                # small bounded pause, so an open/type/close task does not
                # flash past in a single frame. It never runs after the last
                # step and never delays a cancelled run.
                self._sleep(step_pacing_seconds)
            if result.status not in CONTINUING_STEP_STATUSES:
                # The retry loop is the only producer of a SKIPPED step result,
                # and it skips only when the user cancelled, so that case needs no
                # second probe. Every other non-continuing result still asks the
                # predicate once: the kill switch can fire while a step is running
                # and surface as a failure, which must be reported as CANCELLED.
                cancelled = result.status is StepStatus.SKIPPED or is_cancelled()
                results.extend(
                    StepResult(
                        step_id=remaining.step_id,
                        status=StepStatus.SKIPPED,
                        message=(
                            "Skipped because the workflow was cancelled."
                            if cancelled
                            else "Skipped because an earlier step failed."
                        ),
                    )
                    for remaining in workflow.steps[index + 1 :]
                )
                return completed(
                    WorkflowStatus.CANCELLED
                    if cancelled or result.status is StepStatus.SKIPPED
                    else WorkflowStatus.FAILED
                )

        return completed(_final_status(results, performed_any=performed_any))

    @staticmethod
    def _resolve_start(
        workflow: Workflow,
        start_at_step_id: str | None,
        overrides: Mapping[str, StepDescriptor] | None,
    ) -> tuple[int, dict[str, WorkflowStep]]:
        """Validate a retry's start point and apply its approved targets.

        Every refusal happens before the first action runs: an unknown start
        step, a target for a step this workflow does not contain, and a target
        for a step the retry will not reach would all be silently ignored
        otherwise.
        """
        positions = {step.step_id: index for index, step in enumerate(workflow.steps)}
        if start_at_step_id is not None and start_at_step_id not in positions:
            raise WorkflowValidationError(
                f"Step {start_at_step_id} is not part of this workflow, so the retry was refused."
            )
        start_index = 0 if start_at_step_id is None else positions[start_at_step_id]
        applied: dict[str, WorkflowStep] = {}
        for step_id, descriptor in (overrides or {}).items():
            if step_id not in positions:
                raise WorkflowValidationError(
                    f"Step {step_id} is not part of this workflow, so its saved target was refused."
                )
            if positions[step_id] < start_index:
                raise WorkflowValidationError(
                    f"Step {step_id} runs before the retry's start step, so its saved target "
                    "would be ignored. Remove the saved target, or start the retry at that step."
                )
            if not isinstance(descriptor, StepDescriptor):
                raise WorkflowValidationError(
                    f"Step {step_id} has a saved target Once cannot read, so it was refused."
                )
            applied[step_id] = replace(workflow.steps[positions[step_id]], descriptor=descriptor)
        return start_index, applied

    def _run_with_retries(
        self,
        step: WorkflowStep,
        allowed_root: Path | None,
        cancel_check: CancelCheck,
        window_inspector: WindowInspector | None,
        ui_element_inspector: UIElementInspector | None,
        desktop_actions: DesktopActions | None = None,
        browser_actions: BrowserActions | None = None,
        smart_replay: SmartReplayProvider | None = None,
        confirmed_destructive: bool = False,
    ) -> StepResult:
        attempts: list[str] = []
        for attempt in range(1, step.max_attempts + 1):
            if attempt > 1 and cancel_check():
                return StepResult(
                    step.step_id,
                    StepStatus.SKIPPED,
                    "Skipped because the workflow was cancelled.",
                    tuple(attempts),
                )
            if (
                window_inspector is None
                and ui_element_inspector is None
                and desktop_actions is None
                and browser_actions is None
                and smart_replay is None
            ):
                result = self._run_once(step, allowed_root)
            else:
                result = self._run_once(
                    step,
                    allowed_root,
                    window_inspector,
                    ui_element_inspector,
                    desktop_actions,
                    browser_actions,
                    smart_replay,
                    cancel_check,
                    confirmed_destructive=confirmed_destructive,
                )
            if result.status in CONTINUING_STEP_STATUSES:
                if step.postcondition is None:
                    if attempt == 1:
                        return result
                    return StepResult(
                        step.step_id,
                        result.status,
                        f"{result.message} (attempt {attempt})",
                        tuple(attempts),
                        resolution=result.resolution,
                    )
                postcondition = self._check_postcondition(step, allowed_root)
                if postcondition.status is StepStatus.VERIFIED:
                    return StepResult(
                        step.step_id,
                        result.status,
                        f"{result.message} (attempt {attempt})",
                        result.evidence + postcondition.evidence,
                    )
                result = postcondition
            attempts.append(f"attempt {attempt}: {result.message}")
            if attempt < step.max_attempts:
                # A retry without a pause only repeats the same miss. Wait
                # briefly so a slow window or control can appear.
                self._sleep(RETRY_DELAY_SECONDS)
                continue
            return StepResult(
                step.step_id,
                result.status,
                f"{result.message} after {attempt} attempt(s).",
                tuple(attempts) + result.evidence,
                resolution=result.resolution,
            )
        raise AssertionError("Retry loop must return a result.")

    @staticmethod
    def _mark_user_confirmed(step: WorkflowStep, result: StepResult, confirmed: bool) -> StepResult:
        """Record that a person explicitly confirmed this destructive step."""
        if (
            confirmed
            and step.safety is SafetyClass.DESTRUCTIVE
            and result.status in PERFORMED_STEP_STATUSES
        ):
            return replace(
                result,
                message=f"{result.message} You confirmed this step.",
                evidence=(*result.evidence, "confirmed_by_user=true"),
            )
        return result

    @staticmethod
    def _safety_refusal(step: WorkflowStep, *, confirmed: bool = False) -> StepResult | None:
        """The action-level safety gate for the deterministic provider paths.

        Smart replay enforces the same classes through the resolver policy
        (including its existing per-step confirmation), so a DESTRUCTIVE step
        handled there never reaches this gate. Every other path to a provider
        passes here: DESTRUCTIVE stops before the provider is called unless
        the approval carries an explicit confirmation for this exact step; a
        missing or unknown class fails closed, and a READ_ONLY label on a
        state-changing kind is inconsistent and also fails closed. Workflow
        approval alone therefore cannot bypass the destructive rule by
        switching execution paths.
        """
        safety = step.safety
        if safety is SafetyClass.DESTRUCTIVE:
            if confirmed:
                return None
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "This step can delete or change data, so Once stopped before "
                "performing it. Nothing was changed. Confirm the step "
                "separately or remove it, then run the workflow again.",
            )
        if safety is SafetyClass.READ_ONLY:
            if step.kind in _STATE_CHANGING_STEP_KINDS:
                return StepResult(
                    step.step_id,
                    StepStatus.FAILED,
                    "This step is marked as changing nothing, but this kind of "
                    "step changes the desktop, so Once stopped instead of "
                    "guessing. Nothing was changed.",
                )
            return None
        if safety is SafetyClass.REVERSIBLE:
            return None
        return StepResult(
            step.step_id,
            StepStatus.FAILED,
            "This step has no clear safety marking, so Once stopped instead "
            "of guessing. Nothing was changed.",
        )

    def _run_once(
        self,
        step: WorkflowStep,
        allowed_root: Path | None,
        window_inspector: WindowInspector | None = None,
        ui_element_inspector: UIElementInspector | None = None,
        desktop_actions: DesktopActions | None = None,
        browser_actions: BrowserActions | None = None,
        smart_replay: SmartReplayProvider | None = None,
        cancel_check: CancelCheck | None = None,
        confirmed_destructive: bool = False,
    ) -> StepResult:
        if smart_replay is not None:
            try:
                handles_step = smart_replay.handles(step)
            except (ExecutionError, OSError, RuntimeError, ValueError) as error:
                return StepResult(step.step_id, StepStatus.FAILED, str(error))
            if handles_step:
                try:
                    return smart_replay.run_step(step, cancel_check or (lambda: False))
                except (ExecutionError, OSError, RuntimeError, ValueError) as error:
                    return StepResult(step.step_id, StepStatus.FAILED, str(error))
        if step.kind in (StepKind.INSPECT_PATH, StepKind.VERIFY_PATH_EXISTS):
            return self._run_path_step(step, allowed_root)
        if step.kind is StepKind.VERIFY_FILE_TEXT:
            return self._run_file_text_step(step, allowed_root)
        if step.kind is StepKind.INSPECT_WINDOW:
            if window_inspector is not None:
                try:
                    return StepResult(
                        step.step_id,
                        StepStatus.VERIFIED,
                        step.message,
                        window_inspector(step.target or ""),
                    )
                except (ExecutionError, OSError, RuntimeError, ValueError) as error:
                    return StepResult(step.step_id, StepStatus.FAILED, str(error))
            return StepResult(
                step.step_id,
                StepStatus.INCONCLUSIVE,
                "No Windows UI Automation inspector was configured.",
            )
        if step.kind is StepKind.INSPECT_UI_ELEMENT:
            if ui_element_inspector is not None:
                try:
                    return StepResult(
                        step.step_id,
                        StepStatus.VERIFIED,
                        step.message,
                        ui_element_inspector(step.target or ""),
                    )
                except (ExecutionError, OSError, RuntimeError, ValueError) as error:
                    return StepResult(step.step_id, StepStatus.FAILED, str(error))
            return StepResult(
                step.step_id,
                StepStatus.INCONCLUSIVE,
                "No Windows UI Automation element inspector was configured.",
            )
        if step.kind in DESKTOP_PROVIDER_KINDS:
            refusal = self._safety_refusal(step, confirmed=confirmed_destructive)
            if refusal is not None:
                return refusal
            if desktop_actions is None:
                return StepResult(
                    step.step_id,
                    StepStatus.INCONCLUSIVE,
                    "No desktop interaction provider was configured, so this action "
                    "could not run. Nothing was changed on the desktop.",
                )
            try:
                result = self._run_desktop_step(step, desktop_actions)
            except (ExecutionError, OSError, RuntimeError, ValueError) as error:
                return StepResult(step.step_id, StepStatus.FAILED, str(error))
            return self._mark_user_confirmed(step, result, confirmed_destructive)
        if step.kind in BROWSER_PROVIDER_KINDS:
            refusal = self._safety_refusal(step, confirmed=confirmed_destructive)
            if refusal is not None:
                return refusal
            if browser_actions is None:
                return StepResult(
                    step.step_id,
                    StepStatus.INCONCLUSIVE,
                    "No browser interaction provider was configured, so this step "
                    "could not run. Nothing was changed in any browser.",
                )
            try:
                result = self._run_browser_step(step, browser_actions)
            except (ExecutionError, OSError, RuntimeError, ValueError) as error:
                return StepResult(step.step_id, StepStatus.FAILED, str(error))
            return self._mark_user_confirmed(step, result, confirmed_destructive)
        if step.kind is StepKind.FAIL:
            return StepResult(step.step_id, StepStatus.FAILED, step.message)
        # A report observes; it does not perform, so it cannot claim SUCCEEDED.
        return StepResult(step.step_id, StepStatus.OBSERVED, step.message)

    @staticmethod
    def _run_desktop_step(step: WorkflowStep, actions: DesktopActions) -> StepResult:
        """Dispatch one desktop interaction to the provider for its exact kind."""
        if actions is None:  # pragma: no cover - guarded by caller
            raise AssertionError("desktop_actions must exist here.")
        if step.kind is StepKind.LAUNCH_APPLICATION:
            result = actions.launch_application(step.target or "")
        elif step.kind is StepKind.CLOSE_APPLICATION:
            result = actions.close_application(step.target or "")
        elif step.kind is StepKind.WAIT_WINDOW:
            result = actions.wait_window(step.target or "", step.timeout_seconds)
        elif step.kind is StepKind.CLICK_UI_ELEMENT:
            result = actions.click_element(step.target or "")
        elif step.kind is StepKind.TYPE_TEXT:
            result = actions.type_text(step.target or "")
        elif step.kind is StepKind.PRESS_SHORTCUT:
            result = actions.press_shortcut(step.target or "")
        elif step.kind in (
            StepKind.DOUBLE_CLICK_UI_ELEMENT,
            StepKind.RIGHT_CLICK_UI_ELEMENT,
            StepKind.SCROLL_UI_ELEMENT,
            StepKind.PRESS_KEYS,
            StepKind.FOCUS_WINDOW,
        ):
            method_name = {
                StepKind.DOUBLE_CLICK_UI_ELEMENT: "double_click_element",
                StepKind.RIGHT_CLICK_UI_ELEMENT: "right_click_element",
                StepKind.SCROLL_UI_ELEMENT: "scroll_element",
                StepKind.PRESS_KEYS: "press_keys",
                StepKind.FOCUS_WINDOW: "focus_window",
            }[step.kind]
            method = getattr(actions, method_name, None)
            if method is None:
                # A provider written before these kinds existed must not fall
                # through to a different method and perform the wrong action.
                return StepResult(
                    step.step_id,
                    StepStatus.INCONCLUSIVE,
                    "The configured desktop provider cannot perform this action, "
                    "so nothing was changed.",
                )
            result = method(step.target or "")
        else:
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "This step kind has no desktop implementation, so Once stopped. "
                "Nothing was changed.",
            )
        return replace(result, step_id=step.step_id)

    @staticmethod
    def _run_browser_step(step: WorkflowStep, actions: BrowserActions) -> StepResult:
        """Dispatch one isolated-browser interaction to the DevTools provider."""
        if step.kind is StepKind.LAUNCH_BROWSER:
            result = actions.launch_browser(step.target or "")
        elif step.kind is StepKind.NAVIGATE_BROWSER:
            result = actions.navigate(step.target or "")
        elif step.kind is StepKind.INSPECT_PAGE:
            result = actions.inspect_page(step.target or "")
        elif step.kind is StepKind.FIND_PAGE_ELEMENT:
            result = actions.find_page_element(step.target or "")
        elif step.kind is StepKind.INTERACT_PAGE_ELEMENT:
            result = actions.interact_page_element(step.target or "")
        else:
            result = actions.wait_page(step.target or "", step.timeout_seconds)
        return replace(result, step_id=step.step_id)

    def _run_file_text_step(self, step: WorkflowStep, allowed_root: Path | None) -> StepResult:
        """Read-only check that a bounded text file inside the authorized root contains text."""
        if allowed_root is None:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.INCONCLUSIVE,
                message="No authorized folder was provided for this text check.",
            )
        parsed = json.loads(step.target or "{}")
        target_path = Path(parsed["path"])
        if target_path.is_symlink():
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message="The target must not be a symbolic link.",
            )
        target = target_path.resolve(strict=False)
        try:
            root = allowed_root.resolve(strict=True)
        except FileNotFoundError:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.INCONCLUSIVE,
                message="The authorized folder is unavailable.",
            )
        try:
            target.relative_to(root)
        except ValueError:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message="The target is outside the authorized folder.",
            )
        if not target.is_file():
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message=f"Could not find {target.name} in the authorized folder.",
            )
        if target.stat().st_size > MAX_TEXT_FILE_BYTES:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message=f"The file is larger than the {MAX_TEXT_FILE_BYTES} byte evidence bound.",
            )
        expected = parsed["contains"]
        try:
            content = target.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message=f"The file could not be read for verification: {error}",
            )
        if expected not in content:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message=f"The expected text does not appear in {target.name}.",
                evidence=(f"contains={expected}", f"path={target}", "match=false"),
            )
        return StepResult(
            step_id=step.step_id,
            status=StepStatus.VERIFIED,
            message=step.message,
            evidence=(f"contains={expected}", f"path={target}", "match=true"),
        )

    @staticmethod
    def _check_postcondition(step: WorkflowStep, allowed_root: Path | None) -> StepResult:
        if step.postcondition is PostconditionKind.PATH_EXISTS:
            return WorkflowRunner._run_path_step(
                WorkflowStep(
                    step.step_id,
                    step.name,
                    StepKind.VERIFY_PATH_EXISTS,
                    "Postcondition verified.",
                    step.target,
                ),
                allowed_root,
            )
        return StepResult(step.step_id, StepStatus.FAILED, "Postcondition was not met.")

    @staticmethod
    def _run_path_step(step: WorkflowStep, allowed_root: Path | None) -> StepResult:
        if allowed_root is None:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.INCONCLUSIVE,
                message="No authorized folder was provided for this path check.",
            )
        target_path = Path(step.target or "")
        if target_path.is_symlink():
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message="The target must not be a symbolic link.",
            )
        target = target_path.resolve(strict=False)
        try:
            root = allowed_root.resolve(strict=True)
        except FileNotFoundError:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.INCONCLUSIVE,
                message="The authorized folder is unavailable.",
            )
        try:
            target.relative_to(root)
        except ValueError:
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message="The target is outside the authorized folder.",
            )
        if not target.is_file():
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED,
                message=f"Could not find {target.name} in the authorized folder.",
            )
        stat = target.stat()
        evidence = (
            f"path={target}",
            f"size={stat.st_size}",
        )
        return StepResult(
            step_id=step.step_id,
            status=StepStatus.VERIFIED,
            message=step.message,
            evidence=evidence,
        )
