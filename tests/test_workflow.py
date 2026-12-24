"""Tests for the deterministic workflow orchestration foundation."""

from __future__ import annotations

import json

import pytest

from engine.errors import WorkflowValidationError
from engine.replay import DESKTOP_INTERACTION_POLICY, ReplayExecutor
from engine.resolve.models import SafetyClass
from engine.workflow import (
    RETRY_DELAY_SECONDS,
    DesktopActions,
    PostconditionKind,
    StepKind,
    StepResult,
    StepStatus,
    Workflow,
    WorkflowRunner,
    WorkflowStatus,
    WorkflowStep,
)


def make_workflow(*kinds: StepKind) -> Workflow:
    return Workflow(
        workflow_id="test-workflow",
        name="Test workflow",
        steps=tuple(
            WorkflowStep(
                step_id=f"step-{index}",
                name=f"Step {index}",
                kind=kind,
                message=f"Message {index}",
            )
            for index, kind in enumerate(kinds)
        ),
    )


def test_workflow_runner_records_reported_steps_as_observations() -> None:
    run = WorkflowRunner().run(make_workflow(StepKind.REPORT, StepKind.REPORT), run_id="run-1")

    assert run.run_id == "run-1"
    assert run.status is WorkflowStatus.OBSERVATION_ONLY
    assert [result.status for result in run.results] == [
        StepStatus.OBSERVED,
        StepStatus.OBSERVED,
    ]


def test_workflow_rejects_more_than_the_bounded_step_limit() -> None:
    workflow = make_workflow(*([StepKind.REPORT] * 101))

    with pytest.raises(WorkflowValidationError, match="more than 100 steps"):
        WorkflowRunner.validate(workflow)


def test_workflow_rejects_overlong_step_names() -> None:
    workflow = Workflow(
        "long-name",
        "Valid name",
        (
            WorkflowStep(
                "step-1",
                "x" * 501,
                StepKind.REPORT,
                "Message",
            ),
        ),
    )

    with pytest.raises(WorkflowValidationError, match="text that is too long"):
        WorkflowRunner.validate(workflow)


def test_workflow_runner_reports_progress_for_completed_steps() -> None:
    progress = []

    WorkflowRunner().run(
        make_workflow(StepKind.REPORT, StepKind.REPORT),
        progress_callback=progress.append,
    )

    assert [result.step_id for result in progress] == ["step-0", "step-1"]
    assert all(result.status is StepStatus.OBSERVED for result in progress)


def test_workflow_runner_stops_after_controlled_failure() -> None:
    run = WorkflowRunner().run(
        make_workflow(StepKind.REPORT, StepKind.FAIL, StepKind.REPORT),
        run_id="run-2",
    )

    assert run.status is WorkflowStatus.FAILED
    assert [result.status for result in run.results] == [
        StepStatus.OBSERVED,
        StepStatus.FAILED,
        StepStatus.SKIPPED,
    ]
    assert "earlier step failed" in run.results[-1].message


def test_workflow_runner_cancels_before_remaining_steps() -> None:
    checks = iter((False, True))
    run = WorkflowRunner().run(
        make_workflow(StepKind.REPORT, StepKind.REPORT),
        cancel_check=lambda: next(checks),
        run_id="run-3",
    )

    assert run.status is WorkflowStatus.CANCELLED
    assert [result.status for result in run.results] == [
        StepStatus.OBSERVED,
        StepStatus.SKIPPED,
    ]


def test_workflow_runner_terminates_empty_workflow() -> None:
    run = WorkflowRunner().run(make_workflow(), run_id="run-4")

    assert run.status is WorkflowStatus.OBSERVATION_ONLY
    assert run.results == ()


def test_workflow_runner_verifies_file_within_authorized_root(tmp_path) -> None:
    target = tmp_path / "invoice.txt"
    target.write_bytes(b"invoice")
    workflow = Workflow(
        "inspect",
        "Inspect",
        (WorkflowStep("check", "Check file", StepKind.INSPECT_PATH, "File found", str(target)),),
    )

    run = WorkflowRunner().run(workflow, allowed_root=tmp_path)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert run.results[0].status is StepStatus.VERIFIED
    assert "size=7" in run.results[0].evidence


