"""N1-N3 regressions: Git attribution must fail closed.

N1: a failed Git query is UNKNOWN, never "clean".
N2: newly generated evidence needs matching post-run Git attribution.
N3: Git probe failures produce structured NOT_VERIFIED evidence or a clear error.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from qa.cli import main
from qa.environment import collect_git_info
from qa.models import evidence_from_dict, validate_evidence
from qa.profiles import SuiteSpec
from qa.quality_gates import evaluate_profile_gate, evaluate_release_gate
from qa.runner import GitAttributionError, run_suite

SHA = "a" * 40
OTHER_SHA = "b" * 40
HEAD = ("rev-parse", "HEAD")
BRANCH = ("branch", "--show-current")
STATUS = ("status", "--porcelain")
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def evidence(**overrides: Any) -> dict[str, Any]:
    """A complete schema-2 evidence mapping built from literals."""
    record: dict[str, Any] = {
        "schema_version": 2,
        "run_id": "run-1",
        "profile": "fast",
        "suite": "fast",
        "status": "PASSED",
        "failure_class": "none",
        "interrupted": False,
        "timed_out": False,
        "exit_code": 0,
        "command": ["python", "-m", "pytest", "tests"],
        "started_at": "2026-01-01T00:00:00+00:00",
        "finished_at": "2026-01-01T00:00:10+00:00",
        "duration_seconds": 10.0,
        "git_sha": SHA,
        "git_branch": "audit",
        "git_dirty": False,
        "environment": {"os": "Windows", "git_sha": SHA},
        "counts": {"total": 300, "passed": 300, "failed": 0, "errors": 0, "skipped": 0},
        "coverage": None,
        "failures": [],
        "output_tail": "",
        "real_desktop_status": "NOT_REQUESTED",
        "real_desktop_opt_in": False,
        "artifacts": {},
        "notes": [],
        "git_sha_after": SHA,
        "git_branch_after": "audit",
        "git_dirty_after": False,
        "git_attribution_error": None,
    }
    record.update(overrides)
    return record


COVERAGE = {
    "total_percent": 90.0,
    "statements": 4234,
    "missing": 400,
    "packages": {"engine": 91.0, "storage": 92.0, "controller": 88.0},
}


def release_evidence() -> dict[str, dict[str, Any]]:
    return {
        "fast": evidence(
            counts={"total": 500, "passed": 500, "failed": 0, "errors": 0, "skipped": 0}
        ),
        "integration": evidence(
            profile="integration",
            suite="integration",
            counts={"total": 200, "passed": 200, "failed": 0, "errors": 0, "skipped": 0},
        ),
        "safety": evidence(
            profile="safety",
            suite="safety",
            counts={"total": 800, "passed": 800, "failed": 0, "errors": 0, "skipped": 0},
        ),
        "extended": evidence(
            profile="extended",
            suite="extended",
            counts={"total": 3000, "passed": 3000, "failed": 0, "errors": 0, "skipped": 0},
            coverage=COVERAGE,
        ),
        "real-desktop": evidence(
            profile="real-desktop",
            suite="real-desktop",
            counts={"total": 4, "passed": 4, "failed": 0, "errors": 0, "skipped": 0},
            real_desktop_status="PASSED",
            real_desktop_opt_in=True,
        ),
    }


def environment(**overrides: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "captured_at": "2026-01-01T00:00:00+00:00",
        "os": "Windows",
        "os_release": "test",
        "os_version": "test",
        "platform": "test-platform",
        "architecture": "AMD64",
        "python_version": "3.12.5",
        "python_version_info": [3, 12, 5],
        "python_implementation": "CPython",
        "python_executable": sys.executable,
        "git_sha": SHA,
        "git_branch": "audit",
        "git_dirty": False,
        "dependencies": {},
        "qt_qpa_platform": "offscreen",
        "real_desktop_opt_in": False,
    }
    record.update(overrides)
    return record


def install_git(monkeypatch: pytest.MonkeyPatch, responses: dict[tuple[str, ...], Any]) -> None:
    """Control `qa.environment` Git command results without touching Git."""

    def fake_run(command: list[str], **kwargs: object) -> SimpleNamespace:
        arguments = tuple(command[1:])
        if arguments not in responses:
            raise AssertionError(f"unexpected git invocation: {arguments}")
        response = responses[arguments]
        if isinstance(response, BaseException):
            raise response
        if isinstance(response, tuple):
            returncode, stdout, stderr = response
            return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)
        return SimpleNamespace(returncode=0, stdout=response, stderr="")

    monkeypatch.setattr("qa.environment.subprocess.run", fake_run)


def probe_file(tmp_path: Path, source: str = "def test_ok():\n    assert True\n") -> Path:
    path = tmp_path / "tests" / "test_probe.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


# --- N1: clean / dirty / unknown ---------------------------------------------


@pytest.mark.parametrize(
    ("porcelain", "expected"),
    [("", False), (" M changed.txt\n?? new.txt\n", True)],
)
def test_git_status_output_distinguishes_clean_and_dirty(
    monkeypatch: pytest.MonkeyPatch, porcelain: str, expected: bool
) -> None:
    install_git(monkeypatch, {HEAD: SHA, BRANCH: "main", STATUS: porcelain})

    info = collect_git_info(Path())

    assert info["git_dirty"] is expected
    assert info["git_sha"] == SHA
    assert info["git_branch"] == "main"
    assert info["git_errors"] == []


@pytest.mark.parametrize(
    "status_response",
    [(1, "", "fatal: unable to read index"), OSError("git executable missing")],
    ids=["nonzero-exit", "raises"],
)
def test_git_status_failure_is_unknown_not_clean(
    monkeypatch: pytest.MonkeyPatch, status_response: object
) -> None:
    install_git(monkeypatch, {HEAD: SHA, BRANCH: "main", STATUS: status_response})

    info = collect_git_info(Path())

    assert info["git_dirty"] is None
    assert info["git_errors"]
    assert any("status" in error for error in info["git_errors"])


def test_head_lookup_failure_reports_unknown_sha(monkeypatch: pytest.MonkeyPatch) -> None:
    install_git(monkeypatch, {HEAD: (1, "", "fatal"), BRANCH: "main", STATUS: ""})

    info = collect_git_info(Path())

    assert info["git_sha"] == "UNKNOWN"
    assert info["git_dirty"] is False


def test_branch_lookup_failure_reports_unknown_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    install_git(monkeypatch, {HEAD: SHA, BRANCH: (1, "", "fatal"), STATUS: ""})

    info = collect_git_info(Path())

    assert info["git_branch"] == "UNKNOWN"
    assert info["git_dirty"] is False


def test_detached_head_is_preserved(monkeypatch: pytest.MonkeyPatch) -> None:
    install_git(monkeypatch, {HEAD: SHA, BRANCH: "", STATUS: ""})

    assert collect_git_info(Path())["git_branch"] == "DETACHED"


def test_missing_git_executable_is_not_a_clean_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    missing = OSError("git executable missing")
    install_git(monkeypatch, {HEAD: missing, BRANCH: missing, STATUS: missing})

    info = collect_git_info(Path())

    assert info["git_sha"] == "UNKNOWN"
    assert info["git_branch"] == "UNKNOWN"
    assert info["git_dirty"] is None
    assert info["git_dirty"] is not False
    assert len(info["git_errors"]) == 3


def test_unknown_dirty_state_fails_profile_and_release_gates() -> None:
    record = evidence(git_dirty=None)

    profile_gate = evaluate_profile_gate(record, profile="fast", current_git_sha=SHA, min_passed=1)
    release_gate = evaluate_release_gate(
        release_evidence(), current_git_sha=SHA, current_git_dirty=None
    )

    assert profile_gate.passed is False
    assert release_gate.passed is False


# --- N2: post-run attribution is mandatory for current evidence -------------


def test_matching_post_run_attribution_passes_profile_and_release() -> None:
    profile_gate = evaluate_profile_gate(evidence(), profile="fast", current_git_sha=SHA)

    assert profile_gate.passed is True
    release_gate = evaluate_release_gate(
        release_evidence(), current_git_sha=SHA, current_git_dirty=False
    )
    assert release_gate.passed is True


@pytest.mark.parametrize("field", ["git_sha_after", "git_branch_after", "git_dirty_after"])
def test_missing_individual_post_run_field_fails(field: str) -> None:
    record = evidence()
    record.pop(field)

    gate = evaluate_profile_gate(record, profile="fast", current_git_sha=SHA)

    assert validate_evidence(record)
    assert gate.passed is False


def test_missing_all_post_run_fields_fails_validation_and_gate() -> None:
    record = evidence(git_sha_after=None, git_branch_after=None, git_dirty_after=None)

    assert validate_evidence(record)
    assert evaluate_profile_gate(record, profile="fast", current_git_sha=SHA).passed is False
    with pytest.raises(ValueError):
        evidence_from_dict(record)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("git_sha_after", OTHER_SHA),
        ("git_branch_after", "other-branch"),
        ("git_dirty_after", True),
    ],
)
def test_changed_post_run_value_fails(field: str, value: object) -> None:
    gate = evaluate_profile_gate(evidence(**{field: value}), profile="fast", current_git_sha=SHA)

    assert gate.passed is False
    assert any("post_run_git_verified" in reason for reason in gate.reasons)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("git_sha_after", 123),
        ("git_branch_after", []),
        ("git_dirty_after", "no"),
    ],
)
def test_incorrect_post_run_types_fail(field: str, value: object) -> None:
    record = evidence(**{field: value})

    assert validate_evidence(record)
    assert evaluate_profile_gate(record, profile="fast", current_git_sha=SHA).passed is False


def test_attribution_error_blocks_the_gate() -> None:
    gate = evaluate_profile_gate(
        evidence(git_attribution_error="Post-run Git attribution failed"),
        profile="fast",
        current_git_sha=SHA,
    )

    assert gate.passed is False


def test_legacy_schema_is_readable_but_never_current_ready() -> None:
    legacy = evidence(schema_version=1)
    for field in ("git_sha_after", "git_branch_after", "git_dirty_after"):
        legacy.pop(field)

    parsed = evidence_from_dict(legacy)
    current = evaluate_profile_gate(legacy, profile="fast", current_git_sha=SHA)
    historical = evaluate_profile_gate(
        legacy, profile="fast", current_git_sha=SHA, allow_stale=True
    )
    release = evaluate_release_gate(
        release_evidence(), current_git_sha=SHA, current_git_dirty=False, allow_stale=True
    )

    assert parsed.schema_version == 1
    assert current.passed is False
    assert historical.passed is True
    assert release.passed is False


# --- N3: probe failures ------------------------------------------------------


def test_post_run_probe_failure_writes_structured_not_verified_evidence(
    tmp_path: Path,
) -> None:
    def explode() -> dict[str, Any]:
        raise RuntimeError("probe unavailable")

    result = run_suite(
        SuiteSpec(name="git-probe", pytest_args=(str(probe_file(tmp_path)),), description="probe"),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=environment(),
        git_state_probe=explode,
    )

    record = result.evidence
    assert record["status"] == "NOT_VERIFIED"
    assert "Post-run Git attribution failed" in (record["git_attribution_error"] or "")
    assert record["git_sha_after"] is None
    assert record["counts"]["passed"] == 1
    assert any("Original suite outcome: PASSED" in note for note in record["notes"])
    assert result.evidence_path.is_file()
    assert evidence_from_dict(record).status.value == "NOT_VERIFIED"
    assert (
        evaluate_profile_gate(record, profile="git-probe", current_git_sha=SHA, min_passed=1).passed
        is False
    )


def test_test_failure_plus_probe_failure_preserves_the_failure(tmp_path: Path) -> None:
    test_file = probe_file(
        tmp_path, "def test_failure():\n    assert False, 'controlled failure'\n"
    )

    def explode() -> dict[str, Any]:
        raise RuntimeError("probe unavailable")

    result = run_suite(
        SuiteSpec(name="git-probe", pytest_args=(str(test_file),), description="probe"),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=environment(),
        git_state_probe=explode,
    )

    record = result.evidence
    assert record["status"] == "FAILED"
    assert record["failure_class"] == "product"
    assert record["counts"]["failed"] == 1
    assert "Post-run Git attribution failed" in (record["git_attribution_error"] or "")
    assert evidence_from_dict(record).status.value == "FAILED"
    assert (
        evaluate_profile_gate(record, profile="git-probe", current_git_sha=SHA, min_passed=1).passed
        is False
    )


def test_git_status_failure_only_is_not_verified(tmp_path: Path) -> None:
    def still_failing() -> dict[str, Any]:
        return {"git_sha": SHA, "git_branch": "audit", "git_dirty": None}

    result = run_suite(
        SuiteSpec(name="git-probe", pytest_args=(str(probe_file(tmp_path)),), description="probe"),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=environment(git_dirty=None),
        git_state_probe=still_failing,
    )

    record = result.evidence
    assert record["git_dirty"] is None
    assert record["status"] == "NOT_VERIFIED"
    assert "incomplete" in (record["git_attribution_error"] or "")


def test_git_sha_failure_blocks_before_launch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def must_not_launch(*args: object, **kwargs: object) -> object:
        raise AssertionError("pytest must not launch without a Git SHA")

    monkeypatch.setattr("qa.runner.subprocess.run", must_not_launch)
    result = run_suite(
        SuiteSpec(name="git-probe", pytest_args=("tests",), description="probe"),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=environment(git_sha="UNKNOWN"),
    )

    record = result.evidence
    assert record["status"] == "BLOCKED"
    assert record["failure_class"] == "environment"
    assert record["command"] == []
    assert evidence_from_dict(record).status.value == "BLOCKED"


def test_git_branch_failure_is_not_verified(tmp_path: Path) -> None:
    def unchanged_unknown_branch() -> dict[str, Any]:
        return {"git_sha": SHA, "git_branch": "UNKNOWN", "git_dirty": False}

    result = run_suite(
        SuiteSpec(name="git-probe", pytest_args=(str(probe_file(tmp_path)),), description="probe"),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=environment(git_branch="UNKNOWN"),
        git_state_probe=unchanged_unknown_branch,
    )

    record = result.evidence
    assert record["status"] == "NOT_VERIFIED"
    assert (
        evaluate_profile_gate(record, profile="git-probe", current_git_sha=SHA, min_passed=1).passed
        is False
    )


def test_pre_run_attribution_failure_raises_a_clear_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*args: object, **kwargs: object) -> object:
        raise RuntimeError("pre-run probe unavailable")

    monkeypatch.setattr("qa.runner.collect_environment", explode)
    with pytest.raises(GitAttributionError, match="Pre-run Git attribution failed"):
        run_suite(
            SuiteSpec(name="git-probe", pytest_args=("tests",), description="probe"),
            repo_root=tmp_path,
            evidence_dir=tmp_path / "evidence",
        )

    assert list((tmp_path / "evidence").glob("*.evidence.json")) == []


def test_cli_exits_nonzero_when_pre_run_attribution_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*args: object, **kwargs: object) -> object:
        raise GitAttributionError("Pre-run Git attribution failed: no git")

    monkeypatch.setattr("qa.cli.run_profile", explode)
    code = main(
        [
            "--repo-root",
            str(tmp_path),
            "--evidence-dir",
            str(tmp_path / "evidence"),
            "run",
            "--profile",
            "fast",
        ]
    )

    assert code == 2


def test_unchanged_git_state_remains_a_positive_control(tmp_path: Path) -> None:
    result = run_suite(
        SuiteSpec(name="git-probe", pytest_args=(str(probe_file(tmp_path)),), description="probe"),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=environment(),
        git_state_probe=lambda: {
            "git_sha": SHA,
            "git_branch": "audit",
            "git_dirty": False,
        },
    )

    record = result.evidence
    assert record["status"] == "PASSED"
    assert record["git_sha_after"] == SHA
    assert record["git_dirty_after"] is False
    assert (
        evaluate_profile_gate(record, profile="git-probe", current_git_sha=SHA, min_passed=1).passed
        is True
    )
