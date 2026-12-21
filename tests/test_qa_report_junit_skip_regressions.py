"""F9-F11 regressions: report exit codes, JUnit integrity, skip semantics."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from qa.cli import main
from qa.evidence import interpret_outcome, parse_junit
from qa.models import Counts, FailureClass, Status
from qa.profiles import PROFILES, SuiteSpec
from qa.quality_gates import evaluate_profile_gate
from qa.runner import run_suite

SHA = "a" * 40
COVERAGE = {
    "total_percent": 90.0,
    "statements": 4234,
    "missing": 400,
    "packages": {"engine": 91.0, "storage": 92.0, "controller": 88.0},
}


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
        "counts": {"total": 500, "passed": 500, "failed": 0, "errors": 0, "skipped": 0},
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


def release_records() -> dict[str, dict[str, Any]]:
    records = {
        "fast": evidence(),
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
    for name, record in records.items():
        record["run_id"] = f"{name}-run"
    return records


def write_records(directory: Path, records: dict[str, dict[str, Any]]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, record in records.items():
        (directory / f"{name}.evidence.json").write_text(json.dumps(record), encoding="utf-8")


def install_environment(monkeypatch: pytest.MonkeyPatch, *, dirty: bool = False) -> None:
    monkeypatch.setattr(
        "qa.cli.collect_environment",
        lambda _root: {"git_sha": SHA, "git_dirty": dirty},
    )


def run_report(tmp_path: Path) -> tuple[int, str]:
    code = main(
        [
            "--repo-root",
            str(tmp_path),
            "--evidence-dir",
            "evidence",
            "report",
        ]
    )
    summary = json.loads((tmp_path / "evidence" / "summary.json").read_text(encoding="utf-8"))
    return code, str(summary["release"]["status"])


# --- F9: report exit codes ---------------------------------------------------


def test_report_returns_zero_for_passing_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_environment(monkeypatch)
    write_records(tmp_path / "evidence", release_records())

    code, release_status = run_report(tmp_path)

    output = capsys.readouterr().out
    assert code == 0
    assert release_status == "PASSED"
    assert '"release"' in output


def test_report_returns_two_for_not_verified_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_environment(monkeypatch)
    records = release_records()
    records.pop("real-desktop")
    write_records(tmp_path / "evidence", records)

    code, release_status = run_report(tmp_path)

    output = capsys.readouterr().out
    assert code == 2
    assert release_status == "NOT_VERIFIED"
    assert "NOT_VERIFIED" in output
    assert (tmp_path / "evidence" / "summary.md").is_file()


def test_report_returns_one_for_failed_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_environment(monkeypatch)
    records = release_records()
    records["fast"] = evidence(
        status="FAILED",
        failure_class="product",
        exit_code=1,
        counts={"total": 500, "passed": 499, "failed": 1, "errors": 0, "skipped": 0},
    )
    write_records(tmp_path / "evidence", records)

    code, release_status = run_report(tmp_path)

    output = capsys.readouterr().out
    assert code == 1
    assert release_status == "FAILED"
    assert "FAILED" in output


# --- F10: JUnit integrity ----------------------------------------------------

VALID_JUNIT = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<testsuite tests="3" failures="1" errors="0" skipped="1">'
    '<testcase classname="tests.a" name="test_pass"/>'
    '<testcase classname="tests.a" name="test_fail"><failure message="boom"/></testcase>'
    '<testcase classname="tests.a" name="test_skip"><skipped message="opt-in"/></testcase>'
    "</testsuite>"
)


def write_junit(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "report.junit.xml"
    path.write_text(body, encoding="utf-8")
    return path


def test_parse_junit_accepts_a_consistent_report(tmp_path: Path) -> None:
    counts, failures = parse_junit(write_junit(tmp_path, VALID_JUNIT))

    assert counts.total == 3
    assert counts.passed == 1
    assert counts.failed == 1
    assert counts.skipped == 1
    assert len(failures) == 2


def test_parse_junit_rejects_duplicate_test_cases(tmp_path: Path) -> None:
    path = write_junit(
        tmp_path,
        '<testsuite tests="2"><testcase classname="t" name="same"/>'
        '<testcase classname="t" name="same"/></testsuite>',
    )

    with pytest.raises(ValueError, match="duplicate"):
        parse_junit(path)


@pytest.mark.parametrize(
    "body",
    [
        '<testsuite tests="5"><testcase classname="t" name="one"/></testsuite>',
        '<testsuite tests="1" failures="1"><testcase classname="t" name="one"/></testsuite>',
        '<testsuite tests="1" errors="1"><testcase classname="t" name="one"/></testsuite>',
        '<testsuite tests="1" skipped="1"><testcase classname="t" name="one"/></testsuite>',
    ],
    ids=["tests", "failures", "errors", "skipped"],
)
def test_parse_junit_rejects_declared_count_mismatch(tmp_path: Path, body: str) -> None:
    with pytest.raises(ValueError, match="declares"):
        parse_junit(write_junit(tmp_path, body))


@pytest.mark.parametrize(
    "body",
    [
        "<testsuite><testcase",
        '<testsuite tests="many"><testcase classname="t" name="one"/></testsuite>',
        '<testsuite tests="-1"><testcase classname="t" name="one"/></testsuite>',
        '<testsuite tests="1"><testcase classname="t"/></testsuite>',
    ],
    ids=["malformed-xml", "non-integer", "negative", "missing-name"],
)
def test_parse_junit_rejects_malformed_or_incomplete_input(tmp_path: Path, body: str) -> None:
    with pytest.raises(ValueError):
        parse_junit(write_junit(tmp_path, body))


# --- F11: skip semantics -----------------------------------------------------


@pytest.mark.parametrize("allow_skips", [False, True])
def test_skipped_run_is_never_classified_as_passed(allow_skips: bool) -> None:
    status, failure_class, notes = interpret_outcome(
        exit_code=0,
        counts=_counts_with_skip(),
        allow_skips=allow_skips,
    )

    assert status is Status.SKIPPED
    assert failure_class is FailureClass.EXPLICIT_SKIP
    if allow_skips:
        assert any("informational" in note for note in notes)


def _counts_with_skip():
    from qa.models import Counts

    return Counts(total=2, passed=1, skipped=1)


def test_gate_rejects_skipped_evidence_claiming_passed() -> None:
    record = evidence(counts={"total": 2, "passed": 1, "failed": 0, "errors": 0, "skipped": 1})

    gate = evaluate_profile_gate(record, profile="fast", current_git_sha=SHA, min_passed=1)

    assert gate.passed is False


def test_no_registered_profile_enables_skip_tolerant_gating() -> None:
    assert all(not spec.allow_skips for spec in PROFILES.values())


def test_skip_tolerant_profile_cannot_produce_gate_eligible_evidence(
    tmp_path: Path,
) -> None:
    test_file = tmp_path / "tests" / "test_skip.py"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(
        "import pytest\n\n"
        "@pytest.mark.skip(reason='controlled skip')\n"
        "def test_skipped():\n"
        "    assert True\n",
        encoding="utf-8",
    )
    environment = {
        "os": "Windows",
        "python_version": "3.12.5",
        "python_version_info": [3, 12, 5],
        "python_executable": sys.executable,
        "git_sha": SHA,
        "git_branch": "audit",
        "git_dirty": False,
        "dependencies": {},
        "real_desktop_opt_in": False,
    }
    result = run_suite(
        SuiteSpec(
            name="skip-tolerant",
            pytest_args=(str(test_file),),
            description="skip-tolerant probe",
            allow_skips=True,
        ),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=environment,
        git_state_probe=lambda: {
            "git_sha": SHA,
            "git_branch": "audit",
            "git_dirty": False,
        },
    )

    assert result.evidence["status"] == "SKIPPED"
    assert result.evidence["counts"]["skipped"] == 1
    gate = evaluate_profile_gate(
        result.evidence, profile="skip-tolerant", current_git_sha=SHA, min_passed=1
    )
    assert gate.passed is False


# --- A1-A3: parser robustness ------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        '<?xml version="1.0" encoding="bogus-encoding"?><testsuite/>',
        '<?xml version="1.0" encoding="utf-16"?><testsuite/>',
    ],
    ids=["unknown-encoding", "wrong-encoding"],
)
def test_parse_junit_normalizes_encoding_failures(tmp_path: Path, body: str) -> None:
    with pytest.raises(ValueError):
        parse_junit(write_junit(tmp_path, body))


def test_parse_junit_supports_default_namespace(tmp_path: Path) -> None:
    body = (
        '<testsuite xmlns="urn:junit" tests="2" skipped="1">'
        '<testcase classname="t" name="a"/>'
        '<testcase classname="t" name="b"><skipped/></testcase>'
        "</testsuite>"
    )

    counts, _failures = parse_junit(write_junit(tmp_path, body))

    assert counts == Counts(total=2, passed=1, skipped=1)


def test_parse_junit_supports_prefixed_namespace(tmp_path: Path) -> None:
    body = (
        '<j:testsuite xmlns:j="urn:junit" j:tests="1">'
        '<j:testcase j:classname="t" j:name="a"/></j:testsuite>'
    )

    counts, _failures = parse_junit(write_junit(tmp_path, body))

    assert counts == Counts(total=1, passed=1)


def test_parse_junit_rejects_declared_mismatch_in_namespaced_report(
    tmp_path: Path,
) -> None:
    body = '<j:testsuite xmlns:j="urn:junit" j:tests="2"><j:testcase j:name="a"/></j:testsuite>'

    with pytest.raises(ValueError, match="declares"):
        parse_junit(write_junit(tmp_path, body))


def test_parse_junit_rejects_duplicates_in_namespaced_report(tmp_path: Path) -> None:
    body = (
        '<j:testsuite xmlns:j="urn:junit" j:tests="2">'
        '<j:testcase j:name="a"/><j:testcase j:name="a"/></j:testsuite>'
    )

    with pytest.raises(ValueError, match="duplicate"):
        parse_junit(write_junit(tmp_path, body))


@pytest.mark.parametrize(
    "outcomes",
    [
        ("<failure/>", "<error/>"),
        ("<failure/>", "<skipped/>"),
        ("<error/>", "<skipped/>"),
        ("<failure/>", "<failure/>"),
    ],
    ids=["failure-error", "failure-skipped", "error-skipped", "two-failures"],
)
def test_parse_junit_rejects_contradictory_outcomes(
    tmp_path: Path, outcomes: tuple[str, ...]
) -> None:
    body = (
        '<testsuite tests="1"><testcase name="a">' + "".join(outcomes) + "</testcase></testsuite>"
    )

    with pytest.raises(ValueError, match="contradictory"):
        parse_junit(write_junit(tmp_path, body))


@pytest.mark.parametrize(
    ("outcome", "failed", "errors", "skipped"),
    [
        ("<failure/>", 1, 0, 0),
        ("<error/>", 0, 1, 0),
        ("<skipped/>", 0, 0, 1),
    ],
)
def test_parse_junit_accepts_individual_outcomes(
    tmp_path: Path, outcome: str, failed: int, errors: int, skipped: int
) -> None:
    body = (
        f'<testsuite tests="1" failures="{failed}" errors="{errors}" '
        f'skipped="{skipped}"><testcase name="a">{outcome}</testcase></testsuite>'
    )

    counts, _failures = parse_junit(write_junit(tmp_path, body))

    assert (counts.failed, counts.errors, counts.skipped) == (failed, errors, skipped)


def _runner_environment() -> dict[str, Any]:
    return {
        "os": "Windows",
        "python_version": "3.12.5",
        "python_version_info": [3, 12, 5],
        "python_executable": sys.executable,
        "git_sha": SHA,
        "git_branch": "audit",
        "git_dirty": False,
        "dependencies": {},
        "real_desktop_opt_in": False,
    }


@pytest.mark.parametrize(
    ("label", "body"),
    [
        ("encoding", '<?xml version="1.0" encoding="bogus-encoding"?><testsuite/>'),
        (
            "contradictory",
            '<testsuite tests="1"><testcase name="a"><failure/><error/></testcase></testsuite>',
        ),
    ],
)
def test_runner_records_structured_failure_for_unparseable_junit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    label: str,
    body: str,
) -> None:
    def fake_run(command: list[str], **kwargs: object) -> SimpleNamespace:
        junit = next(part.split("=", 1)[1] for part in command if part.startswith("--junitxml="))
        Path(junit).write_text(body, encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("qa.runner.subprocess.run", fake_run)
    result = run_suite(
        SuiteSpec(name="parser-probe", pytest_args=("tests",), description="parser probe"),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_runner_environment(),
        git_state_probe=lambda: {
            "git_sha": SHA,
            "git_branch": "audit",
            "git_dirty": False,
        },
    )

    record = result.evidence
    assert record["status"] == "FAILED", label
    assert any("Could not parse JUnit XML" in note for note in record["notes"]), label
    assert result.evidence_path.is_file(), label
