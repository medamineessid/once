"""Qt-free services that connect the UI to the workflow engine."""

from __future__ import annotations

import atexit
import contextlib
import json
import logging
import os
import sqlite3
import tempfile
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

from ai.analyze_recording import analyze_recording
from ai.approval import ApprovedProposal
from ai.models import AnalysisRequest, ProviderDraft
from controller.approvals import (
    ApplicationApprovalStore,
    ApplicationIdentity,
    DatabaseApplicationApprovalStore,
    executable_launch_paths,
    launch_identities_from_events,
)
from engine.acceptance import load_acceptance_cases
from engine.agent_change import ApprovedChange, ChangeReview, approve_change
from engine.desktop import (
    DESKTOP_EXECUTION_POLICY,
    is_desktop_approval,
    workflow_for_desktop_execution,
)
from engine.desktop import (
    confirmed_destructive_steps as _approval_confirmed_destructive_steps,
)
from engine.errors import AgentIntegrationError, StorageError, WorkflowValidationError
from engine.loop import FixProposer, LoopController, LoopPolicy, LoopRun
from engine.replay import (
    DESKTOP_INTERACTION_POLICY,
    MUTATING_DESKTOP_KINDS,
    ReplayExecutor,
    ReplayPreview,
)
from engine.resolve.models import ClueKind, Surface
from engine.verifier import (
    AcceptanceVerifier,
    AllowlistedCommand,
    EvidenceBundle,
)
from engine.workflow import (
    BrowserActions,
    DesktopActions,
    StepDescriptor,
    StepKind,
    StepResult,
    StepStatus,
    UIElementInspector,
    WaitBudget,
    WaitCondition,
    WindowInspector,
    Workflow,
    WorkflowRun,
    WorkflowRunner,
    WorkflowStatus,
    WorkflowStep,
    workflow_fingerprint,
)
from integrations.coding_agent import GitRepository, WorktreeCheckout, run_agent_for_proposal
from recorder.models import RecordedEvent
from storage.database import connect
from storage.history import (
    AgentProposalRecord,
    ExecutionHistory,
    ProposalVerificationRecord,
    WorktreeRecord,
)
from storage.layouts import LayoutLoadResult, delete_layout, load_layout, save_layout
from storage.overrides import OverrideRecord, OverrideStore, RepairRecord, RepairStore, RepairStores
from storage.workflows import load_workflow, save_workflow

logger = logging.getLogger(__name__)

#: Local settings file for the folder the user authorized Once to work in.
ALLOWED_ROOT_FILENAME = "authorized-folder.json"

#: Default bounded wait for a desktop smart-replay step with no wait budget.
#: A launch step returns as soon as the process starts; its window and controls
#: can appear a moment later (seen with Notepad, 2026-12-23).
SMART_REPLAY_STEP_WAIT_SECONDS = 5.0
SMART_REPLAY_STEP_POLL_SECONDS = 0.2
#: Small bounded pause between visible desktop actions, so a recorded task
#: reads as a human sequence instead of flashing past in one frame.
DESKTOP_STEP_PACING_SECONDS = 0.6


def desktop_smart_replay_step(step: WorkflowStep) -> WorkflowStep:
    """Add a bounded element wait when a descriptor step carries none."""
    if step.wait is not None or step.descriptor is None:
        return step
    return replace(
        step,
        wait=WaitBudget(
            WaitCondition.ELEMENT_PRESENT,
            SMART_REPLAY_STEP_WAIT_SECONDS,
            SMART_REPLAY_STEP_POLL_SECONDS,
        ),
    )


#: Descriptor clues that map onto the deterministic element target fields.
_ELEMENT_CLUE_FIELDS: dict[ClueKind, str] = {
    ClueKind.AUTOMATION_ID: "automation_id",
    ClueKind.ROLE: "control_type",
    ClueKind.NAME: "name",
}


class _DesktopSmartReplayProvider:
    """Build the real UI Automation or Chrome replay layer for one descriptor step."""

    def __init__(self, browser_actions: BrowserActions | None = None) -> None:
        self._browser_actions = browser_actions

    def handles(self, step: WorkflowStep) -> bool:
        if step.descriptor is None:
            return False
        if step.descriptor.surface is Surface.WEB:
            from integrations.chrome_web_adapter import WEB_STEP_KINDS

            return step.kind in WEB_STEP_KINDS
        from integrations.uia_adapter import UIA_STEP_KINDS

        return step.kind in UIA_STEP_KINDS

    def run_step(self, step: WorkflowStep, cancel_check: Callable[[], bool]) -> StepResult:
        from engine.smart_replay import SmartReplay, SmartReplayOptions
        from integrations.uia_adapter import PywinautoSurface, UiaTargetAdapter

        if step.descriptor is None:
            return StepResult(
                step.step_id,
                StepStatus.FAILED,
                "This step has no target clues, so Once stopped instead of guessing.",
            )
        if step.descriptor.surface is Surface.WEB:
            build_adapter = getattr(self._browser_actions, "web_adapter", None)
            if not callable(build_adapter):
                return StepResult(
                    step.step_id,
                    StepStatus.FAILED,
                    "No Chrome DevTools provider was configured, so Once stopped "
                    "instead of guessing. Nothing was clicked.",
                )
            adapter = build_adapter(step.target or "{}")
            replay = SmartReplay(adapter, SmartReplayOptions(enabled=True, unattended=False))
            return replay.run_step(step, cancel_check)
        step = desktop_smart_replay_step(step)
        target = step.target or "{}"
        adapter = UiaTargetAdapter(
            PywinautoSurface(target),
            target,
        )
        replay = SmartReplay(adapter, SmartReplayOptions(enabled=True, unattended=False))
        return replay.run_step(step, cancel_check)


@dataclass(frozen=True)
class StepReplayability:
    """One step's replayability and a plain-language reason."""

    step_id: str
    kind: str
    replayable: bool
    reason: str


def classify_workflow_steps(workflow: Workflow) -> tuple[StepReplayability, ...]:
    """Classify every workflow step as replayable or observation-only.

    A step is replayable when the replay policy allows its kind. Read-only
    steps replay without mutating anything; mutating desktop steps replay
    only after the recorded application is approved. Every other step (for
    example a REPORT observation, or a recorded action the engine cannot
    convert to a step kind) is observation-only: it is shown to the user but
    never performed.
    """
    results: list[StepReplayability] = []
    for step in workflow.steps:
        if step.kind is StepKind.REPORT:
            results.append(
                StepReplayability(
                    step.step_id,
                    step.kind.value,
                    False,
                    "This step only records an observation; nothing is performed.",
                )
            )
        elif step.kind in DESKTOP_INTERACTION_POLICY.allowed_kinds:
            if step.kind in MUTATING_DESKTOP_KINDS:
                results.append(
                    StepReplayability(
                        step.step_id,
                        step.kind.value,
                        True,
                        "This step performs an action once the application is approved.",
                    )
                )
            else:
                results.append(
                    StepReplayability(
                        step.step_id,
                        step.kind.value,
                        True,
                        "This step is read-only and can be replayed.",
                    )
                )
        else:
            results.append(
                StepReplayability(
                    step.step_id,
                    step.kind.value,
                    False,
                    f"This {step.kind.value} step is not a replayable action.",
                )
            )
    return tuple(results)


