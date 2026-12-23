"""Controller-level tests for desktop approval gating and persistence."""

from __future__ import annotations

import copy
import json
import pickle

import pytest

from controller.service import WorkflowService
from engine.desktop import (
    DesktopApproval,
    approve_desktop_workflow,
    is_desktop_approval,
)
from engine.errors import WorkflowValidationError
from engine.resolve.models import SafetyClass
from engine.workflow import (
    StepKind,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowStatus,
    WorkflowStep,
)
from storage.database import connect
from storage.history import ExecutionHistory
from tests.test_desktop_engine import FakeDesktopActions

WINDOW = {"title": "Once demo", "class_name": "DemoWindowClass"}
TYPE_TARGET = {
    "window": WINDOW,
    "element": {"class_name": "DemoEditClass", "control_type": "Edit"},
    "text": "hello once",
}


def make_service(tmp_path, actions) -> WorkflowService:
    return WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=actions,
        window_inspector=lambda target_json: ("title=demo",),
        ui_element_inspector=lambda target_json: ("automation_id=x",),
    )


def typed_workflow() -> Workflow:
    step = WorkflowStep(
        "type",
        "Type",
        StepKind.TYPE_TEXT,
        "Text entered.",
        target=json.dumps(TYPE_TARGET),
        safety=SafetyClass.REVERSIBLE,
    )
    return Workflow("desktop-flow", "Desktop flow", (step,))


class FakeSmartReplayProvider:
    def __init__(self) -> None:
        self.handled: list[str] = []
        self.runs: list[str] = []

    def handles(self, step: WorkflowStep) -> bool:
        self.handled.append(step.step_id)
        return step.descriptor is not None

    def run_step(self, step: WorkflowStep, cancel_check) -> StepResult:
        self.runs.append(step.step_id)
        return StepResult(step.step_id, StepStatus.SUCCEEDED, "Smart replay resolved the step.")


def test_smart_replay_setting_defaults_off_and_persists(tmp_path) -> None:
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)

    assert service.smart_replay_enabled is False
    assert service.set_smart_replay_enabled(True) is True
    assert service.smart_replay_enabled is True
    assert (tmp_path / "smart-replay.json").is_file()

    reloaded = make_service(tmp_path, FakeDesktopActions())
    reloaded.set_app_data_dir(tmp_path)
    assert reloaded.smart_replay_enabled is True

    assert reloaded.set_smart_replay_enabled(False) is False
    assert reloaded.smart_replay_enabled is False


def test_smart_replay_environment_override_remains_supported(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ONCE_SMART_REPLAY", "1")
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)

    assert service.smart_replay_enabled is True


def test_explicit_smart_replay_setting_wins_over_environment_override(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("ONCE_SMART_REPLAY", "1")
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)
    assert service.set_smart_replay_enabled(False) is False

    reloaded = make_service(tmp_path, FakeDesktopActions())
    reloaded.set_app_data_dir(tmp_path)

    assert reloaded.smart_replay_enabled is False


def test_smart_replay_write_failure_keeps_previous_state(tmp_path, monkeypatch) -> None:
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)

    monkeypatch.setattr(
        "pathlib.Path.replace",
        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("simulated settings write failure")),
    )

    with pytest.raises(OSError, match="settings write failure"):
        service.set_smart_replay_enabled(True)

    assert service.smart_replay_enabled is False


def test_smart_replay_malformed_settings_fail_closed(tmp_path) -> None:
    (tmp_path / "smart-replay.json").write_text("[]\n", encoding="utf-8")
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)

    assert service.smart_replay_enabled is False


def test_malformed_smart_replay_settings_ignore_environment_override(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ONCE_SMART_REPLAY", "1")
    (tmp_path / "smart-replay.json").write_text("[]\n", encoding="utf-8")
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)

    assert service.smart_replay_enabled is False


