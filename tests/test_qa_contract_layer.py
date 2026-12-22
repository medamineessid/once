"""Contract layer: stable schemas and interfaces the QA framework depends on."""

from __future__ import annotations

from pathlib import Path

import pytest

from engine.errors import WorkflowValidationError
from engine.workflow import StepKind, Workflow, WorkflowRunner, WorkflowStep
from qa.evidence import build_evidence, parse_junit
from qa.models import (
    SCHEMA_VERSION,
    Counts,
    FailureClass,
    RealDesktopStatus,
    Status,
    evidence_from_dict,
)
from qa.profiles import (
    FAQ_LAYER_TESTS,
    PROFILES,
    REAL_DESKTOP_TESTS,
    get_profile,
)
from qa.runner import build_pytest_command
from storage.workflows import SCHEMA_VERSION as WORKFLOW_SCHEMA_VERSION
from storage.workflows import workflow_from_dict, workflow_to_dict

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _workflow() -> Workflow:
    return Workflow(
        "contract",
        "Contract workflow",
        (WorkflowStep("step", "Report", StepKind.REPORT, "Nothing changed."),),
    )


def _sample_evidence() -> dict[str, object]:
    environment = {
        "os": "Windows",
        "python_version": "3.12.5",
        "python_version_info": [3, 12, 5],
        "git_sha": "a" * 40,
        "git_branch": "test",
        "git_dirty": False,
        "dependencies": {},
        "real_desktop_opt_in": False,
    }
    return build_evidence(
        run_id="contract-run",
        profile="fast",
        suite="fast",
        status=Status.PASSED,
        failure_class=FailureClass.NONE,
        interrupted=False,
        timed_out=False,
        exit_code=0,
        command=["python", "-m", "pytest"],
        started_at="2026-12-19T00:00:00+00:00",
        finished_at="2026-12-19T00:00:01+00:00",
        duration_seconds=1.0,
        environment=environment,
        counts=Counts(total=2, passed=2),
        coverage=None,
        failures=(),
        output_tail="",
        real_desktop_status=RealDesktopStatus.NOT_REQUESTED,
        real_desktop_opt_in=False,
        artifacts={},
        notes=(),
        git_sha_after="a" * 40,
        git_branch_after="test",
        git_dirty_after=False,
    )


def test_workflow_json_contract_round_trips_and_rejects_unknown_content() -> None:
    workflow = _workflow()
    payload = workflow_to_dict(workflow)

    assert set(payload) == {"schema_version", "workflow_id", "name", "steps"}
    assert payload["schema_version"] == WORKFLOW_SCHEMA_VERSION
    assert workflow_from_dict(payload) == workflow

    steps = payload["steps"]
    assert isinstance(steps, list)
    first_step = dict(steps[0])
    invalid_payloads = [
        {**payload, "extra": "not allowed"},
        {**payload, "schema_version": WORKFLOW_SCHEMA_VERSION + 1},
        {**payload, "steps": [{**first_step, "script": "exec(1)"}]},
        {**payload, "steps": [{**first_step, "kind": "EXECUTE_SHELL"}]},
        {**payload, "steps": [{**first_step, "message": 123}]},
    ]
    for invalid in invalid_payloads:
        with pytest.raises(WorkflowValidationError):
            workflow_from_dict(invalid)


def test_workflow_validator_rejects_duplicate_ids_and_excess_steps() -> None:
    duplicate = Workflow(
        "duplicate",
        "Duplicate steps",
        (
            WorkflowStep("same", "One", StepKind.REPORT, "one"),
            WorkflowStep("same", "Two", StepKind.REPORT, "two"),
        ),
    )
    with pytest.raises(WorkflowValidationError, match="duplicated"):
        WorkflowRunner.validate(duplicate)

    too_many = Workflow(
        "large",
        "Too many steps",
        tuple(
            WorkflowStep(f"step-{index}", "Report", StepKind.REPORT, "note") for index in range(101)
        ),
    )
    with pytest.raises(WorkflowValidationError, match="more than 100"):
        WorkflowRunner.validate(too_many)


