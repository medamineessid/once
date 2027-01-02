"""Opt-in acceptance test for saved-workflow smart replay on a real desktop."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from controller.service import WorkflowService
from engine.desktop import approve_desktop_workflow
from engine.resolve import Candidate, ClueKind, ResolutionDecision, SafetyClass
from engine.workflow import (
    ExpectedKind,
    ExpectedOutcome,
    StepKind,
    StepStatus,
    Workflow,
    WorkflowStatus,
    WorkflowStep,
)
from integrations.uia_adapter import PywinautoSurface, UiaTargetAdapter, descriptor_from_element
from storage.database import connect
from storage.history import ExecutionHistory

TITLE = "Once Smart Replay Acceptance"
TARGET_NAME = "Complete harmless test action"
CHILD_MODULE = "tests.scenarios.real_desktop_surface"


@pytest.mark.windows_only
@pytest.mark.skipif(
    os.environ.get("ONCE_REAL_DESKTOP") != "1",
    reason="set ONCE_REAL_DESKTOP=1 to run the interactive smart-replay acceptance test",
)
def test_saved_approved_workflow_resolves_after_the_target_moves(tmp_path: Path) -> None:
    """Run a local test window twice after moving its target control.

    This test creates only a temporary workflow, database, and its own test
    window. It does not launch or type into another application or save a file
    through the desktop.
    """
    repo_root = Path(__file__).resolve().parents[1]
    ready_file = tmp_path / "ready"
    command_file = tmp_path / "command"
    helper_log_path = tmp_path / "helper.log"
    helper_log = helper_log_path.open("w", encoding="utf-8")
    child_env = os.environ.copy()
    child_env.pop("QT_QPA_PLATFORM", None)
    child = subprocess.Popen(
        [
            sys.executable,
            "-m",
            CHILD_MODULE,
            "--title",
            TITLE,
            "--ready-file",
            str(ready_file),
            "--command-file",
            str(command_file),
        ],
        cwd=repo_root,
        env=child_env,
        stdin=subprocess.DEVNULL,
        stdout=helper_log,
        stderr=subprocess.STDOUT,
        shell=False,
    )
    service: WorkflowService | None = None
    history: ExecutionHistory | None = None
    try:
        deadline = time.monotonic() + 20
        while not ready_file.is_file() and time.monotonic() < deadline:
            if child.poll() is not None:
                pytest.fail(
                    f"The controlled test window exited during startup. "
                    f"Details: {helper_log_path.read_text(encoding='utf-8')}"
                )
            time.sleep(0.1)
        assert ready_file.is_file(), (
            "The controlled test window did not become ready. "
            f"Details: {helper_log_path.read_text(encoding='utf-8')}"
        )

        # The venv python.exe is a launcher: Popen.pid is the launcher and the Qt
        # window belongs to a grandchild, so a process_id target cannot match.
        # `class_name` is matched against the native UIA window class, not the
        # Python QWidget subclass name `ReplaySurface`, so target by title
        # instead: the helper sets both the window title and the accessible name
        # to TITLE, and `window_matches` compares `info.name` against `title`.
        target = json.dumps(
            {
                "window": {"title": TITLE},
                "element": {"name": TARGET_NAME, "control_type": "Button"},
            }
        )
        surface = PywinautoSurface(target)
        adapter = UiaTargetAdapter(surface, target)
        probe = WorkflowStep(
            "target",
            "Complete harmless test action",
            StepKind.CLICK_UI_ELEMENT,
            "Complete the controlled desktop test.",
            target=target,
        )

        def target_candidate() -> Candidate | None:
            return next(
                (
                    candidate
                    for candidate in adapter.candidates(probe)
                    if any(
                        clue.kind is ClueKind.NAME and clue.value == TARGET_NAME
                        for clue in candidate.clues
                    )
                ),
                None,
            )

        deadline = time.monotonic() + 15
        original = None
        target_element: object | None = None
        while time.monotonic() < deadline:
            original = target_candidate()
            if original is not None:
                target_element = next(
                    (
                        element
                        for element in surface.descendants(surface.window())
                        if getattr(surface.info(element), "name", None) == TARGET_NAME
                    ),
                    None,
                )
                if target_element is not None:
                    break
            time.sleep(0.1)
        assert original is not None and original.position is not None
        assert target_element is not None
        descriptor = descriptor_from_element(
            surface.info(target_element),
            position=original.position,
        )
        assert descriptor is not None

        command_file.write_text("reorder", encoding="utf-8")
        deadline = time.monotonic() + 10
        moved = None
        while time.monotonic() < deadline:
            moved = target_candidate()
            if moved is not None and moved.position != original.position:
                break
            time.sleep(0.1)
        assert moved is not None
        assert moved.position != original.position, "The helper window did not move the target."

        step = WorkflowStep(
            "target",
            "Complete harmless test action",
            StepKind.CLICK_UI_ELEMENT,
            "Complete the controlled desktop test.",
            target=target,
            descriptor=descriptor,
            expected=ExpectedOutcome(ExpectedKind.WINDOW_TITLE, "completed"),
            safety=SafetyClass.REVERSIBLE,
        )
        workflow = Workflow("smart-replay-desktop-acceptance", "Smart replay acceptance", (step,))
        data_dir = tmp_path / "appdata"
        workflow_dir = data_dir / "workflows"
        workflow_dir.mkdir(parents=True)
        history = ExecutionHistory(connect(data_dir / "once.db"))
        service = WorkflowService(
            history=history,
            workflow_directory=workflow_dir,
            app_data_dir=data_dir,
            kill_switch=_NoopKillSwitch(),
        )
        assert service.set_smart_replay_enabled(True) is True
        workflow_path = service.save(workflow)
        saved_workflow = service.load(workflow_path)
        assert saved_workflow.steps[0].descriptor == descriptor
        approval = approve_desktop_workflow(saved_workflow)

        first_run = service.run_desktop_approved(approval)
        second_run = service.run_desktop_approved(approval)

        assert first_run.status is WorkflowStatus.SUCCEEDED
        assert second_run.status is WorkflowStatus.SUCCEEDED
        for run in (first_run, second_run):
            result = run.results[0]
            assert result.status is StepStatus.SUCCEEDED, result.message
            assert result.resolution is not None
            assert result.resolution.decision == ResolutionDecision.RESOLVED
        recorded = {run.run_id: run for run in service.history()}
        assert set(recorded) == {first_run.run_id, second_run.run_id}
        assert all(run.workflow_id == workflow.workflow_id for run in recorded.values())
        assert recorded[first_run.run_id].status is WorkflowStatus.SUCCEEDED
        assert recorded[second_run.run_id].status is WorkflowStatus.SUCCEEDED
    finally:
        if history is not None:
            history.close()
        if child.poll() is None:
            command_file.write_text("stop", encoding="utf-8")
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=5)
        helper_log.close()


class _NoopKillSwitch:
    triggered = False

    def start(self) -> None:
        return None

    def stop(self) -> None:
        return None