def test_desktop_run_routes_descriptor_steps_to_enabled_smart_replay(tmp_path) -> None:
    from engine.resolve import Clue, ClueKind, Surface
    from engine.workflow import StepDescriptor

    descriptor = StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(ClueKind.NAME, "Save", "element.name"),),
    )
    step = WorkflowStep(
        "type",
        "Type",
        StepKind.TYPE_TEXT,
        "Text entered.",
        target=json.dumps(TYPE_TARGET),
        descriptor=descriptor,
    )
    workflow = Workflow("desktop-flow", "Desktop flow", (step,))
    approval = approve_desktop_workflow(workflow)
    provider = FakeSmartReplayProvider()
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)
    service.set_smart_replay_enabled(True)
    service._smart_replay_provider = provider

    run = service.run_desktop_approved(approval)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert provider.handled == ["type"]
    assert provider.runs == ["type"]


def test_desktop_run_does_not_route_when_smart_replay_is_disabled(tmp_path) -> None:
    from engine.resolve import Clue, ClueKind, Surface
    from engine.workflow import StepDescriptor

    descriptor = StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(ClueKind.NAME, "Save", "element.name"),),
    )
    step = WorkflowStep(
        "type",
        "Type",
        StepKind.TYPE_TEXT,
        "Text entered.",
        target=json.dumps(TYPE_TARGET),
        descriptor=descriptor,
    )
    approval = approve_desktop_workflow(Workflow("desktop-flow", "Desktop flow", (step,)))
    provider = FakeSmartReplayProvider()
    service = make_service(tmp_path, FakeDesktopActions())
    service.set_app_data_dir(tmp_path)
    service._smart_replay_provider = provider

    service.run_desktop_approved(approval)

    assert provider.handled == []
    assert provider.runs == []


def test_mutating_desktop_workflow_cannot_run_as_an_ordinary_replay(tmp_path) -> None:
    """The default replay path must never execute desktop mutations."""
    service = make_service(tmp_path, FakeDesktopActions())
    preview = service.preview_replay(typed_workflow())
    assert preview.executable is False


class FakeBrowserProvider:
    """Records shutdown calls like the real isolated-Chrome provider would."""

    def __init__(self) -> None:
        self.shutdown_calls = 0
        self.launch_calls = 0

    def launch_browser(self, target_json: str):
        from engine.workflow import StepResult

        self.launch_calls += 1
        return StepResult(step_id="", status=StepStatus.SUCCEEDED, message="launched")

    def shutdown(self) -> None:
        self.shutdown_calls += 1


def make_browser_service(tmp_path, browser_actions) -> WorkflowService:
    return WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=FakeDesktopActions(),
        browser_actions=browser_actions,
        window_inspector=lambda target_json: ("title=demo",),
        ui_element_inspector=lambda target_json: ("automation_id=x",),
    )


def launch_workflow() -> Workflow:
    launch = WorkflowStep(
        "launch",
        "Launch",
        StepKind.LAUNCH_BROWSER,
        "An isolated browser is running.",
        target=json.dumps({"executable": "C:/Program Files/Google/Chrome/Application/chrome.exe"}),
        safety=SafetyClass.REVERSIBLE,
    )
    return Workflow("browser-launch", "Browser launch", (launch,))


def test_browser_is_closed_when_the_approved_run_finishes(tmp_path) -> None:
    browser = FakeBrowserProvider()
    service = make_browser_service(tmp_path, browser)
    approval = approve_desktop_workflow(launch_workflow())
    run = service.run_desktop_approved(approval)
    assert run.status.value == "SUCCEEDED"
    assert browser.launch_calls == 1
    assert browser.shutdown_calls == 1


def test_browser_is_closed_even_when_the_run_fails(tmp_path) -> None:
    browser = FakeBrowserProvider()

    class FailingBrowser(FakeBrowserProvider):
        def launch_browser(self, target_json: str):
            from engine.errors import ExecutionError

            raise ExecutionError("The browser could not be launched.")

    failing = FailingBrowser()
    service2 = make_browser_service(tmp_path, failing)
    approval = approve_desktop_workflow(launch_workflow())
    run = service2.run_desktop_approved(approval)
    assert run.status.value == "FAILED"
    assert failing.shutdown_calls == 1
    assert browser.launch_calls == 0  # the unused provider stayed untouched


