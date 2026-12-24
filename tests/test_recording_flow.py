"""Connected local-first recording-to-proposal flow tests."""

from __future__ import annotations

import json

import pytest

from ai.approval import approve_proposal, preview_proposal
from ai.interview import InterviewSession
from ai.models import AnalysisRequest, ProviderDraft, ProviderQuestion
from ai.provider import FakeAnalysisProvider
from controller.recording import RecordingService
from controller.service import WorkflowService
from engine.errors import WorkflowValidationError
from engine.workflow import StepKind, StepResult, StepStatus, Workflow, WorkflowStep
from integrations.recorder import EventSink
from recorder.drafts import build_raw_draft
from recorder.models import RecordedEvent, RecordedEventKind
from storage.database import connect
from storage.history import ExecutionHistory


class FakeRecorder:
    def __init__(self, sink: EventSink) -> None:
        self._sink = sink

    def start(self) -> None:
        self._sink.append(RecordedEvent(1, 1, RecordedEventKind.MOUSE_CLICK, x=4, y=5))

    def stop(self) -> None:
        return None


def test_recording_to_approved_proposal(tmp_path) -> None:
    recordings = RecordingService(tmp_path / "recordings", recorder_factory=FakeRecorder)
    recordings.start("journey")
    recordings.stop()
    recording = recordings.load("journey")

    workflow = Workflow(
        "journey-workflow",
        "Journey workflow",
        (
            WorkflowStep(
                "summary",
                "Summary",
                StepKind.VERIFY_PATH_EXISTS,
                "Recorded result exists.",
                str(tmp_path / "result.txt"),
            ),
        ),
    )
    (tmp_path / "result.txt").write_text("done", encoding="utf-8")
    provider = FakeAnalysisProvider(
        (ProviderQuestion("What confirms success?"), ProviderDraft("Goal", workflow))
    )
    interview = InterviewSession(provider, AnalysisRequest(build_raw_draft(recording)))

    assert interview.start().question == "What confirms success?"
    proposal = interview.answer("The result is visible.").draft
    assert proposal is not None
    preview = preview_proposal(proposal)
    approved = approve_proposal(proposal)

    assert preview.goal == "Goal"
    assert preview.steps == (
        "summary: action=VERIFY_PATH_EXISTS "
        f"target={tmp_path / 'result.txt'} permission=ALLOWED "
        "expected=Recorded result exists. source=AI inference",
    )
    assert approved.workflow == workflow

    history = ExecutionHistory(connect(tmp_path / "history.db"))
    run = WorkflowService(history=history).run_approved(approved, allowed_root=tmp_path)

    assert run.status.value == "SUCCEEDED"
    assert history.list_runs()[0].run.workflow_id == "journey-workflow"


def test_unapproved_proposal_cannot_be_saved_or_executed(tmp_path) -> None:
    service = WorkflowService(workflow_directory=tmp_path / "workflows")
    workflow = Workflow(
        "unapproved",
        "Unapproved",
        (WorkflowStep("step", "Step", StepKind.REPORT, "Not approved"),),
    )

    with pytest.raises(WorkflowValidationError, match="explicitly approved"):
        service.save_approved(workflow)  # type: ignore[arg-type]
    with pytest.raises(WorkflowValidationError, match="explicitly approved"):
        service.run_approved(workflow)  # type: ignore[arg-type]