def test_workflow_runner_rejects_path_outside_authorized_root(tmp_path) -> None:
    target = tmp_path / "invoice.txt"
    target.write_bytes(b"invoice")
    workflow = Workflow(
        "inspect",
        "Inspect",
        (WorkflowStep("check", "Check file", StepKind.INSPECT_PATH, "File found", str(target)),),
    )

    run = WorkflowRunner().run(workflow, allowed_root=tmp_path / "other")

    assert run.status is WorkflowStatus.FAILED
    assert "authorized folder" in run.results[0].message


def test_workflow_runner_rejects_symlink_target(tmp_path) -> None:
    target = tmp_path / "real.txt"
    target.write_bytes(b"real")
    link = tmp_path / "link.txt"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("symbolic links are not available on this machine")
    workflow = Workflow(
        "inspect",
        "Inspect",
        (WorkflowStep("check", "Check file", StepKind.INSPECT_PATH, "Found", str(link)),),
    )

    run = WorkflowRunner().run(workflow, allowed_root=tmp_path)

    assert run.status is WorkflowStatus.FAILED
    assert "symbolic link" in run.results[0].message


def test_workflow_runner_retries_and_records_attempt_evidence() -> None:
    class EventuallySuccessfulRunner(WorkflowRunner):
        def __init__(self) -> None:
            super().__init__(sleep=lambda _seconds: None)
            self.calls = 0

        def _run_once(self, step, allowed_root):
            self.calls += 1
            if self.calls < 2:
                return super()._run_once(
                    WorkflowStep(step.step_id, step.name, StepKind.FAIL, "temporary"), allowed_root
                )
            return super()._run_once(step, allowed_root)

    workflow = Workflow(
        "retry",
        "Retry",
        (WorkflowStep("step", "Retrying", StepKind.REPORT, "done", max_attempts=2),),
    )

    run = EventuallySuccessfulRunner().run(workflow)

    assert run.status is WorkflowStatus.OBSERVATION_ONLY
    assert run.results[0].status is StepStatus.OBSERVED
    assert run.results[0].message.endswith("(attempt 2)")


def test_workflow_runner_fails_after_exhausting_retries() -> None:
    workflow = Workflow(
        "retry",
        "Retry",
        (WorkflowStep("step", "Always fails", StepKind.FAIL, "broken", max_attempts=2),),
    )

    run = WorkflowRunner().run(workflow)

    assert run.status is WorkflowStatus.FAILED
    assert "after 2 attempt(s)" in run.results[0].message
    assert any("attempt 1" in evidence for evidence in run.results[0].evidence)


def test_workflow_runner_checks_path_postcondition(tmp_path) -> None:
    target = tmp_path / "result.txt"
    target.write_bytes(b"result")
    workflow = Workflow(
        "postcondition",
        "Postcondition",
        (
            WorkflowStep(
                "step",
                "Check result",
                StepKind.REPORT,
                "Created",
                target=str(target),
                postcondition=PostconditionKind.PATH_EXISTS,
            ),
        ),
    )

    run = WorkflowRunner().run(workflow, allowed_root=tmp_path)

    # A postcondition verifies the observation; it does not turn it into work.
    assert run.status is WorkflowStatus.OBSERVATION_ONLY
    assert run.results[0].status is StepStatus.OBSERVED
    assert "size=6" in run.results[0].evidence


def test_workflow_runner_cancels_between_retry_attempts() -> None:
    checks = iter((False, True))
    workflow = Workflow(
        "retry-cancel",
        "Retry cancellation",
        (WorkflowStep("step", "Fail", StepKind.FAIL, "broken", max_attempts=3),),
    )

    run = WorkflowRunner().run(workflow, cancel_check=lambda: next(checks))

    assert run.status is WorkflowStatus.CANCELLED
    assert run.results[0].status is StepStatus.SKIPPED