def test_browser_is_closed_when_the_run_is_cancelled(tmp_path) -> None:
    browser = FakeBrowserProvider()
    service = make_browser_service(tmp_path, browser)
    approval = approve_desktop_workflow(launch_workflow())
    run = service.run_desktop_approved(
        approval,
        cancel_check=lambda: True,  # cancelled before the first step
    )
    assert run.status.value == "CANCELLED"
    assert browser.launch_calls == 0
    assert browser.shutdown_calls == 1


def test_launch_only_run_may_keep_the_browser_for_a_later_run(tmp_path) -> None:
    """The documented two-run pattern: launch run keeps the browser open."""
    browser = FakeBrowserProvider()
    service = make_browser_service(tmp_path, browser)
    approval = approve_desktop_workflow(launch_workflow())
    service.run_desktop_approved(approval, keep_browsers_after_run=True)
    assert browser.shutdown_calls == 0
    # the consuming run closes it when it finishes
    service.run_desktop_approved(approval, keep_browsers_after_run=False)
    assert browser.shutdown_calls == 1


def test_close_browser_sessions_is_a_safe_public_cleanup(tmp_path) -> None:
    from controller import service as service_module

    registered: list[object] = []
    original_register = service_module.atexit.register

    def recording_register(function):
        registered.append(function)

    service_module.atexit.register = recording_register
    try:
        service = make_service(tmp_path, FakeDesktopActions())
    finally:
        service_module.atexit.register = original_register
    assert len(registered) == 1
    # calling the exit hook is idempotent and safe with a provider without shutdown
    service.close_browser_sessions()
    service.close_browser_sessions()

    class NoShutdownProvider:
        pass

    bare = WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=FakeDesktopActions(),
        browser_actions=NoShutdownProvider(),
        window_inspector=lambda target_json: (),
        ui_element_inspector=lambda target_json: (),
    )
    bare.close_browser_sessions()  # no AttributeError


def test_desktop_preview_allows_for_the_desktop_policy(tmp_path) -> None:
    service = make_service(tmp_path, FakeDesktopActions())
    preview = service.preview_desktop_replay(typed_workflow())
    assert preview.executable is True


def test_run_desktop_approved_persists_a_succeeded_run(tmp_path) -> None:
    actions = FakeDesktopActions()
    service = make_service(tmp_path, actions)
    approval = approve_desktop_workflow(typed_workflow())
    assert is_desktop_approval(approval)
    run = service.run_desktop_approved(approval)
    assert run.status.value == "SUCCEEDED"
    assert run.results[0].status is StepStatus.SUCCEEDED
    assert ("TYPE_TEXT", json.dumps(TYPE_TARGET)) in actions.calls
    assert service.history()[0].workflow_id == "desktop-flow"


def test_a_smart_replay_failure_is_persisted_as_a_failed_run(tmp_path, monkeypatch) -> None:
    class ExplodingSmartReplay:
        def handles(self, step: WorkflowStep) -> bool:
            return True

        def run_step(self, step: WorkflowStep, cancel_check) -> StepResult:
            raise RuntimeError("provider exploded")

    monkeypatch.setenv("ONCE_SMART_REPLAY", "1")
    service = WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")),
        workflow_directory=tmp_path / "workflows",
        desktop_actions=FakeDesktopActions(),
        smart_replay_provider=ExplodingSmartReplay(),
    )
    approval = approve_desktop_workflow(typed_workflow())

    run = service.run_desktop_approved(approval)

    assert run.status is WorkflowStatus.FAILED
    assert run.results[0].status is StepStatus.FAILED
    assert "provider exploded" in run.results[0].message
    history = service.history()
    assert len(history) == 1
    assert history[0].workflow_id == "desktop-flow"
    assert history[0].status is WorkflowStatus.FAILED


def test_run_desktop_approved_refuses_unapproved_workflows(tmp_path) -> None:
    """A bare workflow (even valid) is not an approval; execution is refused."""
    service = make_service(tmp_path, FakeDesktopActions())
    with pytest.raises(WorkflowValidationError, match="desktop approval gate"):
        service.run_desktop_approved(typed_workflow())


