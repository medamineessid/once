"""Self-tests for the QA framework: profiles, runner, evidence and gates."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from qa.cli import main
from qa.environment import (
    REAL_DESKTOP_CONSENT_ENV,
    REAL_DESKTOP_ENV,
    collect_environment,
    collect_git_info,
    validate_environment,
)
from qa.evidence import (
    atomic_write_text,
    build_evidence,
    parse_junit,
    redact_text,
)
from qa.models import (
    SCHEMA_VERSION,
    Counts,
    CoverageSummary,
    FailureClass,
    RealDesktopStatus,
    Status,
    evidence_from_dict,
    evidence_to_dict,
)
from qa.profiles import (
    PROFILES,
    REAL_DESKTOP_TESTS,
    SuiteSpec,
    UnknownProfileError,
    describe_profiles,
    get_profile,
)
from qa.quality_gates import evaluate_profile_gate, evaluate_release_gate
from qa.reporting import render_markdown
from qa.runner import (
    SuiteRunResult,
    child_environment,
    latest_evidence_by_profile,
    new_run_id,
    run_suite,
    write_summary,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _unchanged_git() -> dict[str, object]:
    return {"git_sha": "a" * 40, "git_branch": "test-branch", "git_dirty": False}


def _env(*, sha: str = "a" * 40, os_name: str = "Windows", dirty: bool = False) -> dict[str, Any]:
    return {
        "captured_at": "2026-12-19T00:00:00+00:00",
        "os": os_name,
        "os_release": "test",
        "os_version": "test",
        "platform": "test-platform",
        "architecture": "AMD64",
        "python_version": "3.12.5",
        "python_version_info": [3, 12, 5],
        "python_implementation": "CPython",
        "python_executable": sys.executable,
        "git_sha": sha,
        "git_branch": "test-branch",
        "git_dirty": dirty,
        "dependencies": {},
        "qt_qpa_platform": "offscreen",
        "real_desktop_opt_in": False,
    }


def _write_test(tmp_path: Path, source: str, name: str = "test_probe.py") -> Path:
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    path = tests_dir / name
    path.write_text(source, encoding="utf-8")
    return path


def _spec(name: str = "self", test_path: Path | None = None, **kwargs: Any) -> SuiteSpec:
    args = (str(test_path),) if test_path is not None else ("tests",)
    return SuiteSpec(name=name, pytest_args=args, description="self-test suite", **kwargs)


def _evidence(
    profile: str = "fast",
    *,
    status: Status = Status.PASSED,
    failure_class: FailureClass = FailureClass.NONE,
    passed: int = 10,
    failed: int = 0,
    errors: int = 0,
    skipped: int = 0,
    exit_code: int | None = 0,
    sha: str = "a" * 40,
    dirty: bool = False,
    real_status: RealDesktopStatus = RealDesktopStatus.NOT_REQUESTED,
    opt_in: bool = False,
    coverage: CoverageSummary | None = None,
    run_id: str = "run-1",
) -> dict[str, Any]:
    return build_evidence(
        run_id=run_id,
        profile=profile,
        suite=profile,
        status=status,
        failure_class=failure_class,
        interrupted=False,
        timed_out=False,
        exit_code=exit_code,
        command=["python", "-m", "pytest"],
        started_at="2026-12-19T00:00:00+00:00",
        finished_at="2026-12-19T00:00:01+00:00",
        duration_seconds=1.0,
        environment=_env(sha=sha, dirty=dirty),
        counts=Counts(
            total=passed + failed + errors + skipped,
            passed=passed,
            failed=failed,
            errors=errors,
            skipped=skipped,
        ),
        coverage=coverage,
        failures=(),
        output_tail="",
        real_desktop_status=real_status,
        real_desktop_opt_in=opt_in,
        artifacts={},
        notes=(),
        git_sha_after=sha,
        git_branch_after="test-branch",
        git_dirty_after=dirty,
    )


def _full_coverage() -> CoverageSummary:
    return CoverageSummary(
        total_percent=89.5,
        statements=4234,
        missing=440,
        packages={"engine": 90.2, "storage": 91.0, "controller": 87.0},
    )


def test_profiles_registry_covers_all_required_profiles() -> None:
    assert set(PROFILES) == {
        "fast",
        "integration",
        "safety",
        "extended",
        "real-desktop",
        "release",
    }
    assert get_profile("fast").requires_real_desktop is False
    assert get_profile("real-desktop").requires_real_desktop is True
    assert get_profile("release").is_aggregate is True
    described = describe_profiles()
    assert len(described) == len(PROFILES)
    with pytest.raises(UnknownProfileError):
        get_profile("does-not-exist")


def test_non_desktop_profiles_do_not_select_real_desktop_tests() -> None:
    for name in ("fast", "integration", "safety"):
        spec = get_profile(name)
        assert not spec.requires_real_desktop
        for node_id in REAL_DESKTOP_TESTS:
            assert node_id not in spec.pytest_args
    extended = get_profile("extended")
    assert not extended.requires_real_desktop
    args = extended.pytest_args
    for node_id in REAL_DESKTOP_TESTS:
        index = args.index(node_id)
        assert args[index - 1] == "--deselect"


def test_environment_collection_matches_actual_git_and_validates() -> None:
    environment = collect_environment(PROJECT_ROOT)
    git_info = collect_git_info(PROJECT_ROOT)
    assert environment["git_sha"] == git_info["git_sha"]
    assert environment["git_sha"] != "UNKNOWN"
    assert environment["python_version_info"][:2] >= [3, 12]
    assert validate_environment(environment) == []

    old = dict(environment, python_version="3.8.10", python_version_info=[3, 8, 10])
    assert any("Python 3.12" in blocker for blocker in validate_environment(old))
    missing_sha = dict(environment, git_sha="UNKNOWN")
    assert any("Git SHA" in blocker for blocker in validate_environment(missing_sha))
    desktop_blockers = validate_environment(
        dict(environment, real_desktop_opt_in=False),
        requires_real_desktop=True,
        real_desktop_consent=False,
    )
    assert any("ONCE_REAL_DESKTOP" in blocker for blocker in desktop_blockers)
    assert any("consent" in blocker for blocker in desktop_blockers)


def test_runner_passing_suite_writes_valid_json_junit_and_unique_ids(tmp_path: Path) -> None:
    test_file = _write_test(tmp_path, "def test_ok():\n    assert 1 + 1 == 2\n")
    evidence_dir = tmp_path / "evidence"
    first = run_suite(
        _spec(test_path=test_file),
        repo_root=tmp_path,
        evidence_dir=evidence_dir,
        environment=_env(),
        git_state_probe=_unchanged_git,
    )
    second = run_suite(
        _spec(test_path=test_file),
        repo_root=tmp_path,
        evidence_dir=evidence_dir,
        environment=_env(),
        git_state_probe=_unchanged_git,
    )
    assert isinstance(first, SuiteRunResult)
    evidence = first.evidence
    assert evidence["status"] == "PASSED"
    assert evidence["counts"] == {
        "total": 1,
        "passed": 1,
        "failed": 0,
        "errors": 0,
        "skipped": 0,
    }
    assert evidence["exit_code"] == 0
    assert evidence["git_sha"] == "a" * 40
    assert evidence["real_desktop_status"] == "NOT_REQUESTED"
    assert evidence["run_id"] != second.evidence["run_id"]
    assert first.evidence_path.is_file()
    assert first.junit_path is not None and first.junit_path.is_file()
    stored = json.loads(first.evidence_path.read_text(encoding="utf-8"))
    assert stored == evidence
    counts, failures = parse_junit(first.junit_path)
    assert counts == Counts(total=1, passed=1)
    assert failures == ()
    gate = evaluate_profile_gate(
        evidence, profile="self", min_passed=1, current_git_sha=evidence["git_sha"]
    )
    assert gate.passed is True
    parsed = evidence_from_dict(stored)
    assert parsed.run_id == evidence["run_id"]
    assert evidence_to_dict(parsed)["status"] == "PASSED"


def test_runner_skipped_test_is_not_counted_as_passed_and_fails_gate(tmp_path: Path) -> None:
    test_file = _write_test(
        tmp_path,
        "import pytest\n\n"
        "@pytest.mark.skip(reason='controlled skip')\n"
        "def test_skipped():\n"
        "    assert True\n",
    )
    result = run_suite(
        _spec(test_path=test_file),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_env(),
        git_state_probe=_unchanged_git,
    )
    evidence = result.evidence
    assert evidence["status"] == "SKIPPED"
    assert evidence["failure_class"] == "explicit_skip"
    assert evidence["counts"]["passed"] == 0
    assert evidence["counts"]["skipped"] == 1
    gate = evaluate_profile_gate(
        evidence, profile="self", min_passed=1, current_git_sha=evidence["git_sha"]
    )
    assert gate.passed is False
    assert any("no_skipped_tests" in reason for reason in gate.reasons)


def test_runner_failure_reports_redacted_details_and_fails_gate(tmp_path: Path) -> None:
    test_file = _write_test(
        tmp_path,
        "def test_failure():\n    assert False, 'api_key=SECRET123 alice@example.com'\n",
    )
    result = run_suite(
        _spec(test_path=test_file),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_env(),
        git_state_probe=_unchanged_git,
    )
    evidence = result.evidence
    assert evidence["status"] == "FAILED"
    assert evidence["exit_code"] == 1
    assert evidence["failure_class"] == "product"
    assert evidence["counts"]["failed"] == 1
    assert evidence["counts"]["passed"] == 0
    assert evidence["failures"]
    encoded = json.dumps(evidence)
    assert "SECRET123" not in encoded
    assert "alice@example.com" not in encoded
    assert "[REDACTED_SECRET]" in encoded or "[REDACTED_EMAIL]" in encoded
    gate = evaluate_profile_gate(
        evidence, profile="self", min_passed=1, current_git_sha=evidence["git_sha"]
    )
    assert gate.passed is False
    assert any("no_failed_tests" in reason for reason in gate.reasons)


def test_runner_timeout_is_failed_not_passed(tmp_path: Path) -> None:
    test_file = _write_test(
        tmp_path,
        "import time\n\ndef test_slow():\n    time.sleep(10)\n",
    )
    result = run_suite(
        _spec(test_path=test_file),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_env(),
        git_state_probe=_unchanged_git,
        timeout_seconds=1,
    )
    evidence = result.evidence
    assert evidence["status"] == "FAILED"
    assert evidence["timed_out"] is True
    assert evidence["failure_class"] == "infrastructure"
    assert evidence["counts"]["passed"] == 0
    assert evidence["duration_seconds"] < 6.0
    assert (
        evaluate_profile_gate(
            evidence, profile="self", min_passed=1, current_git_sha=evidence["git_sha"]
        ).passed
        is False
    )


def test_runner_interrupt_writes_failed_evidence_before_reraising(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    test_file = _write_test(tmp_path, "def test_ok():\n    assert True\n")
    evidence_dir = tmp_path / "evidence"

    def interrupt(*args: object, **kwargs: object) -> object:
        raise KeyboardInterrupt

    monkeypatch.setattr("qa.runner.subprocess.run", interrupt)
    with pytest.raises(KeyboardInterrupt):
        run_suite(
            _spec(test_path=test_file),
            repo_root=tmp_path,
            evidence_dir=evidence_dir,
            environment=_env(),
            git_state_probe=_unchanged_git,
        )
    files = list(evidence_dir.glob("*.evidence.json"))
    assert len(files) == 1
    stored = json.loads(files[0].read_text(encoding="utf-8"))
    assert stored["status"] == "FAILED"
    assert stored["interrupted"] is True
    assert stored["failure_class"] == "infrastructure"
    assert stored["counts"]["passed"] == 0


def test_child_environment_never_leaks_real_desktop_opt_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(REAL_DESKTOP_ENV, "1")
    monkeypatch.setenv(REAL_DESKTOP_CONSENT_ENV, "1")
    normal = child_environment(
        requires_real_desktop=False,
        real_desktop_consent=False,
        run_id="run",
    )
    assert REAL_DESKTOP_ENV not in normal
    assert REAL_DESKTOP_CONSENT_ENV not in normal
    assert normal["QT_QPA_PLATFORM"] == "offscreen"
    blocked_desktop = child_environment(
        requires_real_desktop=True,
        real_desktop_consent=False,
        run_id="run",
    )
    assert REAL_DESKTOP_ENV not in blocked_desktop
    assert REAL_DESKTOP_CONSENT_ENV not in blocked_desktop
    agreed_desktop = child_environment(
        requires_real_desktop=True,
        real_desktop_consent=True,
        run_id="run",
    )
    assert agreed_desktop[REAL_DESKTOP_ENV] == "1"
    assert agreed_desktop[REAL_DESKTOP_CONSENT_ENV] == "1"


def test_non_desktop_run_strips_ambient_real_desktop_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(REAL_DESKTOP_ENV, "1")
    monkeypatch.setenv(REAL_DESKTOP_CONSENT_ENV, "1")
    test_file = _write_test(
        tmp_path,
        "import os\n\n"
        "def test_opt_in_is_not_visible():\n"
        "    assert 'ONCE_REAL_DESKTOP' not in os.environ\n"
        "    assert 'ONCE_QA_REAL_DESKTOP_CONSENT' not in os.environ\n",
    )
    result = run_suite(
        _spec(test_path=test_file),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_env(),
        git_state_probe=_unchanged_git,
    )
    assert result.evidence["status"] == "PASSED"
    assert result.evidence["real_desktop_opt_in"] is False
    assert result.evidence["real_desktop_status"] == "NOT_REQUESTED"


def test_real_desktop_profile_is_blocked_without_opt_in_or_consent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(REAL_DESKTOP_ENV, raising=False)
    monkeypatch.delenv(REAL_DESKTOP_CONSENT_ENV, raising=False)
    test_file = _write_test(tmp_path, "def test_never_runs():\n    assert False\n")

    def must_not_launch(*args: object, **kwargs: object) -> object:
        raise AssertionError("real desktop blocked run must not launch pytest")

    monkeypatch.setattr("qa.runner.subprocess.run", must_not_launch)
    result = run_suite(
        _spec(name="real-desktop", test_path=test_file, requires_real_desktop=True),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_env(),
        git_state_probe=_unchanged_git,
        real_desktop_consent=False,
    )
    evidence = result.evidence
    assert evidence["status"] == "BLOCKED"
    assert evidence["failure_class"] == "unavailable_capability"
    assert evidence["real_desktop_status"] == "BLOCKED"
    assert evidence["real_desktop_opt_in"] is False
    assert evidence["counts"]["passed"] == 0
    assert any("ONCE_REAL_DESKTOP" in note for note in evidence["notes"])
    gate = evaluate_profile_gate(
        evidence, profile="real-desktop", min_passed=1, current_git_sha=evidence["git_sha"]
    )
    assert gate.passed is False


def test_real_desktop_positive_path_requires_both_opt_in_and_consent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(REAL_DESKTOP_ENV, raising=False)
    monkeypatch.delenv(REAL_DESKTOP_CONSENT_ENV, raising=False)
    test_file = _write_test(
        tmp_path,
        "import os\n\n"
        "def test_real_desktop_flags_are_explicit():\n"
        "    assert os.environ.get('ONCE_REAL_DESKTOP') == '1'\n"
        "    assert os.environ.get('ONCE_QA_REAL_DESKTOP_CONSENT') == '1'\n",
    )
    # Consent alone without the shell opt-in is still blocked.
    no_shell_opt_in = run_suite(
        _spec(name="real-desktop", test_path=test_file, requires_real_desktop=True),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence-blocked",
        environment=_env(),
        git_state_probe=_unchanged_git,
        real_desktop_consent=True,
    )
    assert no_shell_opt_in.evidence["status"] == "BLOCKED"
    monkeypatch.setenv(REAL_DESKTOP_ENV, "1")
    positive = run_suite(
        _spec(name="real-desktop", test_path=test_file, requires_real_desktop=True),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_env(),
        git_state_probe=_unchanged_git,
        real_desktop_consent=True,
    )
    evidence = positive.evidence
    assert evidence["status"] == "PASSED"
    assert evidence["real_desktop_status"] == "PASSED"
    assert evidence["real_desktop_opt_in"] is True
    gate = evaluate_profile_gate(
        evidence, profile="real-desktop", min_passed=1, current_git_sha=evidence["git_sha"]
    )
    assert gate.passed is True


def test_cli_invalid_profile_returns_error_without_evidence(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    evidence_dir = tmp_path / "evidence"
    code = main(
        [
            "--repo-root",
            str(tmp_path),
            "--evidence-dir",
            str(evidence_dir),
            "run",
            "--profile",
            "does-not-exist",
        ]
    )
    assert code == 2
    assert "Unknown QA profile" in capsys.readouterr().err
    assert not evidence_dir.exists()


def test_cli_blocked_real_desktop_returns_not_verified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(REAL_DESKTOP_ENV, raising=False)
    monkeypatch.delenv(REAL_DESKTOP_CONSENT_ENV, raising=False)
    evidence_dir = tmp_path / "evidence"
    code = main(
        [
            "--repo-root",
            str(tmp_path),
            "--evidence-dir",
            str(evidence_dir),
            "run",
            "--profile",
            "real-desktop",
        ]
    )
    assert code == 2
    latest = latest_evidence_by_profile(evidence_dir)
    assert latest["real-desktop"]["status"] == "BLOCKED"
    assert latest["real-desktop"]["real_desktop_status"] == "BLOCKED"


def test_evidence_round_trip_validation_and_atomic_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    evidence = _evidence("fast")
    parsed = evidence_from_dict(evidence)
    assert parsed.profile == "fast"
    assert parsed.counts.passed == 10
    assert evidence_to_dict(parsed)["run_id"] == "run-1"

    with pytest.raises(ValueError, match="missing keys"):
        evidence_from_dict({"schema_version": SCHEMA_VERSION})
    with pytest.raises(ValueError, match="unsupported"):
        evidence_from_dict({**evidence, "schema_version": 99})

    path = tmp_path / "atomic.txt"
    path.write_text("previous", encoding="utf-8")

    def fail_replace(*args: object, **kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("pathlib.Path.replace", fail_replace)
    with pytest.raises(OSError, match="disk full"):
        atomic_write_text(path, "new")
    assert path.read_text(encoding="utf-8") == "previous"
    assert list(tmp_path.glob(".*.tmp")) == []


def test_gates_reject_insufficient_evidence() -> None:
    base = _evidence("fast")
    assert (
        evaluate_profile_gate(
            base, profile="fast", min_passed=10, current_git_sha=base["git_sha"]
        ).passed
        is True
    )

    cases = [
        _evidence("fast", status=Status.FAILED, exit_code=1, failed=1),
        _evidence(
            "fast",
            status=Status.SKIPPED,
            skipped=1,
            passed=0,
            failure_class=FailureClass.EXPLICIT_SKIP,
        ),
        _evidence("fast", passed=0),
        _evidence("fast", sha="UNKNOWN"),
        _evidence(
            "fast",
            real_status=RealDesktopStatus.PASSED,
            opt_in=True,
            passed=10,
        ),
    ]
    for evidence in cases:
        assert (
            evaluate_profile_gate(
                evidence, profile="fast", min_passed=10, current_git_sha=evidence["git_sha"]
            ).passed
            is False
        )

    extended_without_coverage = _evidence("extended")
    result = evaluate_profile_gate(
        extended_without_coverage,
        profile="extended",
        min_passed=1,
        current_git_sha=extended_without_coverage["git_sha"],
    )
    assert result.passed is False
    assert any("coverage_present" in reason for reason in result.reasons)

    low_coverage = CoverageSummary(
        total_percent=88.0,
        statements=4234,
        missing=500,
        packages={"engine": 89.9, "storage": 90.9, "controller": 86.5},
    )
    low = evaluate_profile_gate(
        _evidence("extended", coverage=low_coverage),
        profile="extended",
        current_git_sha="a" * 40,
    )
    assert low.passed is False
    assert any("coverage_total" in reason for reason in low.reasons)

    good = evaluate_profile_gate(
        _evidence("extended", coverage=_full_coverage()),
        profile="extended",
        min_passed=1,
        current_git_sha="a" * 40,
    )
    assert good.passed is True

    below_baseline = evaluate_profile_gate(
        _evidence("extended", coverage=_full_coverage(), passed=10),
        profile="extended",
        current_git_sha="a" * 40,
    )
    assert below_baseline.passed is False
    assert any("enough_passed_tests" in reason for reason in below_baseline.reasons)

    blocked_desktop = _evidence(
        "real-desktop",
        status=Status.BLOCKED,
        failure_class=FailureClass.UNAVAILABLE_CAPABILITY,
        real_status=RealDesktopStatus.BLOCKED,
        exit_code=None,
        passed=0,
    )
    assert (
        evaluate_profile_gate(
            blocked_desktop, profile="real-desktop", current_git_sha="a" * 40
        ).passed
        is False
    )
    passed_desktop = _evidence(
        "real-desktop",
        passed=4,
        real_status=RealDesktopStatus.PASSED,
        opt_in=True,
    )
    assert (
        evaluate_profile_gate(
            passed_desktop, profile="real-desktop", current_git_sha="a" * 40
        ).passed
        is True
    )


def test_release_gate_requires_every_profile_real_desktop_and_same_sha() -> None:
    sha = "a" * 40
    evidence_by_profile: dict[str, dict[str, Any] | None] = {
        "fast": _evidence("fast", sha=sha, passed=1000),
        "integration": _evidence("integration", sha=sha, passed=1000),
        "safety": _evidence("safety", sha=sha, passed=1000),
        "extended": _evidence("extended", sha=sha, passed=10000, coverage=_full_coverage()),
        "real-desktop": None,
    }
    missing_desktop = evaluate_release_gate(
        evidence_by_profile, current_git_sha=sha, current_git_dirty=False
    )
    assert missing_desktop.passed is False
    assert missing_desktop.status is Status.NOT_VERIFIED
    assert any("evidence_real-desktop" in reason for reason in missing_desktop.reasons)

    evidence_by_profile["real-desktop"] = _evidence(
        "real-desktop",
        sha=sha,
        passed=4,
        real_status=RealDesktopStatus.PASSED,
        opt_in=True,
    )
    ready = evaluate_release_gate(evidence_by_profile, current_git_sha=sha, current_git_dirty=False)
    assert ready.passed is True
    assert ready.status is Status.PASSED

    wrong_sha = dict(evidence_by_profile)
    wrong_sha["fast"] = _evidence("fast", sha="b" * 40, passed=1000)
    stale = evaluate_release_gate(wrong_sha, current_git_sha=sha, current_git_dirty=False)
    assert stale.passed is False
    assert stale.status is Status.NOT_VERIFIED

    dirty = dict(evidence_by_profile)
    dirty["safety"] = _evidence("safety", sha=sha, passed=1000, dirty=True)
    dirty_result = evaluate_release_gate(dirty, current_git_sha=sha, current_git_dirty=False)
    assert dirty_result.passed is False
    assert dirty_result.status is Status.NOT_VERIFIED

    failed_desktop = dict(evidence_by_profile)
    failed_desktop["real-desktop"] = _evidence(
        "real-desktop",
        sha=sha,
        status=Status.BLOCKED,
        failure_class=FailureClass.UNAVAILABLE_CAPABILITY,
        real_status=RealDesktopStatus.BLOCKED,
        exit_code=None,
        passed=0,
    )
    blocked = evaluate_release_gate(failed_desktop, current_git_sha=sha, current_git_dirty=False)
    assert blocked.passed is False
    assert blocked.status is Status.NOT_VERIFIED


def test_summary_reporting_marks_release_not_verified_without_desktop(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "evidence"
    test_file = _write_test(tmp_path, "def test_ok():\n    assert True\n")
    result = run_suite(
        _spec(name="fast", test_path=test_file),
        repo_root=tmp_path,
        evidence_dir=evidence_dir,
        environment=_env(),
        git_state_probe=_unchanged_git,
    )
    assert result.evidence["status"] == "PASSED"
    blocked_desktop = _evidence(
        "real-desktop",
        status=Status.BLOCKED,
        failure_class=FailureClass.UNAVAILABLE_CAPABILITY,
        real_status=RealDesktopStatus.BLOCKED,
        exit_code=None,
        passed=0,
        run_id="blocked-1",
    )
    (evidence_dir / "real-desktop-blocked-1.evidence.json").write_text(
        json.dumps(blocked_desktop, indent=2, sort_keys=True), encoding="utf-8"
    )
    summary = write_summary(evidence_dir)
    assert summary["profiles"]["fast"]["status"] == "PASSED"
    assert summary["profiles"]["real-desktop"]["status"] == "BLOCKED"
    assert summary["release"]["passed"] is False
    assert summary["release"]["status"] == "NOT_VERIFIED"
    markdown = render_markdown(summary)
    assert "Once QA summary" in markdown
    assert "| fast | PASSED |" in markdown
    assert "Release gate: NOT_VERIFIED" in markdown
    assert (evidence_dir / "summary.json").is_file()
    assert (evidence_dir / "summary.md").read_text(encoding="utf-8") == markdown


def test_redaction_and_run_id_helpers() -> None:
    text = "Authorization: Bearer abc.def.ghi api_key=s3cr3t-value alice@example.com"
    redacted = redact_text(text)
    assert "abc.def.ghi" not in redacted
    assert "s3cr3t-value" not in redacted
    assert "alice@example.com" not in redacted
    first_run_id = new_run_id()
    second_run_id = new_run_id()
    assert first_run_id != second_run_id