class FakeLaunchCloseDesktopActions:
    """Minimal desktop provider fake: records launch/close targets only."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def launch_application(self, target_json: str) -> StepResult:
        self.calls.append(("LAUNCH_APPLICATION", target_json))
        return StepResult("", StepStatus.SUCCEEDED, "The application was launched.")

    def close_application(self, target_json: str) -> StepResult:
        self.calls.append(("CLOSE_APPLICATION", target_json))
        return StepResult("", StepStatus.SUCCEEDED, "The application windows were closed.")


class WindowRecordingStub:
    """Recorder fake: emits application open then close observations."""

    EXECUTABLE = r"C:\Program Files\Example\app.exe"

    def __init__(self, sink: EventSink) -> None:
        self._sink = sink

    def start(self) -> None:
        self._sink.append(
            RecordedEvent(
                1,
                10,
                RecordedEventKind.WINDOW_OPEN,
                process_name="app.exe",
                window_title="Example App",
                executable_path=self.EXECUTABLE,
            )
        )
        self._sink.append(
            RecordedEvent(
                2,
                20,
                RecordedEventKind.WINDOW_CLOSE,
                process_name="app.exe",
                window_title="Example App",
                executable_path=self.EXECUTABLE,
            )
        )

    def stop(self) -> None:
        return None


def test_recorded_vscode_close_without_save_stops_the_replay(tmp_path) -> None:
    """Record -> draft -> launch/close steps -> approval -> deterministic replay.

    The recording contains no save, so the close step is DESTRUCTIVE
    (PILOT_PLAN section 5.5): workflow approval alone must not run it. The
    launch still replays; the close stops before the provider is called.
    (This previously expected both steps to succeed, which encoded the
    pre-P0-08 behaviour the safety gate now refuses.)
    """
    from ai.provider import deterministic_recording_provider
    from engine.desktop import approve_desktop_workflow
    from engine.resolve.models import SafetyClass
    from engine.workflow import StepStatus

    service = RecordingService(tmp_path / "recordings", recorder_factory=WindowRecordingStub)
    service.start("vscode-demo")
    recording = service.stop()

    proposal = deterministic_recording_provider().analyze(
        AnalysisRequest(build_raw_draft(recording))
    )
    assert [step.kind for step in proposal.workflow.steps] == [
        StepKind.LAUNCH_APPLICATION,
        StepKind.CLOSE_APPLICATION,
    ]
    assert [step.safety for step in proposal.workflow.steps] == [
        SafetyClass.REVERSIBLE,
        SafetyClass.DESTRUCTIVE,
    ]

    approval = approve_desktop_workflow(proposal.workflow)
    desktop = FakeLaunchCloseDesktopActions()
    app = WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")), desktop_actions=desktop
    )
    run = app.run_desktop_approved(approval, cancel_check=lambda: False)

    assert run.status.value == "FAILED"
    assert [(kind, target) for kind, target in desktop.calls] == [
        ("LAUNCH_APPLICATION", json.dumps({"executable": WindowRecordingStub.EXECUTABLE})),
    ]
    assert [result.status for result in run.results] == [StepStatus.SUCCEEDED, StepStatus.FAILED]
    assert "delete or change data" in run.results[1].message


def test_recorded_close_runs_when_the_person_confirms_that_step(tmp_path) -> None:
    from ai.provider import deterministic_recording_provider
    from engine.desktop import approve_desktop_workflow
    from engine.resolve.models import SafetyClass

    service = RecordingService(tmp_path / "recordings", recorder_factory=WindowRecordingStub)
    service.start("vscode-demo")
    recording = service.stop()

    proposal = deterministic_recording_provider().analyze(
        AnalysisRequest(build_raw_draft(recording))
    )
    close = next(
        step for step in proposal.workflow.steps if step.kind is StepKind.CLOSE_APPLICATION
    )
    assert close.safety is SafetyClass.DESTRUCTIVE
    approval = approve_desktop_workflow(
        proposal.workflow, confirmed_destructive_steps=(close.step_id,)
    )
    desktop = FakeLaunchCloseDesktopActions()
    app = WorkflowService(
        history=ExecutionHistory(connect(tmp_path / "history.db")), desktop_actions=desktop
    )

    run = app.run_desktop_approved(approval, cancel_check=lambda: False)

    assert run.status.value == "SUCCEEDED"
    assert [kind for kind, _target in desktop.calls] == [
        "LAUNCH_APPLICATION",
        "CLOSE_APPLICATION",
    ]
    assert "confirmed_by_user=true" in run.results[1].evidence