def test_profile_contract_is_consistent_and_paths_exist() -> None:
    assert set(PROFILES) == {
        "fast",
        "integration",
        "safety",
        "extended",
        "real-desktop",
        "release",
    }
    for name, spec in PROFILES.items():
        assert spec.name == name
        assert spec.description
        if name in {"real-desktop", "release"}:
            assert spec.requires_real_desktop
        else:
            assert not spec.requires_real_desktop
        assert spec.is_aggregate == (name == "release")
        if spec.is_aggregate:
            continue
        for argument in spec.pytest_args:
            if argument.startswith("-"):
                continue
            path_part = argument.split("::", 1)[0]
            if path_part in REAL_DESKTOP_TESTS:
                continue
            assert (PROJECT_ROOT / path_part).exists(), (name, argument)
        if name == "extended":
            args = spec.pytest_args
            for node_id in REAL_DESKTOP_TESTS:
                index = args.index(node_id)
                assert args[index - 1] == "--deselect"

    for layer_test in FAQ_LAYER_TESTS:
        assert (PROJECT_ROOT / layer_test).exists(), layer_test


def test_pytest_command_contract_records_exact_outputs() -> None:
    fast_command = build_pytest_command(
        get_profile("fast"),
        junit_path=Path("junit.xml"),
        coverage_path=None,
    )
    assert fast_command[:4] == [fast_command[0], "-m", "pytest", "-q"]
    assert "--junitxml=junit.xml" in fast_command
    assert not any(part.startswith("--cov") for part in fast_command)

    extended_command = build_pytest_command(
        get_profile("extended"),
        junit_path=Path("junit.xml"),
        coverage_path=Path("coverage.json"),
    )
    assert "--cov=engine" in extended_command
    assert "--cov=storage" in extended_command
    assert "--cov=controller" in extended_command
    assert "--cov-report=json:coverage.json" in extended_command
    for node_id in REAL_DESKTOP_TESTS:
        index = extended_command.index(node_id)
        assert extended_command[index - 1] == "--deselect"


def test_evidence_contract_round_trips_and_rejects_malformed_records() -> None:
    evidence = _sample_evidence()
    assert evidence["schema_version"] == SCHEMA_VERSION
    assert set(evidence) >= {
        "run_id",
        "profile",
        "suite",
        "status",
        "failure_class",
        "command",
        "git_sha",
        "git_branch",
        "git_dirty",
        "environment",
        "counts",
        "coverage",
        "failures",
        "output_tail",
        "real_desktop_status",
        "real_desktop_opt_in",
    }
    parsed = evidence_from_dict(evidence)
    assert parsed.run_id == "contract-run"
    assert parsed.counts == Counts(total=2, passed=2)

    with pytest.raises(ValueError, match="missing keys"):
        evidence_from_dict({"schema_version": SCHEMA_VERSION})
    with pytest.raises(ValueError, match="unsupported"):
        evidence_from_dict({**evidence, "schema_version": 99})
    with pytest.raises(ValueError):
        evidence_from_dict({**evidence, "status": "MAYBE"})


def test_contract_ci_invokes_gated_qa_profiles_and_keeps_evidence() -> None:
    workflow = (PROJECT_ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    qa_lines = [line.strip() for line in workflow.splitlines() if "python -m qa" in line]
    assert qa_lines, "CI must invoke the QA runner"
    assert any(
        "run --profile" in line
        and all(name in line for name in ("fast", "integration", "safety", "extended"))
        for line in qa_lines
    ), "CI must run the required non-desktop QA profiles through their gates"
    assert "real-desktop" not in "\n".join(qa_lines)
    assert "ONCE_REAL_DESKTOP" not in workflow
    assert "Upload QA evidence" in workflow
    assert "qa-evidence/summary.json" in workflow
    assert "if: always()" in workflow


def test_parse_junit_contract_keeps_skipped_outside_passed(tmp_path: Path) -> None:
    junit = tmp_path / "sample.junit.xml"
    junit.write_text(
        '<?xml version="1.0" encoding="utf-8"?>'
        '<testsuites><testsuite name="pytest" tests="4">'
        '<testcase classname="tests.a" name="test_pass"/>'
        '<testcase classname="tests.a" name="test_fail"><failure message="boom">'
        "trace</failure></testcase>"
        '<testcase classname="tests.a" name="test_error"><error message="bad">'
        "trace</error></testcase>"
        '<testcase classname="tests.a" name="test_skip"><skipped message="opt-in"/>'
        "</testcase>"
        "</testsuite></testsuites>",
        encoding="utf-8",
    )

    counts, failures = parse_junit(junit)

    assert counts == Counts(total=4, passed=1, failed=1, errors=1, skipped=1)
    assert {failure.phase for failure in failures} == {"call", "error", "skip"}
    assert counts.passed + counts.failed + counts.errors + counts.skipped == counts.total