def test_a_retry_waits_between_attempts() -> None:
    """A second attempt must give a slow window time to appear, not just repeat."""
    waits: list[float] = []

    class SlowFirstRunner(WorkflowRunner):
        def __init__(self) -> None:
            super().__init__(sleep=waits.append)
            self.calls = 0

        def _run_once(self, step, allowed_root):
            self.calls += 1
            if self.calls == 1:
                return super()._run_once(
                    WorkflowStep(step.step_id, step.name, StepKind.FAIL, "not yet"), allowed_root
                )
            return super()._run_once(step, allowed_root)

    workflow = Workflow(
        "retry-wait",
        "Retry wait",
        (WorkflowStep("s1", "Report", StepKind.REPORT, "done", max_attempts=2),),
    )

    run = SlowFirstRunner().run(workflow)

    assert run.results[0].status is StepStatus.OBSERVED
    assert waits == [RETRY_DELAY_SECONDS]


def test_missing_control_message_names_the_control_and_window() -> None:
    """The failure a user sees should say what was missing and where."""
    from integrations.windows_desktop import _element_label, _window_label

    label = _element_label({"name": "Save", "control_type": "Button"})
    assert label == "the 'Save' Button".replace("Button", "button")
    assert _element_label({"automation_id": "Close", "control_type": "Button"}) == (
        "the 'Close' button"
    )
    assert _element_label({}) is None
    assert _window_label({"title": "Notepad"}) == "Notepad"
    assert _window_label({}) is None


# ------------------------------------- smart-replay provider failures (#56)


class _RaisingSmartReplay:
    def __init__(self, error: Exception) -> None:
        self.error = error
        self.run_calls = 0

    def handles(self, step: WorkflowStep) -> bool:
        return True

    def run_step(self, step: WorkflowStep, cancel_check) -> None:
        self.run_calls += 1
        raise self.error


@pytest.mark.parametrize(
    "error",
    (
        OSError("boom"),
        RuntimeError("boom"),
        ValueError("boom"),
    ),
)
def test_smart_replay_errors_become_failed_step_results(error: Exception) -> None:
    provider = _RaisingSmartReplay(error)

    run = WorkflowRunner().run(
        make_workflow(StepKind.REPORT, StepKind.REPORT),
        smart_replay=provider,
    )

    assert run.status is WorkflowStatus.FAILED
    assert run.results[0].status is StepStatus.FAILED
    assert "boom" in run.results[0].message
    assert run.results[1].status is StepStatus.SKIPPED
    assert provider.run_calls == 1


class _RaisingHandlesSmartReplay:
    def handles(self, step: WorkflowStep) -> bool:
        raise ValueError("cannot decide")

    def run_step(self, step: WorkflowStep, cancel_check) -> None:
        raise AssertionError("run_step must not be called when handles() fails")


def test_smart_replay_handles_errors_do_not_escape() -> None:
    run = WorkflowRunner().run(
        make_workflow(StepKind.REPORT),
        smart_replay=_RaisingHandlesSmartReplay(),
    )

    assert run.status is WorkflowStatus.FAILED
    assert run.results[0].status is StepStatus.FAILED
    assert "cannot decide" in run.results[0].message


def test_smart_replay_error_after_cancellation_reports_cancelled() -> None:
    checks = iter((False, True))

    run = WorkflowRunner().run(
        make_workflow(StepKind.REPORT, StepKind.REPORT),
        smart_replay=_RaisingSmartReplay(OSError("boom")),
        cancel_check=lambda: next(checks, True),
    )

    assert run.status is WorkflowStatus.CANCELLED
    assert run.results[0].status is StepStatus.FAILED
    assert run.results[1].status is StepStatus.SKIPPED


@pytest.mark.parametrize("error", (OSError("boom"), RuntimeError("boom")))
def test_smart_replay_handles_operational_errors_do_not_escape(error: Exception) -> None:
    class RaisingHandles:
        def handles(self, step: WorkflowStep) -> bool:
            raise error

        def run_step(self, step: WorkflowStep, cancel_check) -> None:
            raise AssertionError("run_step must not be called when handles() fails")

    run = WorkflowRunner().run(
        make_workflow(StepKind.REPORT),
        smart_replay=RaisingHandles(),
    )

    assert run.status is WorkflowStatus.FAILED
    assert run.results[0].status is StepStatus.FAILED
    assert "boom" in run.results[0].message