class WorkflowService:
    """Create and execute the currently supported local workflow definitions."""

    def __init__(
        self,
        runner: WorkflowRunner | None = None,
        history: ExecutionHistory | None = None,
        workflow_directory: Path | None = None,
        window_inspector: WindowInspector | None = None,
        ui_element_inspector: UIElementInspector | None = None,
        desktop_actions: DesktopActions | None = None,
        browser_actions: BrowserActions | None = None,
        layout_connection: sqlite3.Connection | None = None,
        approval_store: ApplicationApprovalStore | None = None,
        kill_switch: object | None = None,
        app_data_dir: Path | None = None,
        smart_replay_provider: object | None = None,
        repair_stores: RepairStores | None = None,
    ) -> None:
        self._runner = runner or WorkflowRunner()
        self._replay = ReplayExecutor()
        self._desktop_replay = ReplayExecutor(DESKTOP_EXECUTION_POLICY)
        self._app_data_dir = app_data_dir
        self._allowed_root: Path | None = None
        self._smart_replay_enabled = False
        self._smart_replay_explicit = False
        self._smart_replay_settings_present = False
        if app_data_dir is not None:
            self.set_app_data_dir(app_data_dir)
        if kill_switch is None:
            try:
                from integrations.kill_switch import HotkeyKillSwitch

                self._kill_switch: object | None = HotkeyKillSwitch()
            except (ImportError, OSError, RuntimeError):
                self._kill_switch = None
        else:
            self._kill_switch = kill_switch
        if window_inspector is None:
            from integrations.windows_automation import PywinautoWindowInspector

            self._window_inspector = PywinautoWindowInspector().inspect
        else:
            self._window_inspector = window_inspector
        if ui_element_inspector is None:
            from integrations.windows_automation import PywinautoWindowInspector

            self._ui_element_inspector = PywinautoWindowInspector().inspect_element
        else:
            self._ui_element_inspector = ui_element_inspector
        if desktop_actions is None:
            from integrations.windows_desktop import PywinautoDesktopActions

            approvals_adapter = (
                approval_store
                if approval_store is not None and callable(getattr(approval_store, "find", None))
                else None
            )
            self._desktop_actions: DesktopActions | None = PywinautoDesktopActions(
                approvals=approvals_adapter
            )
        else:
            self._desktop_actions = desktop_actions
        if browser_actions is None:
            from integrations.chrome_devtools import ChromeDevtoolsActions

            self._browser_actions: BrowserActions | None = ChromeDevtoolsActions()
        else:
            self._browser_actions = browser_actions
        self._smart_replay_provider = smart_replay_provider or _DesktopSmartReplayProvider(
            browser_actions=self._browser_actions
        )
        self._history = history
        self._overrides = repair_stores.overrides if repair_stores is not None else None
        self._repairs = repair_stores.repairs if repair_stores is not None else None
        self._layout_connection = layout_connection
        self._workflow_directory = workflow_directory
        self._approval_store = approval_store
        if workflow_directory is not None:
            workflow_directory.mkdir(parents=True, exist_ok=True)
        # Normal app exit closes every engine-launched browser. Hard crashes
        # are out of scope for this hook (documented in docs/decisions.md).
        atexit.register(self.close_browser_sessions)

    def close_browser_sessions(self) -> None:
        """Close every engine-launched browser and remove its temporary profile.

        Idempotent: providers that do not own browsers, repeated calls, and
        services with a fake provider that has no ``shutdown`` are no-ops.
        """
        shutdown = getattr(self._browser_actions, "shutdown", None)
        if callable(shutdown):
            shutdown()

    def set_allowed_root(self, root: Path | None) -> None:
        """Record and persist the folder the user authorized Once to work in."""
        self._allowed_root = None if root is None else Path(root)
        self._persist_allowed_root()

    def _persist_allowed_root(self) -> None:
        """Write the authorized folder setting when a data folder is configured."""
        if self._app_data_dir is None:
            return
        settings_path = self._app_data_dir / ALLOWED_ROOT_FILENAME
        temporary_path: Path | None = None
        try:
            if self._allowed_root is None:
                settings_path.unlink(missing_ok=True)
                return
            self._app_data_dir.mkdir(parents=True, exist_ok=True)
            descriptor, temporary_name = tempfile.mkstemp(
                dir=self._app_data_dir,
                prefix=".authorized-folder-",
                suffix=".tmp",
            )
            temporary_path = Path(temporary_name)
            with os.fdopen(descriptor, "w", encoding="utf-8") as temporary:
                temporary.write(
                    json.dumps({"path": str(self._allowed_root)}, ensure_ascii=False) + "\n"
                )
                temporary.flush()
                os.fsync(temporary.fileno())
            temporary_path.replace(settings_path)
            temporary_path = None
        except OSError as error:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            logger.warning("The authorized folder setting could not be saved: %s", error)

    def _load_allowed_root(self) -> None:
        """Load the saved authorized folder; an unreadable record selects none."""
        if self._app_data_dir is None:
            return
        settings_path = self._app_data_dir / ALLOWED_ROOT_FILENAME
        try:
            payload = json.loads(settings_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            self._allowed_root = None
            return
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            logger.warning("Ignoring an unreadable authorized folder setting: %s", error)
            self._allowed_root = None
            return
        if not isinstance(payload, dict) or set(payload) != {"path"}:
            logger.warning("Ignoring an authorized folder setting with unexpected fields.")
            self._allowed_root = None
            return
        value = payload.get("path")
        if not isinstance(value, str) or not value.strip():
            self._allowed_root = None
            return
        self._allowed_root = Path(value)

    @property
    def allowed_root(self) -> Path | None:
        """The authorized folder, or None when the user has not chosen one."""
        return self._allowed_root

    def analyze_recording(
        self, request: AnalysisRequest, *, allow_cloud: bool = False
    ) -> ProviderDraft:
        """Build a reviewable draft locally unless cloud use was allowed."""
        return analyze_recording(request, allow_cloud=allow_cloud)

    @property
    def kill_switch(self) -> object | None:
        """The run-scoped kill switch listener, if available."""
        return self._kill_switch

    @property
    def layout_storage_configured(self) -> bool:
        """Whether editor metadata has a configured SQLite connection."""
        return self._layout_connection is not None

    @property
    def smart_replay_enabled(self) -> bool:
        """Whether descriptor-based replay is enabled for this service."""
        if self._smart_replay_explicit or self._smart_replay_settings_present:
            return self._smart_replay_enabled
        return os.environ.get("ONCE_SMART_REPLAY", "").strip() == "1"

    def set_app_data_dir(self, app_data_dir: Path) -> None:
        """Load local settings from the app data directory."""
        self._app_data_dir = Path(app_data_dir)
        self._load_allowed_root()
        settings_path = self._app_data_dir / "smart-replay.json"
        self._smart_replay_settings_present = settings_path.exists()
        try:
            payload = json.loads(settings_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                self._smart_replay_enabled = False
                self._smart_replay_explicit = False
                return
            enabled = payload.get("enabled")
            if not isinstance(enabled, bool):
                self._smart_replay_enabled = False
                self._smart_replay_explicit = False
                return
            self._smart_replay_enabled = enabled
            self._smart_replay_explicit = True
        except FileNotFoundError:
            self._smart_replay_enabled = False
            self._smart_replay_explicit = False
            self._smart_replay_settings_present = False
        except (json.JSONDecodeError, OSError):
            self._smart_replay_enabled = False
            self._smart_replay_explicit = False

    def set_smart_replay_enabled(self, enabled: bool) -> bool:
        """Persist the smart-replay switch and return its effective state."""
        desired = bool(enabled)
        if self._app_data_dir is not None:
            self._app_data_dir.mkdir(parents=True, exist_ok=True)
            settings_path = self._app_data_dir / "smart-replay.json"
            temporary_path: Path | None = None
            try:
                descriptor, temporary_name = tempfile.mkstemp(
                    dir=self._app_data_dir,
                    prefix=".smart-replay-",
                    suffix=".tmp",
                )
                temporary_path = Path(temporary_name)
                with os.fdopen(descriptor, "w", encoding="utf-8") as temporary:
                    temporary.write(json.dumps({"enabled": desired}, ensure_ascii=False) + "\n")
                    temporary.flush()
                    os.fsync(temporary.fileno())
                temporary_path.replace(settings_path)
                temporary_path = None
            except OSError:
                if temporary_path is not None:
                    temporary_path.unlink(missing_ok=True)
                raise
        self._smart_replay_enabled = desired
        self._smart_replay_explicit = True
        self._smart_replay_settings_present = True
        return self.smart_replay_enabled

    def _active_smart_replay(self) -> object | None:
        """Return the provider only when smart replay is enabled."""
        return self._smart_replay_provider if self.smart_replay_enabled else None

    @classmethod
    def for_app_data(cls, app_data_dir: Path) -> WorkflowService:
        """Create a service backed by the application's local data directory."""
        workflow_directory = app_data_dir / "workflows"
        workflow_directory.mkdir(parents=True, exist_ok=True)
        connection = connect(app_data_dir / "once.db")
        history = ExecutionHistory(connection)
        return cls(
            history=history,
            workflow_directory=workflow_directory,
            layout_connection=connection,
            approval_store=DatabaseApplicationApprovalStore(app_data_dir / "once.db"),
            app_data_dir=app_data_dir,
            repair_stores=RepairStores.for_connection(connection),
        )

    # ------------------------------------------------- application approvals

    def unapproved_application_identities(
        self, events: Iterable[RecordedEvent]
    ) -> tuple[ApplicationIdentity, ...]:
        """Recorded launch identities the user has not approved even once.

        With no approval store configured (tests, legacy flows) nothing is
        pending, so existing scripts and reviews keep working unchanged.
        """
        if self._approval_store is None:
            return ()
        pending: list[ApplicationIdentity] = []
        for identity in launch_identities_from_events(events):
            if not identity.describes_something():
                continue
            if not self._approval_store.is_approved(identity):
                pending.append(identity)
        return tuple(pending)

    def approve_application(self, identity: ApplicationIdentity) -> None:
        """Write one explicit human approval through the abstraction."""
        if self._approval_store is not None:
            self._approval_store.approve(identity)

    def is_application_approved(self, identity: ApplicationIdentity) -> bool:
        """Whether this identity was approved; true when checks are unconfigured."""
        if self._approval_store is None:
            return True
        return self._approval_store.is_approved(identity)

    def approve_workflow_applications(self, workflow: Workflow) -> None:
        """Register explicit approval for existing executables in a workflow's launch steps."""
        if self._approval_store is None:
            return
        from storage.app_registry import executable_sha256

        for raw_path in executable_launch_paths(workflow):
            exe = Path(raw_path)
            if exe.is_file():
                self.approve_application(
                    ApplicationIdentity(
                        name=exe.stem,
                        executable_path=str(exe),
                        executable_sha256=executable_sha256(exe),
                    )
                )

    @staticmethod
    def demo_workflow() -> Workflow:
        """Return a visible, deterministic workflow used by the first UI milestone."""
        return Workflow(
            workflow_id="demo-local-workflow",
            name="Local workflow foundation demo",
            steps=(
                WorkflowStep(
                    step_id="inspect",
                    name="Inspect workflow",
                    kind=StepKind.REPORT,
                    message="Workflow definition accepted.",
                ),
                WorkflowStep(
                    step_id="record",
                    name="Record controlled result",
                    kind=StepKind.REPORT,
                    message="Controlled result recorded locally.",
                ),
            ),
        )

    def run_demo(self) -> WorkflowRun:
        """Execute the demo through the same service path used by future workflows."""
        return self.run_workflow(self.demo_workflow())

    def run_workflow(
        self,
        workflow: Workflow,
        allowed_root: Path | None = None,
        cancel_check: Callable[[], bool] | None = None,
        progress_callback: Callable[[StepResult], None] | None = None,
    ) -> WorkflowRun:
        """Execute a workflow and persist its real outcome when history is configured.

        This is the fallback path. It refuses any workflow that mutates the
        desktop, because those steps may run only through
        `run_desktop_approved` with a `DesktopApproval`. Refusing up front also
        means an earlier read-only step is not performed for a run that cannot
        finish.
        """
        if any(step.kind in MUTATING_DESKTOP_KINDS for step in workflow.steps):
            raise WorkflowValidationError(
                "This workflow changes your desktop, so it needs your approval before "
                "it can run. Open it, review the steps, and approve it first."
            )
        run = self._runner.run(
            workflow,
            allowed_root=allowed_root,
            cancel_check=cancel_check,
            progress_callback=progress_callback,
        )
        if self._history is not None:
            self._history.record(run)
        return run

    def save(self, workflow: Workflow, path: Path | None = None) -> Path:
        """Validate and save a workflow through the storage boundary."""
        if self._workflow_directory is None and path is None:
            raise WorkflowValidationError("Workflow storage is not configured.")
        destination = path or self._workflow_directory / f"{workflow.workflow_id}.json"
        save_workflow(workflow, destination)
        return destination

    def open_editor(self, workflow: Workflow):
        """Open a Qt-free editor session for one validated workflow."""
        from controller.editor import WorkflowEditorSession

        return WorkflowEditorSession(workflow)

    def save_approved(self, proposal: ApprovedProposal) -> Path:
        """Save only a proposal that passed the explicit approval gate.

        Refuses a workflow that has no steps Once can perform: an
        observation-only recording is not a runnable automation.
        """
        if not isinstance(proposal, ApprovedProposal):
            raise WorkflowValidationError("Only an explicitly approved proposal can be saved.")
        replayable = any(step.replayable for step in classify_workflow_steps(proposal.workflow))
        if not replayable:
            raise WorkflowValidationError(
                "This task has no steps Once can perform. It only records observations, "
                "so there is nothing to save as a runnable automation. Record the task "
                "again, or remove the observation-only steps."
            )
        self.approve_workflow_applications(proposal.workflow)
        return self.save(proposal.workflow)

    def save_layout(
        self,
        workflow_id: str,
        node_positions: dict[str, tuple[float, float]],
        notes: dict[str, str],
        step_ids: set[str] | frozenset[str] | None = None,
    ) -> None:
        """Persist editor metadata without adding it to the workflow definition."""
        if self._layout_connection is None:
            raise WorkflowValidationError("Layout storage is not configured.")
        try:
            save_layout(
                self._layout_connection,
                workflow_id,
                node_positions,
                notes,
                step_ids=step_ids,
            )
        except ValueError as error:
            raise WorkflowValidationError(str(error)) from error

    def load_layout(self, workflow_id: str) -> LayoutLoadResult:
        """Load editor metadata and preserve a visible corrupt-record warning."""
        if self._layout_connection is None:
            return LayoutLoadResult(None, None)
        return load_layout(self._layout_connection, workflow_id)

    def run_approved(
        self,
        proposal: ApprovedProposal,
        allowed_root: Path | None = None,
        cancel_check: Callable[[], bool] | None = None,
        progress_callback: Callable[[StepResult], None] | None = None,
    ) -> WorkflowRun:
        """Execute only a proposal that passed the explicit approval gate."""
        if not isinstance(proposal, ApprovedProposal):
            raise WorkflowValidationError("Only an explicitly approved proposal can run.")
        return self.run_replay(
            proposal.workflow,
            allowed_root=allowed_root,
            cancel_check=cancel_check,
            progress_callback=progress_callback,
        )

    def preview_replay(self, workflow: Workflow) -> ReplayPreview:
        """Return a policy check and readable preview without executing."""
        return self._replay.preview(workflow)

    def preview_desktop_replay(self, workflow: Workflow) -> ReplayPreview:
        """Preview a desktop workflow under the desktop policy without running it."""
        return self._desktop_replay.preview(workflow)

    def _start_kill_switch(self) -> object | None:
        """Arm the global hotkey kill switch for one replay run."""
        kill_switch = self._kill_switch
        if kill_switch is not None and callable(getattr(kill_switch, "start", None)):
            try:
                kill_switch.start()
                return kill_switch
            except (OSError, RuntimeError):
                return None
        return None

    @staticmethod
    def _stop_kill_switch(kill_switch: object | None) -> None:
        """Disarm the global hotkey kill switch after a replay run."""
        if kill_switch is not None and callable(getattr(kill_switch, "stop", None)):
            with contextlib.suppress(OSError, RuntimeError):
                kill_switch.stop()

    def run_desktop_approved(
        self,
        approval: object,
        allowed_root: Path | None = None,
        cancel_check: Callable[[], bool] | None = None,
        progress_callback: Callable[[StepResult], None] | None = None,
        keep_browsers_after_run: bool = False,
        start_at_step_id: str | None = None,
        overrides: Mapping[str, StepDescriptor] | None = None,
    ) -> WorkflowRun:
        """Execute only a desktop workflow that passed the explicit approval gate.

        Mutating desktop steps cannot reach this method without a
        `DesktopApproval` produced by `engine.desktop.approve_desktop_workflow`;
        the desktop policy re-validates the allowlist at execution time.

        Browser sessions are closed when the run finishes, fails, or is
        cancelled (the approval gate is per workflow, so no browser is allowed
        to outlive its approved run). Set `keep_browsers_after_run=True` only
        for a launch-only run whose DevTools port is deliberately handed to a
        later run; that later run closes the browser when it finishes.

        Target overrides may only restate a target already present in the
        approved workflow. A mismatch is refused before the first action, so a
        caller cannot substitute a new target after the gate issued its
        approval.
        """
        if not is_desktop_approval(approval):
            raise WorkflowValidationError(
                "Only a workflow approved through the desktop approval gate can "
                "run desktop actions."
            )
        workflow = workflow_for_desktop_execution(approval)
        confirmed_destructive = _approval_confirmed_destructive_steps(approval)
        self._validate_approved_overrides(workflow, overrides)
        self.approve_workflow_applications(workflow)
        kill_switch = self._start_kill_switch()

        def active_cancel() -> bool:
            return bool(
                (cancel_check is not None and cancel_check())
                or (kill_switch is not None and getattr(kill_switch, "triggered", False))
            )

        run = None
        try:
            run = self._desktop_replay.execute(
                workflow,
                allowed_root=allowed_root,
                cancel_check=active_cancel,
                progress_callback=progress_callback,
                window_inspector=self._window_inspector,
                ui_element_inspector=self._ui_element_inspector,
                desktop_actions=self._desktop_actions,
                browser_actions=self._browser_actions,
                smart_replay=self._active_smart_replay(),
                start_at_step_id=start_at_step_id,
                overrides=overrides,
                confirmed_destructive_steps=confirmed_destructive,
                step_pacing_seconds=DESKTOP_STEP_PACING_SECONDS,
            )
        finally:
            self._stop_kill_switch(kill_switch)
            if run is None or run.status in (
                WorkflowStatus.FAILED,
                WorkflowStatus.CANCELLED,
            ):
                self._cleanup_launched_applications()
            if not keep_browsers_after_run:
                self.close_browser_sessions()
        if self._history is not None:
            self._history.record(run)
        return run

    def repair_step(self, workflow: Workflow, step_id: str, descriptor: StepDescriptor) -> Workflow:
        """Return a new workflow with one step's target replaced, never mutated.

        The picked descriptor is stored on the step for smart replay, and its
        element identity is also copied into the deterministic target so a
        repair retry works with smart replay at its default-off setting.
        """
        if not isinstance(descriptor, StepDescriptor):
            raise WorkflowValidationError("A repair needs a control descriptor.")
        steps = list(workflow.steps)
        for index, step in enumerate(steps):
            if step.step_id != step_id:
                continue
            steps[index] = replace(
                step,
                descriptor=descriptor,
                target=self._target_with_descriptor_element(step, descriptor),
            )
            updated = Workflow(workflow.workflow_id, workflow.name, tuple(steps))
            self._runner.validate(updated)
            return updated
        raise WorkflowValidationError(f"Step {step_id} is not part of this workflow.")

    @staticmethod
    def _target_with_descriptor_element(step: WorkflowStep, descriptor: StepDescriptor) -> str:
        """Copy a picked target's element identity into its declared target JSON."""
        target_text = step.target or ""
        try:
            target = json.loads(target_text)
        except (TypeError, ValueError):
            return target_text
        if not isinstance(target, dict) or not isinstance(target.get("element"), dict):
            return target_text
        fields: dict[str, str] = {}
        for clue in descriptor.clues:
            field = _ELEMENT_CLUE_FIELDS.get(clue.kind)
            value = clue.value.strip() if isinstance(clue.value, str) else ""
            if field is not None and field not in fields and value:
                fields[field] = value
        if not fields:
            return target_text
        target["element"] = fields
        return json.dumps(target, sort_keys=True)

    def save_override(
        self,
        workflow: Workflow,
        step_id: str,
        descriptor: StepDescriptor,
        source: str = "pick",
    ) -> str:
        """Persist the target the user approved for one step of this workflow.

        The fingerprint is computed over the workflow *after* the descriptor is
        applied, because that is the workflow the retry will approve and run.
        """
        store = self._require_overrides()
        updated = self.repair_step(workflow, step_id, descriptor)
        return store.put(
            updated.workflow_id,
            workflow_fingerprint(updated),
            step_id,
            descriptor,
            source,
        )

    def saved_override_for_step(self, workflow: Workflow, step_id: str) -> OverrideRecord | None:
        """Return the saved target that still belongs to this workflow version.

        A restart reloads the workflow file, which does not carry the repaired
        descriptor, so the panel cannot look the target up by the file's
        fingerprint. It is valid only when applying it to the current steps
        reproduces the fingerprint it was saved with; any other edit leaves it
        stale and it is not offered.
        """
        store = self._require_overrides()
        for record in store.list_for_workflow(workflow.workflow_id):
            if record.step_id != step_id:
                continue
            try:
                candidate = self.repair_step(workflow, step_id, record.descriptor)
            except WorkflowValidationError:
                continue
            if workflow_fingerprint(candidate) == record.workflow_fingerprint:
                return record
        return None

    def retry_from_step(
        self,
        approval: object,
        *,
        failed_run_id: str,
        step_id: str,
        override_id: str,
        allowed_root: Path | None = None,
        cancel_check: Callable[[], bool] | None = None,
    ) -> WorkflowRun:
        """Rerun an approved workflow from the step that failed.

        Every check runs before the first action: the approval must be gate
        issued and freshly obtained for the workflow that carries the new
        target, the saved target must still match that workflow, and the named
        run must really have failed at this step. The retry then goes through
        ``run_desktop_approved`` so the kill switch, approval re-check, cleanup,
        and history persistence stay in one path.
        """
        workflow = workflow_for_desktop_execution(approval)
        fingerprint = workflow_fingerprint(workflow)
        override = self._require_overrides().get_by_id(override_id)
        if override is None:
            raise WorkflowValidationError(
                "That saved target is no longer stored, so the retry was refused. "
                "Pick the target again."
            )
        if override.workflow_id != workflow.workflow_id:
            raise WorkflowValidationError(
                "That saved target belongs to a different workflow, so the retry was refused."
            )
        if override.workflow_fingerprint != fingerprint:
            raise WorkflowValidationError(
                "This workflow changed after the target was saved, so the saved target is "
                "out of date. Pick the target again, then approve and retry."
            )
        if override.step_id != step_id:
            raise WorkflowValidationError(
                "The saved target is for a different step, so the retry was refused."
            )
        approved_step = next((step for step in workflow.steps if step.step_id == step_id), None)
        if approved_step is None:
            raise WorkflowValidationError(f"Step {step_id} is not part of this workflow.")
        if approved_step.descriptor != override.descriptor:
            raise WorkflowValidationError(
                "The approved workflow does not carry this saved target, so the retry was "
                "refused. Approve the updated target first."
            )
        self._require_failed_run(failed_run_id, workflow.workflow_id, step_id)
        run = self.run_desktop_approved(
            approval,
            allowed_root=allowed_root,
            cancel_check=cancel_check,
            start_at_step_id=step_id,
            overrides={step_id: override.descriptor},
        )
        self._require_repairs().create(
            workflow_id=workflow.workflow_id,
            failed_run_id=failed_run_id,
            retry_run_id=run.run_id,
            step_id=step_id,
            override_id=override.override_id,
        )
        return run

    def record_repair(
        self,
        *,
        workflow_id: str,
        failed_run_id: str,
        retry_run_id: str,
        step_id: str,
        override_id: str,
    ) -> str:
        """Link a failed run to the retry that repaired it."""
        if self._history is None or self._history.get_run(retry_run_id) is None:
            raise WorkflowValidationError(
                "That retry run is not in the history, so the repair was not recorded."
            )
        return self._require_repairs().create(
            workflow_id=workflow_id,
            failed_run_id=failed_run_id,
            retry_run_id=retry_run_id,
            step_id=step_id,
            override_id=override_id,
        )

    def list_repairs(self, workflow_id: str) -> tuple[RepairRecord, ...]:
        """Return every repair recorded for one workflow, oldest first."""
        return self._require_repairs().list_for_workflow(workflow_id)

    def list_overrides(self, workflow_id: str) -> tuple[OverrideRecord, ...]:
        """Return every saved target for one workflow, oldest first."""
        return self._require_overrides().list_for_workflow(workflow_id)

    @staticmethod
    def _validate_approved_overrides(
        workflow: Workflow,
        overrides: Mapping[str, StepDescriptor] | None,
    ) -> None:
        """Refuse a target the approval did not contain.

        ``workflow`` is the isolated copy of the exact workflow the gate
        approved. An override may only restate one of its targets; accepting a
        different descriptor here would let a caller change what the run does
        without a new human decision.
        """
        if not overrides:
            return
        approved = {step.step_id: step for step in workflow.steps}
        for step_id, descriptor in overrides.items():
            step = approved.get(step_id)
            if step is None:
                raise WorkflowValidationError(
                    f"Step {step_id} is not part of this workflow, so its saved target was refused."
                )
            if step.descriptor != descriptor:
                raise WorkflowValidationError(
                    "A saved target was not part of the approved workflow, so the run was "
                    "refused. Approve the updated target first."
                )

    def _require_failed_run(self, failed_run_id: str, workflow_id: str, step_id: str) -> None:
        """Refuse a retry whose earlier run did not fail at this step."""
        record = None if self._history is None else self._history.get_run(failed_run_id)
        if record is None:
            raise WorkflowValidationError(
                "That earlier run is not in the history, so the retry was refused."
            )
        if record.run.workflow_id != workflow_id:
            raise WorkflowValidationError(
                "That earlier run belongs to a different workflow, so the retry was refused."
            )
        failed = next((step for step in record.run.results if step.step_id == step_id), None)
        if failed is None or failed.status is not StepStatus.FAILED:
            raise WorkflowValidationError(
                "That step did not fail in the earlier run, so there is nothing to repair."
            )

    def _require_overrides(self) -> OverrideStore:
        """Return the saved-target store or refuse with a plain reason."""
        if self._overrides is None:
            raise WorkflowValidationError("Saved repair targets are not configured.")
        return self._overrides

    def _require_repairs(self) -> RepairStore:
        """Return the repair-link store or refuse with a plain reason."""
        if self._repairs is None:
            raise WorkflowValidationError("Repair history is not configured.")
        return self._repairs

    def _cleanup_launched_applications(self) -> None:
        """Close only applications launched by a failed or cancelled run."""
        cleanup = getattr(self._desktop_actions, "close_launched_applications", None)
        if not callable(cleanup):
            return
        try:
            messages = cleanup()
        except (AttributeError, OSError, RuntimeError) as error:
            logger.warning("Cleanup of launched applications failed: %s", error)
            return
        for message in messages:
            logger.info("Cleanup of launched applications: %s", message)

    def run_replay(
        self,
        workflow: Workflow,
        allowed_root: Path | None,
        cancel_check: Callable[[], bool] | None = None,
        progress_callback: Callable[[StepResult], None] | None = None,
        window_inspector: WindowInspector | None = None,
        ui_element_inspector: UIElementInspector | None = None,
    ) -> WorkflowRun:
        """Execute and persist only actions allowed by the replay policy."""
        kill_switch = self._start_kill_switch()

        def active_cancel() -> bool:
            return bool(
                (cancel_check is not None and cancel_check())
                or (kill_switch is not None and getattr(kill_switch, "triggered", False))
            )

        try:
            run = self._replay.execute(
                workflow,
                allowed_root=allowed_root,
                cancel_check=active_cancel,
                progress_callback=progress_callback,
                window_inspector=window_inspector or self._window_inspector,
                ui_element_inspector=ui_element_inspector or self._ui_element_inspector,
                smart_replay=self._active_smart_replay(),
            )
        finally:
            self._stop_kill_switch(kill_switch)
        if self._history is not None:
            self._history.record(run)
        return run

    def verify_acceptance(
        self,
        cases_path: Path,
        argv: tuple[str, ...],
        timeout_seconds: float = 30.0,
        checkout: Path | None = None,
        cancel_check: Callable[[], bool] | None = None,
    ) -> EvidenceBundle:
        """Run allowlisted acceptance verification and persist the outcome."""
        verifier = AcceptanceVerifier(AllowlistedCommand(argv, timeout_seconds))
        bundle = verifier.verify(
            load_acceptance_cases(cases_path), cancel_check=cancel_check, checkout=checkout
        )
        if self._history is not None:
            self._history.record_verification(bundle)
        return bundle

    def acceptance_history(self) -> tuple[EvidenceBundle, ...]:
        """Return persisted verification runs, newest first."""
        if self._history is None:
            return ()
        return self._history.list_verification_runs()

    def verification_run(self, run_id: str) -> EvidenceBundle | None:
        """Return one persisted verification run by id, or None."""
        if self._history is None:
            return None
        for bundle in self._history.list_verification_runs():
            if bundle.run_id == run_id:
                return bundle
        return None

    def verify_proposal_pre_merge(
        self,
        review: object,
        cases_path: Path,
        verifier_argv: tuple[str, ...],
        timeout_seconds: float,
        worktree_root: Path,
        cancel_check: Callable[[], bool] | None = None,
    ) -> EvidenceBundle:
        """Verify a proposal's exact commit inside a disposable worktree.

        Verification refuses a proposal whose commit no longer matches its
        branch tip or that was already decided, runs the allowlisted checkers
        with {checkout} bound to the worktree, and always restores the main
        checkout unchanged.
        """
        if not isinstance(review, ChangeReview):
            raise WorkflowValidationError("Only a recorded review can be verified.")
        record = self._proposal_record(review.proposal_id)
        if record is not None and record.review != review:
            raise AgentIntegrationError(
                "The proposal you are verifying does not match the recorded "
                "proposal with the same id, so it must be re-proposed and "
                "reviewed again."
            )
        repository = GitRepository(Path(review.repo_path))
        try:
            branch_tip = repository.run_git("rev-parse", f"refs/heads/{review.agent_branch}")
        except AgentIntegrationError as error:
            raise AgentIntegrationError(
                "The proposal's agent branch no longer exists in this "
                "repository, so verification cannot run against it. The "
                "proposal must be proposed and reviewed again."
            ) from error
        if branch_tip != review.agent_tip:
            raise AgentIntegrationError(
                "The proposal commit is no longer the tip of its branch, so it "
                "must be proposed and reviewed again before verification."
            )
        status = self._proposal_status(review.proposal_id)
        if status not in (None, "PENDING"):
            raise AgentIntegrationError(
                "This proposal has already been approved or rejected, so it "
                "cannot be verified again."
            )
        worktree = WorktreeCheckout(
            Path(review.repo_path),
            Path(worktree_root) / f"proposal-{review.proposal_id[:8]}",
        )
        worktree_path = str(worktree.path)
        try:
            worktree.create(review.agent_tip)
        except AgentIntegrationError:
            self._record_worktree(review, worktree_path, "REFUSED")
            raise
        self._record_worktree(review, worktree_path, "ACTIVE")
        try:
            verifier = AcceptanceVerifier(AllowlistedCommand(tuple(verifier_argv), timeout_seconds))
            bundle = verifier.verify(
                load_acceptance_cases(cases_path),
                cancel_check=cancel_check,
                checkout=worktree.path,
            )
        finally:
            closed = worktree.close()
            self._record_worktree(review, worktree_path, "CLOSED" if closed else "LEFTOVER")
        if self._history is not None:
            self._history.record_verification(bundle)
            self._history.record_proposal_verification(
                ProposalVerificationRecord(
                    proposal_id=review.proposal_id,
                    agent_tip=review.agent_tip,
                    phase="PRE_MERGE",
                    verification_run_id=bundle.run_id,
                    passed=bundle.passed and not bundle.cancelled,
                    cancelled=bundle.cancelled,
                    checked_at=datetime.now(UTC).isoformat(),
                )
            )
        return bundle

    def verify_post_merge(
        self,
        repo_path: Path,
        cases_path: Path,
        verifier_argv: tuple[str, ...],
        timeout_seconds: float,
        review: object,
    ) -> EvidenceBundle:
        """Rerun the required verification against the merged main checkout."""
        if not isinstance(review, ChangeReview):
            raise WorkflowValidationError("Only a recorded review can be verified.")
        verifier = AcceptanceVerifier(AllowlistedCommand(tuple(verifier_argv), timeout_seconds))
        bundle = verifier.verify(
            load_acceptance_cases(cases_path), checkout=Path(repo_path).resolve()
        )
        if self._history is not None:
            self._history.record_verification(bundle)
            self._history.record_proposal_verification(
                ProposalVerificationRecord(
                    proposal_id=review.proposal_id,
                    agent_tip=review.agent_tip,
                    phase="POST_MERGE",
                    verification_run_id=bundle.run_id,
                    passed=bundle.passed,
                    cancelled=bundle.cancelled,
                    checked_at=datetime.now(UTC).isoformat(),
                )
            )
        return bundle

    def proposal_verifications(self, proposal_id: str) -> tuple[ProposalVerificationRecord, ...]:
        """Return persisted verifications for one proposal, newest first."""
        if self._history is None:
            return ()
        return self._history.list_proposal_verifications(proposal_id)

    def _record_worktree(self, review: object, path: str, status: str) -> None:
        """Persist one worktree lifecycle event when history is configured."""
        if not isinstance(review, ChangeReview) or self._history is None:
            return
        self._history.record_worktree(
            WorktreeRecord(
                proposal_id=review.proposal_id,
                agent_tip=review.agent_tip,
                path=path,
                status=status,
                created_at=datetime.now(UTC).isoformat(),
                closed_at=datetime.now(UTC).isoformat() if status != "ACTIVE" else None,
            )
        )

    def stale_worktrees(self) -> tuple[WorktreeRecord, ...]:
        """Return un-closed or refused worktree records, for safe recovery."""
        if self._history is None:
            return ()
        return self._history.stale_worktrees()

    def _identity_blocker(self, review: ChangeReview) -> str | None:
        """Return a plain-language message when review differs from the record.

        The reviewed diff, branch names, and commits must be exactly the ones
        recorded when the agent proposed the change; a stale or re-created
        review object must never be approved, applied, or verified.
        """
        record = self._proposal_record(review.proposal_id)
        if record is not None and record.review != review:
            return (
                "The proposal you are viewing does not match the recorded "
                "proposal with the same id. Close and reopen the Agent "
                "proposals tab to show the recorded diff, or reject it and "
                "request the fix again."
            )
        return None

    def _proposal_record(self, proposal_id: str) -> AgentProposalRecord | None:
        if self._history is None:
            return None
        return self._history.proposal_record(proposal_id)

    def approval_blockers(self, review: object) -> tuple[str, ...]:
        """Return plain-language reasons why this proposal cannot be approved."""
        if not isinstance(review, ChangeReview):
            raise WorkflowValidationError("Only a recorded review can be approved.")
        blockers: list[str] = []
        status = self._proposal_status(review.proposal_id)
        if status == "APPROVED":
            blockers.append("This proposal was already approved.")
        elif status == "REJECTED":
            blockers.append("This proposal was rejected.")
        elif status is None:
            blockers.append("This proposal is not recorded in the history database.")
        else:
            identity = self._identity_blocker(review)
            if identity is not None:
                blockers.append(identity)
        pre_merge = [
            record
            for record in self.proposal_verifications(review.proposal_id)
            if record.phase == "PRE_MERGE" and record.agent_tip == review.agent_tip
        ]
        if not pre_merge:
            blockers.append(
                "This proposal has no passed pre-merge verification record. Run "
                "the acceptance checks in the isolated worktree first."
            )
        elif pre_merge[0].cancelled:
            blockers.append(
                "The last pre-merge verification was cancelled, so it must run "
                "again before approval."
            )
        elif not pre_merge[0].passed:
            blockers.append(
                "The last pre-merge verification did not pass, so this proposal cannot be approved."
            )
        repository = GitRepository(Path(review.repo_path))
        try:
            tip_matches = (
                repository.run_git("rev-parse", f"refs/heads/{review.agent_branch}")
                == review.agent_tip
            )
            base_matches = repository.run_git("rev-parse", review.base_branch) == review.base_commit
        except AgentIntegrationError:
            blockers.append(
                "The proposal's branches no longer exist, so it must be "
                "re-proposed and reviewed again."
            )
        else:
            if not tip_matches:
                blockers.append(
                    "The proposal commit is no longer its branch tip, so it must be "
                    "re-proposed and reviewed again."
                )
            if not base_matches:
                blockers.append("The target repository has moved since the proposal was reviewed.")
        return tuple(blockers)

    def run_supervised_loop(
        self,
        cases_path: Path,
        argv: tuple[str, ...],
        timeout_seconds: float,
        policy: LoopPolicy,
        proposer: FixProposer | None = None,
    ) -> LoopRun:
        """Run the bounded verify-fix-rerun loop with allowlisted verification."""
        verifier = AcceptanceVerifier(AllowlistedCommand(argv, timeout_seconds))
        cases = load_acceptance_cases(cases_path)

        def verify_and_record() -> EvidenceBundle:
            bundle = verifier.verify(cases)
            if self._history is not None:
                self._history.record_verification(bundle)
            return bundle

        run = LoopController(verify_and_record, proposer=proposer).run(policy)
        if self._history is not None:
            self._history.record_loop(run)
        return run

    def loop_history(self) -> tuple[LoopRun, ...]:
        """Return persisted loop runs, newest first."""
        if self._history is None:
            return ()
        return self._history.list_loops()

    def request_agent_fix(
        self,
        repo_path: Path,
        argv: tuple[str, ...],
        timeout_seconds: float,
        evidence_path: Path,
    ) -> ChangeReview:
        """Run the allowlisted agent on a separate branch and record the proposal."""
        result = run_agent_for_proposal(repo_path, argv, timeout_seconds, evidence_path)
        if self._history is not None:
            self._history.record_agent_proposal(result.review, datetime.now(UTC).isoformat())
        return result.review

    def agent_proposals(self) -> tuple[AgentProposalRecord, ...]:
        """Return persisted agent proposals, newest first."""
        if self._history is None:
            return ()
        return self._history.list_agent_proposals()

    def approve_agent_change(self, review: object) -> ApprovedChange:
        """Record the human approval only when no blocker remains."""
        if not isinstance(review, ChangeReview):
            raise WorkflowValidationError("Only a real review can be approved.")
        status = self._proposal_status(review.proposal_id)
        if status == "PENDING":
            blockers = self.approval_blockers(review)
            if blockers:
                raise AgentIntegrationError(" ".join(blockers))
        elif status is None:
            raise AgentIntegrationError("This proposal is not recorded in the history.")
        else:
            raise AgentIntegrationError("This proposal has already been approved or rejected.")
        decided_at = datetime.now(UTC).isoformat()
        if self._history is not None:
            self._history.record_agent_decision(review.proposal_id, "APPROVED", decided_at)
        return approve_change(review)

    def reject_agent_proposal(self, review: object) -> str:
        """Record the human rejection of one pending proposal."""
        if not isinstance(review, ChangeReview):
            raise WorkflowValidationError("Only a real review can be rejected.")
        status = self._proposal_status(review.proposal_id)
        if status != "PENDING":
            raise AgentIntegrationError("This proposal has already been approved or rejected.")
        decided_at = datetime.now(UTC).isoformat()
        if self._history is not None:
            self._history.record_agent_decision(review.proposal_id, "REJECTED", decided_at)
        return decided_at

    def _proposal_status(self, proposal_id: str) -> str | None:
        if self._history is None:
            return None
        return self._history.proposal_status(proposal_id)

    def apply_agent_change(self, approved: object) -> str:
        """Fast-forward only a gate-approved agent change; never push or rebase."""
        if not isinstance(approved, ApprovedChange):
            raise WorkflowValidationError(
                "Only an explicitly approved change can be applied. "
                "Review the diff and approve it first."
            )
        review = approved.review
        status = self._proposal_status(review.proposal_id)
        if status != "APPROVED":
            raise AgentIntegrationError("Only a proposal with a recorded approval can be applied.")
        identity = self._identity_blocker(review)
        if identity is not None:
            raise AgentIntegrationError(identity)
        repository = GitRepository(Path(review.repo_path))
        repository.ensure_clean()
        if repository.current_branch() != review.base_branch:
            raise AgentIntegrationError(
                "The repository is not on the proposal's original branch, so the "
                "change cannot be applied right now."
            )
        if repository.head() != review.base_commit:
            raise AgentIntegrationError(
                "The repository has moved since the proposal was reviewed, so this "
                "proposal must be reviewed again before it can be applied."
            )
        if (
            repository.head() != review.agent_tip
            and repository.run_git("rev-parse", review.agent_branch) != review.agent_tip
        ):
            raise AgentIntegrationError(
                "The agent branch changed after the review, so this proposal must "
                "be reviewed again before it can be applied."
            )
        return repository.fast_forward(review.agent_branch)

    def apply_recorded_approval(self, review: object) -> str:
        """Apply a proposal whose recorded approval survived an interruption.

        The human decision was already recorded; this rebuilds the gate object
        and applies it under the same checks as a fresh apply. It refuses
        pending, rejected, already-applied, stale, or mismatched proposals.
        """
        if not isinstance(review, ChangeReview):
            raise WorkflowValidationError("Only a real review can be applied.")
        status = self._proposal_status(review.proposal_id)
        if status is None:
            raise AgentIntegrationError("This proposal is not recorded in the history.")
        if status == "PENDING":
            raise AgentIntegrationError(
                "This proposal has not been approved yet. Review the diff and "
                "approve it explicitly first."
            )
        if status == "REJECTED":
            raise AgentIntegrationError("This proposal was rejected. Nothing was merged.")
        identity = self._identity_blocker(review)
        if identity is not None:
            raise AgentIntegrationError(identity)
        repository = GitRepository(Path(review.repo_path))
        if (
            repository.current_branch() == review.base_branch
            and repository.head() == review.agent_tip
        ):
            raise AgentIntegrationError(
                "This proposal's change is already in the repository, so there "
                "is nothing left to apply."
            )
        return self.apply_agent_change(approve_change(review))

    def apply_blockers(self, review: object) -> tuple[str, ...]:
        """Return plain-language reasons why applying must wait or be refused."""
        if not isinstance(review, ChangeReview):
            raise WorkflowValidationError("Only a real review can be applied.")
        blockers: list[str] = []
        status = self._proposal_status(review.proposal_id)
        if status == "REJECTED":
            blockers.append("This proposal was rejected. Nothing was or will be merged.")
            return tuple(blockers)
        if status == "PENDING":
            blockers.append(
                "This proposal has not been approved yet. Review the diff and "
                "approve it explicitly first."
            )
        elif status is None:
            blockers.append("This proposal is not recorded in the history database.")
        else:
            identity = self._identity_blocker(review)
            if identity is not None:
                blockers.append(identity)
            repository = GitRepository(Path(review.repo_path))
            try:
                on_base = repository.current_branch() == review.base_branch
                head = repository.head()
                dirty = bool(repository.run_git("status", "--porcelain"))
                tip = repository.run_git("rev-parse", review.agent_branch)
            except AgentIntegrationError:
                blockers.append(
                    "The target repository could not be inspected, so nothing "
                    "was applied. Check the repository state in Git first."
                )
            else:
                if on_base and head == review.agent_tip:
                    blockers.append(
                        "This proposal's change is already in the repository, so "
                        "there is nothing left to apply."
                    )
                else:
                    if dirty:
                        blockers.append(
                            "The repository has uncommitted changes. Commit or "
                            "stash them before applying."
                        )
                    if not on_base:
                        blockers.append(
                            "The repository is not on the proposal's original "
                            "branch, so the change cannot be applied right now."
                        )
                    if head != review.base_commit:
                        blockers.append(
                            "The repository has moved since the proposal was "
                            "reviewed, so this proposal must be reviewed again "
                            "before it can be applied."
                        )
                    elif tip != review.agent_tip:
                        blockers.append(
                            "The agent branch changed after the review, so this "
                            "proposal must be reviewed again before it can be "
                            "applied."
                        )
        return tuple(blockers)

    def list_saved(self) -> tuple[Path, ...]:
        """Return saved workflow files in deterministic order."""
        if self._workflow_directory is None:
            return ()
        return tuple(
            sorted(self._workflow_directory.glob("*.json"), key=lambda item: item.name.casefold())
        )

    @staticmethod
    def load(path: Path) -> Workflow:
        """Load one validated workflow through the storage boundary."""
        return load_workflow(path)

    def unreadable_workflows(self) -> tuple[tuple[str, str], ...]:
        """Saved files that cannot be opened, with a plain reason each.

        Read-only. The My automations banner names the files the user has to
        fix instead of saying only that *some* file is broken; the reason is
        the validator's own sentence, with any absolute path removed.
        """
        if self._workflow_directory is None:
            return ()
        broken: list[tuple[str, str]] = []
        for path in self.list_saved():
            try:
                load_workflow(path)
            except (WorkflowValidationError, OSError) as error:
                broken.append((path.name, _unreadable_reason(error, path)))
        return tuple(broken)

    def workflow_name(self, workflow_id: str) -> str | None:
        """Human name for a saved workflow id, or None when not found.

        Read-only: used by the activity and home pages so rows can show the
        name the user saved instead of a technical id. An unreadable or
        missing file degrades to the id; it never raises or blocks the list.
        """
        if self._workflow_directory is None:
            return None
        candidate = self._workflow_directory / f"{workflow_id}.json"
        if not candidate.is_file():
            return None
        try:
            return load_workflow(candidate).name
        except (WorkflowValidationError, OSError):
            return None

    def history(self) -> tuple[WorkflowRun, ...]:
        """Return persisted executions, newest first."""
        if self._history is None:
            return ()
        return tuple(record.run for record in self._history.list_runs())

    def delete_run(self, run_id: str) -> None:
        """Delete one finished run and its step results from local history."""
        if self._history is None:
            raise StorageError("Run history is not available in this copy of Once.")
        run = next((item for item in self.history() if item.run_id == run_id), None)
        if run is None:
            raise StorageError("That run is no longer in your history.")
        if run.status is WorkflowStatus.RUNNING:
            raise StorageError(
                "That run is still in progress. Wait for it to finish, then delete it."
            )
        try:
            removed = self._history.delete_run(run_id)
        except sqlite3.Error as error:
            raise StorageError("Could not delete that run from your history.") from error
        if not removed:
            raise StorageError("That run is no longer in your history.")

    def clear_runs(self) -> int:
        """Delete every finished run; refuse while any run is in progress."""
        if self._history is None:
            raise StorageError("Run history is not available in this copy of Once.")
        if any(run.status is WorkflowStatus.RUNNING for run in self.history()):
            raise StorageError(
                "A run is still in progress. Wait for it to finish, then clear the history."
            )
        try:
            return self._history.clear_runs()
        except sqlite3.Error as error:
            raise StorageError("Could not clear your run history.") from error

    def delete_automation(self, workflow_id: str, *, delete_runs: bool = True) -> None:
        """Delete one saved automation and, when asked, all of its runs.

        Only files inside the configured Once workflow folder are removed; a
        name that resolves anywhere else is refused. Editor layout metadata is
        removed with the automation because it belongs to the same definition.
        """
        if self._workflow_directory is None:
            raise StorageError("Saved automations are not available in this copy of Once.")
        if workflow_id in {"", ".", ".."} or Path(workflow_id).name != workflow_id:
            raise StorageError("That automation name is not valid.")
        directory = self._workflow_directory.resolve()
        candidate = (self._workflow_directory / f"{workflow_id}.json").resolve()
        if not candidate.is_relative_to(directory):
            raise StorageError("That automation is not stored in the Once data folder.")
        if not candidate.is_file():
            raise StorageError("That automation is no longer saved.")
        if delete_runs and any(
            run.workflow_id == workflow_id and run.status is WorkflowStatus.RUNNING
            for run in self.history()
        ):
            raise StorageError(
                "This automation is still running. Wait for it to finish, then delete it."
            )
        try:
            candidate.unlink()
        except OSError as error:
            raise StorageError("Could not delete this saved automation.") from error
        try:
            if delete_runs and self._history is not None:
                self._history.delete_runs_for_workflow(workflow_id)
            if self._layout_connection is not None:
                delete_layout(self._layout_connection, workflow_id)
        except sqlite3.Error as error:
            raise StorageError(
                "The automation file was deleted, but its Once history could not be updated."
            ) from error

    def close(self) -> None:
        """Release controller-owned persistence resources."""
        if self._history is not None:
            self._history.close()
            self._history = None


def _unreadable_reason(error: Exception, path: Path) -> str:
    """A plain sentence for a file the user cannot open, without a full path."""
    cause = error.__cause__
    if isinstance(cause, json.JSONDecodeError):
        return "the file is not valid JSON."
    text = str(error).replace(str(path), path.name).strip()
    if not text.endswith("."):
        text = f"{text}."
    return text


class AgentFixProposer:
    """A bounded-loop proposer that requests an allowlisted coding-agent fix.

    The proposer writes the redacted verification evidence to an explicit
    directory and records the agent's diff as a pending human review. It never
    executes agent output and never merges anything.
    """

    def __init__(
        self,
        service: WorkflowService,
        repo_path: Path,
        argv: tuple[str, ...],
        timeout_seconds: float,
        evidence_directory: Path,
    ) -> None:
        self._service = service
        self._repo_path = repo_path
        self._argv = argv
        self._timeout_seconds = timeout_seconds
        self._evidence_directory = evidence_directory

    def propose(self, evidence: EvidenceBundle) -> None:
        """Send redacted evidence to the agent and file its diff for review."""
        evidence_directory = Path(self._evidence_directory)
        evidence_directory.mkdir(parents=True, exist_ok=True)
        json_path, _ = evidence.write(evidence_directory)
        self._service.request_agent_fix(
            self._repo_path, self._argv, self._timeout_seconds, json_path
        )
