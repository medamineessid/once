"""State-machine layer: workflow, approval and QA gate transitions."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from controller.service import WorkflowService
from engine.desktop import (
    approve_desktop_workflow,
    is_desktop_approval,
    workflow_for_desktop_execution,
)
from engine.errors import WorkflowValidationError
from engine.workflow import (
    StepKind,
    StepStatus,
    Workflow,
    WorkflowRunner,
    WorkflowStatus,
    WorkflowStep,
)
from qa.evidence import build_evidence
from qa.models import (
    Counts,
    CoverageSummary,
    FailureClass,
    RealDesktopStatus,
    Status,
)
from qa.quality_gates import evaluate_profile_gate, evaluate_release_gate


def _report_workflow(*kinds: StepKind) -> Workflow:
    steps = tuple(
        WorkflowStep(
            f"step-{index}",
            f"Step {index}",
            kind,
            "Controlled failure." if kind is StepKind.FAIL else "Observation.",
        )
        for index, kind in enumerate(kinds)
    )
    return Workflow("state-machine", "State machine", steps)


@pytest.mark.parametrize(
    ("kinds", "final_status", "step_statuses"),
    [
        ((StepKind.REPORT,), WorkflowStatus.OBSERVATION_ONLY, ["OBSERVED"]),
        ((StepKind.FAIL,), WorkflowStatus.FAILED, ["FAILED"]),
        (
            (StepKind.REPORT, StepKind.FAIL, StepKind.REPORT),
            WorkflowStatus.FAILED,
            ["OBSERVED", "FAILED", "SKIPPED"],
        ),
        (
            (StepKind.REPORT, StepKind.REPORT),
            WorkflowStatus.OBSERVATION_ONLY,
            ["OBSERVED", "OBSERVED"],
        ),
    ],
)
def test_workflow_terminal_state_after_step_outcomes(
    kinds: tuple[StepKind, ...],
    final_status: WorkflowStatus,
    step_statuses: list[str],
) -> None:
    run = WorkflowRunner().run(_report_workflow(*kinds))

    assert run.status is final_status
    assert [result.status.value for result in run.results] == step_statuses


def test_cancellation_before_first_step_skips_every_step() -> None:
    run = WorkflowRunner().run(
        _report_workflow(StepKind.REPORT, StepKind.REPORT),
        cancel_check=lambda: True,
    )

    assert run.status is WorkflowStatus.CANCELLED
    assert [result.status for result in run.results] == [StepStatus.SKIPPED, StepStatus.SKIPPED]
    assert all("cancelled" in result.message for result in run.results)


def test_desktop_approval_lifecycle_from_refusal_to_verified_run(tmp_path: Path) -> None:
    target = tmp_path / "approved.txt"
    target.write_text("present", encoding="utf-8")
    workflow = Workflow(
        "approval-lifecycle",
        "Approval lifecycle",
        (
            WorkflowStep(
                "inspect",
                "Verify target",
                StepKind.VERIFY_PATH_EXISTS,
                "Target exists.",
                str(target),
            ),
        ),
    )
    service = WorkflowService()

    with pytest.raises(WorkflowValidationError, match="approval"):
        service.run_desktop_approved(object(), allowed_root=tmp_path)

    approval = approve_desktop_workflow(workflow)
    execution_copy = workflow_for_desktop_execution(approval)
    assert execution_copy == workflow
    assert execution_copy is not workflow
    assert is_desktop_approval(approval) is True

    run = service.run_desktop_approved(approval, allowed_root=tmp_path)

    assert run.status is WorkflowStatus.SUCCEEDED
    assert run.results[0].status is StepStatus.VERIFIED
    assert is_desktop_approval(approval) is True


def _evidence(
    *,
    profile: str,
    status: Status,
    exit_code: int | None = 0,
    passed: int = 10,
    coverage: CoverageSummary | None = None,
) -> dict[str, Any]:
    return build_evidence(
        run_id=f"{profile}-{status.value}",
        profile=profile,
        suite=profile,
        status=status,
        failure_class=(FailureClass.NONE if status is Status.PASSED else FailureClass.TEST),
        interrupted=False,
        timed_out=False,
        exit_code=exit_code,
        command=["python", "-m", "pytest"],
        started_at="2026-12-19T00:00:00+00:00",
        finished_at="2026-12-19T00:00:01+00:00",
        duration_seconds=1.0,
        environment={
            "os": "Windows",
            "git_sha": "a" * 40,
            "git_branch": "test-branch",
            "git_dirty": False,
            "dependencies": {},
            "real_desktop_opt_in": False,
        },
        counts=Counts(total=passed, passed=passed),
        coverage=coverage,
        failures=(),
        output_tail="",
        real_desktop_status=RealDesktopStatus.NOT_REQUESTED,
        real_desktop_opt_in=False,
        artifacts={},
        notes=(),
        git_sha_after="a" * 40,
        git_branch_after="test-branch",
        git_dirty_after=False,
    )


@pytest.mark.parametrize("status", list(Status))
def test_profile_gate_passes_only_the_passed_state(status: Status) -> None:
    evidence = _evidence(profile="fast", status=status)

    gate = evaluate_profile_gate(
        evidence, profile="fast", min_passed=1, current_git_sha=evidence["git_sha"]
    )

    assert gate.passed is (status is Status.PASSED)
    if status is not Status.PASSED:
        assert gate.status is not Status.PASSED


def test_release_gate_moves_between_unverified_and_passed_only_with_full_evidence() -> None:
    sha = "a" * 40
    baseline_coverage = CoverageSummary(
        total_percent=89.5,
        statements=4234,
        missing=440,
        packages={"engine": 90.2, "storage": 91.0, "controller": 87.0},
    )
    evidence_by_profile: dict[str, dict[str, Any] | None] = {
        "fast": _evidence(profile="fast", status=Status.PASSED, passed=1000),
        "integration": _evidence(profile="integration", status=Status.PASSED, passed=1000),
        "safety": _evidence(profile="safety", status=Status.PASSED, passed=1000),
        "extended": _evidence(
            profile="extended",
            status=Status.PASSED,
            passed=10000,
            coverage=baseline_coverage,
        ),
        "real-desktop": None,
    }

    initial = evaluate_release_gate(
        evidence_by_profile, current_git_sha=sha, current_git_dirty=False
    )
    assert initial.passed is False
    assert initial.status is Status.NOT_VERIFIED

    evidence_by_profile["real-desktop"] = build_evidence(
        run_id="real-desktop-passed",
        profile="real-desktop",
        suite="real-desktop",
        status=Status.PASSED,
        failure_class=FailureClass.NONE,
        interrupted=False,
        timed_out=False,
        exit_code=0,
        command=["python", "-m", "pytest"],
        started_at="2026-12-19T00:00:00+00:00",
        finished_at="2026-12-19T00:00:01+00:00",
        duration_seconds=1.0,
        environment={
            "os": "Windows",
            "git_sha": sha,
            "git_branch": "test-branch",
            "git_dirty": False,
            "dependencies": {},
            "real_desktop_opt_in": True,
        },
        counts=Counts(total=4, passed=4),
        coverage=None,
        failures=(),
        output_tail="",
        real_desktop_status=RealDesktopStatus.PASSED,
        real_desktop_opt_in=True,
        artifacts={},
        notes=(),
        git_sha_after=sha,
        git_branch_after="test-branch",
        git_dirty_after=False,
    )
    ready = evaluate_release_gate(evidence_by_profile, current_git_sha=sha, current_git_dirty=False)
    assert ready.passed is True
    assert ready.status is Status.PASSED

    evidence_by_profile["real-desktop"] = build_evidence(
        run_id="real-desktop-blocked",
        profile="real-desktop",
        suite="real-desktop",
        status=Status.BLOCKED,
        failure_class=FailureClass.UNAVAILABLE_CAPABILITY,
        interrupted=False,
        timed_out=False,
        exit_code=None,
        command=[],
        started_at="2026-12-19T00:00:00+00:00",
        finished_at="2026-12-19T00:00:00+00:00",
        duration_seconds=0.0,
        environment={
            "os": "Windows",
            "git_sha": sha,
            "git_dirty": False,
            "dependencies": {},
            "real_desktop_opt_in": False,
        },
        counts=Counts(),
        coverage=None,
        failures=(),
        output_tail="",
        real_desktop_status=RealDesktopStatus.BLOCKED,
        real_desktop_opt_in=False,
        artifacts={},
        notes=("blocked",),
    )
    blocked = evaluate_release_gate(
        evidence_by_profile, current_git_sha=sha, current_git_dirty=False
    )
    assert blocked.passed is False
    assert blocked.status is Status.NOT_VERIFIED