def test_smart_replay_failure_exhausts_retries_without_succeeding() -> None:
    provider = _RaisingSmartReplay(RuntimeError("boom"))
    step = WorkflowStep(
        "step-1",
        "Step 1",
        StepKind.REPORT,
        "Message 1",
        max_attempts=2,
        safety=SafetyClass.READ_ONLY,
    )
    workflow = Workflow("test-workflow", "Test workflow", (step,))

    run = WorkflowRunner().run(workflow, smart_replay=provider)

    assert run.status is WorkflowStatus.FAILED
    assert run.results[0].status is StepStatus.FAILED
    assert provider.run_calls == 2


# ------------------------- deterministic safety enforcement (F1B)


class _RecordingDesktopActions(DesktopActions):
    """Fake deterministic provider that records every call it receives."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def click_element(self, target_json: str) -> StepResult:
        self.calls.append(("CLICK_UI_ELEMENT", target_json))
        return StepResult("", StepStatus.SUCCEEDED, "The element was clicked.")

    def wait_window(self, target_json: str, timeout_seconds: float) -> StepResult:
        self.calls.append(("WAIT_WINDOW", target_json))
        return StepResult("", StepStatus.SUCCEEDED, "The window appeared.")


_DELETE_TARGET = json.dumps(
    {
        "window": {"title": "Invoice"},
        "element": {
            "name": "Delete",
            "control_type": "Button",
            "automation_id": "deleteButton",
        },
        "interaction": "invoke",
    }
)


def _click_step(safety: SafetyClass | None, step_id: str = "click") -> WorkflowStep:
    return WorkflowStep(
        step_id,
        "Click Delete",
        StepKind.CLICK_UI_ELEMENT,
        "Click Delete.",
        target=_DELETE_TARGET,
        safety=safety,
    )


def test_a_destructive_deterministic_click_never_reaches_the_provider() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow(
        "w",
        "W",
        (
            _click_step(SafetyClass.DESTRUCTIVE),
            WorkflowStep("after", "After", StepKind.REPORT, "After.", safety=SafetyClass.READ_ONLY),
        ),
    )

    run = WorkflowRunner().run(workflow, desktop_actions=actions)

    assert run.status is WorkflowStatus.FAILED
    assert run.results[0].status is StepStatus.FAILED
    assert "delete or change data" in run.results[0].message
    assert run.results[1].status is StepStatus.SKIPPED
    assert actions.calls == []


def test_a_reversible_deterministic_click_reaches_the_provider() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow("w", "W", (_click_step(SafetyClass.REVERSIBLE),))

    run = WorkflowRunner().run(workflow, desktop_actions=actions)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert actions.calls == [("CLICK_UI_ELEMENT", _DELETE_TARGET)]


def test_a_read_only_wait_window_reaches_the_provider() -> None:
    actions = _RecordingDesktopActions()
    step = WorkflowStep(
        "wait",
        "Wait for window",
        StepKind.WAIT_WINDOW,
        "Wait.",
        target=json.dumps({"title": "Invoice"}),
        safety=SafetyClass.READ_ONLY,
    )
    workflow = Workflow("w", "W", (step,))

    run = WorkflowRunner().run(workflow, desktop_actions=actions)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert actions.calls == [("WAIT_WINDOW", json.dumps({"title": "Invoice"}))]


def test_a_read_only_label_on_a_click_fails_closed() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow("w", "W", (_click_step(SafetyClass.READ_ONLY),))

    run = WorkflowRunner().run(workflow, desktop_actions=actions)

    assert run.status is WorkflowStatus.FAILED
    assert actions.calls == []


def test_a_step_with_unknown_safety_fails_closed() -> None:
    actions = _RecordingDesktopActions()
    step = _click_step(SafetyClass.REVERSIBLE)
    object.__setattr__(step, "safety", None)
    workflow = Workflow("w", "W", (step,))

    run = WorkflowRunner().run(workflow, desktop_actions=actions)

    assert run.status is WorkflowStatus.FAILED
    assert actions.calls == []


def test_a_step_with_forged_safety_value_is_rejected_by_validation() -> None:
    step = _click_step(SafetyClass.REVERSIBLE)
    object.__setattr__(step, "safety", "WHATEVER")
    workflow = Workflow("w", "W", (step,))

    with pytest.raises(WorkflowValidationError):
        WorkflowRunner().run(workflow, desktop_actions=_RecordingDesktopActions())


class _DecliningSmartReplay:
    def handles(self, step: WorkflowStep) -> bool:
        return False

    def run_step(self, step: WorkflowStep, cancel_check) -> None:
        raise AssertionError("a declining provider must not be asked to run")


def test_switching_execution_paths_cannot_bypass_the_destructive_gate() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow("w", "W", (_click_step(SafetyClass.DESTRUCTIVE),))

    run = ReplayExecutor(DESKTOP_INTERACTION_POLICY).execute(
        workflow,
        allowed_root=None,
        desktop_actions=actions,
        smart_replay=_DecliningSmartReplay(),
    )

    assert run.status is WorkflowStatus.FAILED
    assert actions.calls == []


def test_cancellation_still_wins_over_a_destructive_step() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow("w", "W", (_click_step(SafetyClass.DESTRUCTIVE),))

    run = WorkflowRunner().run(
        workflow,
        desktop_actions=actions,
        cancel_check=lambda: True,
    )

    assert run.status is WorkflowStatus.CANCELLED
    assert actions.calls == []


def test_a_confirmed_destructive_deterministic_step_reaches_the_provider() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow("w", "W", (_click_step(SafetyClass.DESTRUCTIVE),))

    run = WorkflowRunner().run(
        workflow,
        desktop_actions=actions,
        confirmed_destructive_steps=frozenset({"click"}),
    )

    assert run.status is WorkflowStatus.SUCCEEDED
    assert actions.calls == [("CLICK_UI_ELEMENT", _DELETE_TARGET)]
    assert "confirmed_by_user=true" in run.results[0].evidence


def test_a_confirmation_for_another_step_does_not_release_a_destructive_step() -> None:
    actions = _RecordingDesktopActions()
    workflow = Workflow("w", "W", (_click_step(SafetyClass.DESTRUCTIVE),))

    run = WorkflowRunner().run(
        workflow,
        desktop_actions=actions,
        confirmed_destructive_steps=frozenset({"other"}),
    )

    assert run.status is WorkflowStatus.FAILED
    assert actions.calls == []


def test_approval_refuses_confirmations_that_do_not_match_destructive_steps() -> None:
    from engine.desktop import approve_desktop_workflow

    reversible = Workflow("w", "W", (_click_step(SafetyClass.REVERSIBLE, step_id="click"),))
    with pytest.raises(WorkflowValidationError, match="not marked"):
        approve_desktop_workflow(reversible, confirmed_destructive_steps=("click",))

    destructive = Workflow("w", "W", (_click_step(SafetyClass.DESTRUCTIVE, step_id="click"),))
    with pytest.raises(WorkflowValidationError, match="not part of this workflow"):
        approve_desktop_workflow(destructive, confirmed_destructive_steps=("missing",))


def test_desktop_pacing_pauses_between_performed_steps() -> None:
    waits: list[float] = []
    first = _click_step(SafetyClass.REVERSIBLE, step_id="one")
    second = _click_step(SafetyClass.REVERSIBLE, step_id="two")
    workflow = Workflow("w", "W", (first, second))
    actions = _RecordingDesktopActions()

    run = WorkflowRunner(sleep=waits.append).run(
        workflow,
        desktop_actions=actions,
        step_pacing_seconds=0.6,
    )

    assert run.status is WorkflowStatus.SUCCEEDED
    assert waits == [0.6]