def test_run_desktop_approved_refuses_a_forged_approval(tmp_path) -> None:
    """Only a real DesktopApproval passes the gate; fakes of the same shape do not."""

    class ForgedApproval:
        def __init__(self, workflow: Workflow) -> None:
            self.workflow = workflow
            self.approved_at = None

    service = make_service(tmp_path, FakeDesktopActions())
    forged = ForgedApproval(typed_workflow())
    assert not is_desktop_approval(forged)
    with pytest.raises(WorkflowValidationError, match="desktop approval gate"):
        service.run_desktop_approved(forged)


def test_run_desktop_approved_records_failures_in_history(tmp_path) -> None:
    actions = FakeDesktopActions(
        script={"TYPE_TEXT": (StepStatus.FAILED, "The element is disabled.", ())}
    )
    service = make_service(tmp_path, actions)
    approval = approve_desktop_workflow(typed_workflow())
    run = service.run_desktop_approved(approval)
    assert run.status.value == "FAILED"
    recorded = service.history()[0]
    assert recorded.workflow_id == "desktop-flow"


def test_desktop_approval_object_is_not_constructible_outside_the_gate(tmp_path) -> None:
    """Only approvals issued by the gate can reach desktop execution."""
    actions = FakeDesktopActions()
    service = make_service(tmp_path, actions)

    with pytest.raises(TypeError, match="approve_desktop_workflow"):
        DesktopApproval(typed_workflow(), None)  # type: ignore[arg-type]

    forged = object.__new__(DesktopApproval)
    object.__setattr__(forged, "workflow", typed_workflow())
    object.__setattr__(forged, "approved_at", None)
    assert not is_desktop_approval(forged)
    with pytest.raises(WorkflowValidationError, match="desktop approval gate"):
        service.run_desktop_approved(forged)

    issued = approve_desktop_workflow(typed_workflow())
    token_clone = object.__new__(DesktopApproval)
    object.__setattr__(token_clone, "workflow", issued.workflow)
    object.__setattr__(token_clone, "approved_at", issued.approved_at)
    object.__setattr__(token_clone, "_token", issued._token)
    assert not is_desktop_approval(token_clone)
    with pytest.raises(WorkflowValidationError, match="desktop approval gate"):
        service.run_desktop_approved(token_clone)

    class ForgedApprovalSubclass(DesktopApproval):
        def __init__(self) -> None:
            pass

        def _is_gate_issued(self) -> bool:
            return True

    subclassed = object.__new__(ForgedApprovalSubclass)
    object.__setattr__(subclassed, "workflow", typed_workflow())
    object.__setattr__(subclassed, "approved_at", None)
    with pytest.raises(WorkflowValidationError, match="desktop approval gate"):
        service.run_desktop_approved(subclassed)

    approval = approve_desktop_workflow(typed_workflow())
    assert is_desktop_approval(approval)
    object.__setattr__(approval, "workflow", typed_workflow())
    assert not is_desktop_approval(approval)
    with pytest.raises(WorkflowValidationError, match="desktop approval gate"):
        service.run_desktop_approved(approval)


def test_desktop_approval_rejects_workflow_subclasses() -> None:
    class DynamicWorkflow(Workflow):
        def __init__(self) -> None:
            object.__setattr__(self, "workflow_id", "dynamic")
            object.__setattr__(self, "name", "Dynamic workflow")
            object.__setattr__(self, "_steps_read", 0)
            object.__setattr__(
                self,
                "_safe_steps",
                (WorkflowStep("report", "Report", StepKind.REPORT, "Observed."),),
            )
            object.__setattr__(self, "_mutating_steps", typed_workflow().steps)

        @property
        def steps(self) -> tuple[WorkflowStep, ...]:
            reads = self._steps_read
            object.__setattr__(self, "_steps_read", reads + 1)
            return self._safe_steps if reads < 5 else self._mutating_steps

    with pytest.raises(WorkflowValidationError, match="built-in workflow"):
        approve_desktop_workflow(DynamicWorkflow(), allow_observations=True)


def test_desktop_approval_rejects_mutable_step_collections() -> None:
    workflow = Workflow(
        "mutable",
        "Mutable workflow",
        [WorkflowStep("report", "Report", StepKind.REPORT, "Observed.")],
    )

    with pytest.raises(WorkflowValidationError, match="built-in workflow"):
        approve_desktop_workflow(workflow, allow_observations=True)


