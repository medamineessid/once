"""Resilience layer: bounded failures, fault injection and recovery paths."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from engine.acceptance import AcceptanceCase
from engine.verifier import AcceptanceVerifier, AllowlistedCommand
from engine.workflow import StepKind, Workflow, WorkflowRunner, WorkflowStatus, WorkflowStep
from qa.environment import REAL_DESKTOP_ENV
from qa.models import FailureClass, Status
from qa.profiles import SuiteSpec
from qa.quality_gates import evaluate_profile_gate
from qa.runner import run_suite

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _environment() -> dict[str, Any]:
    return {
        "captured_at": "2026-12-19T00:00:00+00:00",
        "os": "Windows",
        "os_release": "test",
        "os_version": "test",
        "platform": "test-platform",
        "architecture": "AMD64",
        "python_version": "3.12.5",
        "python_version_info": [3, 12, 5],
        "python_implementation": "CPython",
        "python_executable": sys.executable,
        "git_sha": "a" * 40,
        "git_branch": "test-branch",
        "git_dirty": False,
        "dependencies": {},
        "qt_qpa_platform": "offscreen",
        "real_desktop_opt_in": False,
    }


def _unchanged_git() -> dict[str, object]:
    return {"git_sha": "a" * 40, "git_branch": "test-branch", "git_dirty": False}


def _spec(tmp_path: Path) -> SuiteSpec:
    test_file = tmp_path / "tests" / "test_probe.py"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text("def test_never_runs():\n    assert False\n", encoding="utf-8")
    return SuiteSpec(
        name="resilience",
        pytest_args=(str(test_file),),
        description="fault-injection probe",
    )


def test_runner_start_failure_is_blocked_with_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse_to_start(*args: object, **kwargs: object) -> object:
        raise OSError("interpreter unavailable")

    monkeypatch.setattr("qa.runner.subprocess.run", refuse_to_start)
    result = run_suite(
        _spec(tmp_path),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_environment(),
        git_state_probe=_unchanged_git,
    )

    evidence = result.evidence
    assert evidence["status"] == Status.BLOCKED.value
    assert evidence["failure_class"] == FailureClass.ENVIRONMENT.value
    assert evidence["exit_code"] is None
    assert evidence["counts"]["passed"] == 0
    assert any("interpreter unavailable" in note for note in evidence["notes"])
    assert result.evidence_path.is_file()
    assert evaluate_profile_gate(evidence, profile="resilience", min_passed=1).passed is False


def test_runner_clean_exit_without_junit_never_reports_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(*args: object, **kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("qa.runner.subprocess.run", fake_run)
    result = run_suite(
        _spec(tmp_path),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_environment(),
        git_state_probe=_unchanged_git,
    )

    evidence = result.evidence
    assert evidence["status"] == Status.FAILED.value
    assert evidence["failure_class"] == FailureClass.INFRASTRUCTURE.value
    assert evidence["exit_code"] == 0
    assert evidence["counts"]["passed"] == 0
    assert any("No JUnit report" in note for note in evidence["notes"])
    assert result.junit_path is None
    assert evaluate_profile_gate(evidence, profile="resilience", min_passed=1).passed is False


def test_real_desktop_ambient_opt_in_does_not_make_a_normal_run_pass_desktop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(REAL_DESKTOP_ENV, "1")
    test_file = tmp_path / "tests" / "test_probe.py"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(
        "import os\n\n"
        "def test_no_desktop_flags():\n"
        "    assert 'ONCE_REAL_DESKTOP' not in os.environ\n",
        encoding="utf-8",
    )
    spec = SuiteSpec(
        name="resilience-normal",
        pytest_args=(str(test_file),),
        description="normal profile with ambient opt-in",
    )
    result = run_suite(
        spec,
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_environment(),
        git_state_probe=_unchanged_git,
    )

    assert result.evidence["status"] == Status.PASSED.value
    assert result.evidence["real_desktop_opt_in"] is False
    assert result.evidence["real_desktop_status"] == "NOT_REQUESTED"


def _acceptance_case(directory: Path, mode: str) -> AcceptanceCase:
    input_file = directory / f"{mode}.txt"
    input_file.write_text(mode, encoding="utf-8")
    return AcceptanceCase.from_dict(
        {
            "case_id": mode,
            "input_file": str(input_file),
            "expected": {"status": {"value": "ok", "mode": "exact", "required": True}},
        }
    )


def test_verifier_contains_crash_malformed_output_and_timeout(tmp_path: Path) -> None:
    script = tmp_path / "faulty_extractor.py"
    script.write_text(
        "import json, pathlib, sys, time\n"
        "mode = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')\n"
        "if mode == 'crash':\n"
        "    raise SystemExit(7)\n"
        "if mode == 'timeout':\n"
        "    time.sleep(5)\n"
        "if mode == 'malformed':\n"
        "    print('{not-json')\n"
        "else:\n"
        "    print(json.dumps({'status': 'ok'}))\n",
        encoding="utf-8",
    )
    command = AllowlistedCommand((sys.executable, str(script), "{input}"), timeout_seconds=1.0)
    cases = tuple(_acceptance_case(tmp_path, mode) for mode in ("crash", "malformed", "timeout"))

    bundle = AcceptanceVerifier(command).verify(cases)

    assert bundle.passed is False
    statuses = {case.case_id: case.fields[0].status for case in bundle.cases}
    assert statuses == {
        "crash": "command_failed",
        "malformed": "malformed_json",
        "timeout": "timeout",
    }
    assert all(case.passed is False for case in bundle.cases)
    payload = json.dumps(bundle.to_dict(), sort_keys=True)
    assert "status" in payload


def test_workflow_retry_waits_between_attempts_without_unbounded_loop() -> None:
    waits: list[float] = []
    workflow = Workflow(
        "retry",
        "Retry",
        (WorkflowStep("step", "Always fails", StepKind.FAIL, "broken", max_attempts=2),),
    )

    run = WorkflowRunner(sleep=waits.append).run(workflow)

    assert run.status is WorkflowStatus.FAILED
    assert waits == [0.4]
    assert run.results[0].status.value == "FAILED"
    assert "after 2 attempt(s)" in run.results[0].message
    assert any("attempt 1" in item for item in run.results[0].evidence)


def test_workflow_cancellation_before_next_step_skips_remaining_work() -> None:
    checks = iter((False, True))
    workflow = Workflow(
        "cancel",
        "Cancel between steps",
        (
            WorkflowStep("first", "First", StepKind.REPORT, "first"),
            WorkflowStep("second", "Second", StepKind.REPORT, "second"),
        ),
    )

    run = WorkflowRunner().run(workflow, cancel_check=lambda: next(checks))

    assert run.status is WorkflowStatus.CANCELLED
    assert [result.status.value for result in run.results] == ["OBSERVED", "SKIPPED"]