def test_desktop_approval_cannot_be_copied_or_serialized() -> None:
    approval = approve_desktop_workflow(typed_workflow())

    with pytest.raises(TypeError, match="not transferable"):
        copy.copy(approval)
    with pytest.raises(TypeError, match="not transferable"):
        copy.deepcopy(approval)
    with pytest.raises(TypeError, match="not transferable"):
        pickle.dumps(approval)


def test_desktop_approval_detects_in_place_workflow_mutation(tmp_path) -> None:
    service = make_service(tmp_path, FakeDesktopActions())
    approval = approve_desktop_workflow(typed_workflow())
    replacement = Workflow(
        "replacement",
        "Replacement",
        (WorkflowStep("report", "Report", StepKind.REPORT, "Observed."),),
    )
    object.__setattr__(approval.workflow, "steps", replacement.steps)

    with pytest.raises(WorkflowValidationError, match="desktop approval gate"):
        service.run_desktop_approved(approval)


def test_run_desktop_approved_uses_the_validated_snapshot(tmp_path, monkeypatch) -> None:
    actions = FakeDesktopActions()
    service = make_service(tmp_path, actions)
    workflow = Workflow(
        "observation",
        "Observation",
        (WorkflowStep("report", "Report", StepKind.REPORT, "Observed."),),
    )
    approval = approve_desktop_workflow(workflow, allow_observations=True)

    def mutate_source(_approved_workflow: Workflow) -> None:
        object.__setattr__(workflow, "steps", typed_workflow().steps)

    monkeypatch.setattr(service, "approve_workflow_applications", mutate_source)
    run = service.run_desktop_approved(approval)

    assert run.results[0].step_id == "report"
    assert actions.calls == []


def test_desktop_smart_replay_step_waits_for_launched_window_when_no_wait_set() -> None:
    """Regression: Notepad opened after the first TYPE_TEXT lookup on 2026-12-23."""
    from dataclasses import replace

    from controller.service import desktop_smart_replay_step
    from engine.resolve import Clue, ClueKind, Surface
    from engine.workflow import StepDescriptor, WaitBudget, WaitCondition

    descriptor = StepDescriptor(
        surface=Surface.DESKTOP,
        clues=(Clue(ClueKind.NAME, "Doc", "element.name"),),
    )
    step = WorkflowStep(
        "type",
        "Type",
        StepKind.TYPE_TEXT,
        "Text entered.",
        target=json.dumps(TYPE_TARGET),
        descriptor=descriptor,
    )

    prepared = desktop_smart_replay_step(step)

    assert prepared.wait == WaitBudget(WaitCondition.ELEMENT_PRESENT, 5.0, 0.2)
    explicit = WaitBudget(WaitCondition.ELEMENT_ENABLED, 1.0, 0.5)
    assert desktop_smart_replay_step(replace(step, wait=explicit)).wait == explicit
    plain = WorkflowStep(
        "type", "Type", StepKind.TYPE_TEXT, "Text entered.", target=json.dumps(TYPE_TARGET)
    )
    assert desktop_smart_replay_step(plain) is plain


def test_approval_carries_confirmed_destructive_step_to_the_run(tmp_path) -> None:
    close = WorkflowStep(
        "close",
        "Close Notepad",
        StepKind.CLOSE_APPLICATION,
        "Close Notepad.",
        target=json.dumps({"executable": r"C:\Program Files\Example\app.exe"}),
        safety=SafetyClass.DESTRUCTIVE,
    )
    workflow = Workflow("close-flow", "Close flow", (close,))
    actions = FakeDesktopActions()
    service = make_service(tmp_path, actions)

    refused = service.run_desktop_approved(approve_desktop_workflow(workflow))
    assert refused.status is WorkflowStatus.FAILED
    assert actions.calls == []

    approval = approve_desktop_workflow(workflow, confirmed_destructive_steps=("close",))
    run = service.run_desktop_approved(approval)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert [kind for kind, _target in actions.calls] == ["CLOSE_APPLICATION"]
    assert "confirmed_by_user=true" in run.results[0].evidence
