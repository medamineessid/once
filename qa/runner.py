"""Unified runner for QA profiles with structured evidence."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from qa.environment import (
    REAL_DESKTOP_CONSENT_ENV,
    REAL_DESKTOP_ENV,
    collect_environment,
    validate_environment,
)
from qa.evidence import (
    atomic_write_text,
    bounded_tail,
    build_evidence,
    interpret_outcome,
    parse_coverage_json,
    parse_junit,
    write_evidence_json,
)
from qa.models import (
    Counts,
    CoverageSummary,
    FailureClass,
    RealDesktopStatus,
    Status,
)
from qa.profiles import (
    RELEASE_MEMBERS,
    REQUIRED_RELEASE_PROFILES,
    SuiteSpec,
    get_profile,
)

DEFAULT_TIMEOUT_SECONDS = 1800
DEFAULT_EVIDENCE_DIR = Path("qa-evidence")


@dataclass(frozen=True)
class SuiteRunResult:
    """Returned evidence plus the paths written for one suite run."""

    evidence: dict[str, Any]
    evidence_path: Path
    junit_path: Path | None
    coverage_path: Path | None


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def new_run_id() -> str:
    """Return a unique, sortable run identifier."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def build_pytest_command(
    spec: SuiteSpec,
    *,
    junit_path: Path,
    coverage_path: Path | None,
    extra_args: tuple[str, ...] = (),
    python_executable: str | None = None,
) -> list[str]:
    """Build the exact pytest command recorded in evidence."""
    command = [
        python_executable or sys.executable,
        "-m",
        "pytest",
        "-q",
        *spec.pytest_args,
        *extra_args,
        f"--junitxml={junit_path}",
    ]
    if spec.coverage:
        command.extend(
            (
                "--cov=engine",
                "--cov=storage",
                "--cov=controller",
                "--cov-precision=2",
                "--cov-report=term-missing",
                f"--cov-report=json:{coverage_path}",
            )
        )
    return command


def child_environment(
    *,
    requires_real_desktop: bool,
    real_desktop_consent: bool,
    run_id: str,
) -> dict[str, str]:
    """Build the child environment, enforcing desktop opt-in boundaries."""
    environment = dict(os.environ)
    environment["PYTHONHASHSEED"] = "0"
    environment["PYTHONIOENCODING"] = "utf-8"
    environment["QT_QPA_PLATFORM"] = "offscreen"
    environment["ONCE_QA_RUN_ID"] = run_id
    environment["ONCE_QA_SEED"] = "1337"
    if requires_real_desktop:
        # The caller explicitly asked for the real-desktop profile. The runner
        # still requires both the legacy opt-in flag and explicit QA consent.
        environment.pop(REAL_DESKTOP_ENV, None)
        environment.pop(REAL_DESKTOP_CONSENT_ENV, None)
        if real_desktop_consent:
            environment[REAL_DESKTOP_ENV] = "1"
            environment[REAL_DESKTOP_CONSENT_ENV] = "1"
    else:
        # Non-desktop profiles can never run real-desktop tests by leakage.
        environment.pop(REAL_DESKTOP_ENV, None)
        environment.pop(REAL_DESKTOP_CONSENT_ENV, None)
    return environment


def _desktop_blocker(
    spec: SuiteSpec,
    *,
    environment: dict[str, Any],
    real_desktop_consent: bool,
) -> list[str]:
    if not spec.requires_real_desktop:
        return []
    return validate_environment(
        environment,
        requires_real_desktop=True,
        real_desktop_consent=real_desktop_consent,
    )


def run_suite(
    spec: SuiteSpec,
    *,
    repo_root: Path | str,
    evidence_dir: Path | str = DEFAULT_EVIDENCE_DIR,
    environment: dict[str, Any] | None = None,
    real_desktop_consent: bool = False,
    timeout_seconds: int | None = None,
    extra_pytest_args: tuple[str, ...] = (),
    python_executable: str | None = None,
    run_id: str | None = None,
) -> SuiteRunResult:
    """Run one suite, always writing evidence even for blocked/interrupted runs.

    ``environment`` may be injected by tests; production callers leave it None
    and the runner captures the real OS/Python/Git environment.
    """
    repo_root = Path(repo_root).resolve()
    evidence_dir = Path(evidence_dir)
    if not evidence_dir.is_absolute():
        evidence_dir = repo_root / evidence_dir
    evidence_dir.mkdir(parents=True, exist_ok=True)
    actual_run_id = run_id or new_run_id()
    started_at = _utc_now()
    start_monotonic = time.monotonic()
    environment = dict(environment) if environment is not None else collect_environment(repo_root)
    # A child opt-in flag must match explicit consent and the shell opt-in.
    # Non-desktop profiles always report opt-in as false.
    ambient_opt_in = os.environ.get(REAL_DESKTOP_ENV) == "1"
    environment["real_desktop_opt_in"] = bool(
        spec.requires_real_desktop and real_desktop_consent and ambient_opt_in
    )
    if not spec.requires_real_desktop:
        environment["real_desktop_opt_in"] = False
    effective_timeout = timeout_seconds if timeout_seconds is not None else spec.timeout_seconds

    junit_path = evidence_dir / f"{spec.name}-{actual_run_id}.junit.xml"
    coverage_path = (
        evidence_dir / f"{spec.name}-{actual_run_id}.coverage.json" if spec.coverage else None
    )
    evidence_path = evidence_dir / f"{spec.name}-{actual_run_id}.evidence.json"

    counts = Counts()
    failures = ()
    coverage: CoverageSummary | None = None
    exit_code: int | None = None
    interrupted = False
    timed_out = False
    notes: list[str] = []
    output_tail = ""
    command: list[str] = []
    desktop_status = RealDesktopStatus.NOT_REQUESTED

    blockers = _desktop_blocker(
        spec,
        environment=environment,
        real_desktop_consent=real_desktop_consent,
    )
    if spec.requires_real_desktop and blockers:
        status = Status.BLOCKED
        failure_class = FailureClass.UNAVAILABLE_CAPABILITY
        desktop_status = RealDesktopStatus.BLOCKED
        notes.extend(blockers)
    else:
        env_blockers = validate_environment(environment)
        if env_blockers:
            status = Status.BLOCKED
            failure_class = FailureClass.ENVIRONMENT
            desktop_status = (
                RealDesktopStatus.BLOCKED if spec.requires_real_desktop else desktop_status
            )
            notes.extend(env_blockers)
        else:
            command = build_pytest_command(
                spec,
                junit_path=junit_path,
                coverage_path=coverage_path,
                extra_args=extra_pytest_args,
                python_executable=python_executable,
            )
            child_env = child_environment(
                requires_real_desktop=spec.requires_real_desktop,
                real_desktop_consent=real_desktop_consent,
                run_id=actual_run_id,
            )
            try:
                completed = subprocess.run(  # noqa: S603 - fixed argv, no shell
                    command,
                    cwd=repo_root,
                    env=child_env,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=effective_timeout,
                    check=False,
                )
                exit_code = completed.returncode
                output_tail = bounded_tail(f"{completed.stdout}\n{completed.stderr}".strip())
            except subprocess.TimeoutExpired as error:
                timed_out = True
                exit_code = None
                partial = ""
                for stream in (error.stdout, error.stderr):
                    if isinstance(stream, bytes):
                        partial += stream.decode("utf-8", errors="replace")
                    elif isinstance(stream, str):
                        partial += stream
                output_tail = bounded_tail(partial)
                notes.append(f"Suite exceeded its {effective_timeout}s timeout and was stopped.")
            except KeyboardInterrupt:
                interrupted = True
                exit_code = None
                notes.append("QA runner was interrupted before the suite completed.")
            except OSError as error:
                exit_code = None
                notes.append(f"Could not start pytest: {error}")
                status = Status.BLOCKED
                failure_class = FailureClass.ENVIRONMENT
                if spec.requires_real_desktop:
                    desktop_status = RealDesktopStatus.BLOCKED
                esc = _utc_now()
                evidence = build_evidence(
                    run_id=actual_run_id,
                    profile=spec.name,
                    suite=spec.name,
                    status=status,
                    failure_class=failure_class,
                    interrupted=False,
                    timed_out=False,
                    exit_code=None,
                    command=command,
                    started_at=started_at,
                    finished_at=esc,
                    duration_seconds=time.monotonic() - start_monotonic,
                    environment=environment,
                    counts=counts,
                    coverage=None,
                    failures=(),
                    output_tail=output_tail,
                    real_desktop_status=desktop_status,
                    real_desktop_opt_in=bool(environment.get("real_desktop_opt_in", False)),
                    artifacts={},
                    notes=notes,
                )
                write_evidence_json(evidence_path, evidence)
                return SuiteRunResult(evidence, evidence_path, None, None)

            if junit_path.is_file():
                try:
                    counts, failures = parse_junit(junit_path)
                except (OSError, ValueError) as error:
                    notes.append(f"Could not parse JUnit XML: {error}")
            if coverage_path is not None and coverage_path.is_file():
                try:
                    coverage = parse_coverage_json(coverage_path)
                except (OSError, ValueError, json.JSONDecodeError) as error:
                    notes.append(f"Could not parse coverage JSON: {error}")
            if spec.requires_real_desktop:
                if timed_out or interrupted:
                    desktop_status = RealDesktopStatus.FAILED
                elif exit_code == 0 and counts.skipped == 0 and counts.passed > 0:
                    desktop_status = RealDesktopStatus.PASSED
                else:
                    desktop_status = RealDesktopStatus.FAILED
            status, failure_class, outcome_notes = interpret_outcome(
                exit_code=exit_code,
                counts=counts if junit_path.is_file() else None,
                allow_skips=spec.allow_skips,
                interrupted=interrupted,
                timed_out=timed_out,
            )
            notes.extend(outcome_notes)
            if timed_out or interrupted:
                desktop_status = (
                    RealDesktopStatus.FAILED
                    if spec.requires_real_desktop
                    else RealDesktopStatus.NOT_REQUESTED
                )

    finished_at = _utc_now()
    artifacts: dict[str, str] = {}
    if junit_path.is_file():
        artifacts["junit"] = junit_path.name
    if coverage_path is not None and coverage_path.is_file():
        artifacts["coverage"] = coverage_path.name
    artifacts["evidence"] = evidence_path.name
    evidence = build_evidence(
        run_id=actual_run_id,
        profile=spec.name,
        suite=spec.name,
        status=status,
        failure_class=failure_class,
        interrupted=interrupted,
        timed_out=timed_out,
        exit_code=exit_code,
        command=command,
        started_at=started_at,
        finished_at=finished_at,
        duration_seconds=time.monotonic() - start_monotonic,
        environment=environment,
        counts=counts,
        coverage=coverage,
        failures=failures,
        output_tail=output_tail,
        real_desktop_status=desktop_status,
        real_desktop_opt_in=bool(environment.get("real_desktop_opt_in", False)),
        artifacts=artifacts,
        notes=notes,
    )
    write_evidence_json(evidence_path, evidence)
    if interrupted:
        raise KeyboardInterrupt
    return SuiteRunResult(
        evidence=evidence,
        evidence_path=evidence_path,
        junit_path=junit_path if junit_path.is_file() else None,
        coverage_path=coverage_path if coverage_path and coverage_path.is_file() else None,
    )


def run_profile(
    profile_name: str,
    *,
    repo_root: Path | str,
    evidence_dir: Path | str = DEFAULT_EVIDENCE_DIR,
    real_desktop_consent: bool = False,
    timeout_seconds: int | None = None,
    extra_pytest_args: tuple[str, ...] = (),
    python_executable: str | None = None,
) -> list[SuiteRunResult]:
    """Run a named profile (or the aggregate release profile)."""
    spec = get_profile(profile_name)
    if not spec.is_aggregate:
        return [
            run_suite(
                spec,
                repo_root=repo_root,
                evidence_dir=evidence_dir,
                real_desktop_consent=real_desktop_consent,
                timeout_seconds=timeout_seconds,
                extra_pytest_args=extra_pytest_args,
                python_executable=python_executable,
            )
        ]
    results: list[SuiteRunResult] = []
    for member in RELEASE_MEMBERS:
        results.append(
            run_suite(
                get_profile(member),
                repo_root=repo_root,
                evidence_dir=evidence_dir,
                real_desktop_consent=False,
                timeout_seconds=timeout_seconds,
                extra_pytest_args=extra_pytest_args,
                python_executable=python_executable,
            )
        )
    # The aggregate release profile does not silently enable the desktop lab.
    # It records blocked desktop evidence when explicit consent was not given.
    desktop_spec = get_profile("real-desktop")
    if real_desktop_consent:
        results.append(
            run_suite(
                desktop_spec,
                repo_root=repo_root,
                evidence_dir=evidence_dir,
                real_desktop_consent=True,
                timeout_seconds=timeout_seconds,
                extra_pytest_args=extra_pytest_args,
                python_executable=python_executable,
            )
        )
    else:
        results.append(
            _blocked_evidence_record(
                desktop_spec,
                repo_root=repo_root,
                evidence_dir=evidence_dir,
            )
        )
    return results


def _blocked_evidence_record(
    spec: SuiteSpec,
    *,
    repo_root: Path,
    evidence_dir: Path | str,
) -> SuiteRunResult:
    """Write an explicit blocked record without launching the desktop lab."""
    evidence_dir_path = Path(evidence_dir)
    if not evidence_dir_path.is_absolute():
        evidence_dir_path = repo_root / evidence_dir_path
    run_id = new_run_id()
    started = _utc_now()
    environment = collect_environment(repo_root)
    body = build_evidence(
        run_id=run_id,
        profile=spec.name,
        suite=spec.name,
        status=Status.BLOCKED,
        failure_class=FailureClass.UNAVAILABLE_CAPABILITY,
        interrupted=False,
        timed_out=False,
        exit_code=None,
        command=[],
        started_at=started,
        finished_at=started,
        duration_seconds=0.0,
        environment=environment,
        counts=Counts(),
        coverage=None,
        failures=(),
        output_tail="",
        real_desktop_status=RealDesktopStatus.BLOCKED,
        real_desktop_opt_in=False,
        artifacts={},
        notes=[
            "Real-desktop verification was not requested for this aggregate run. "
            "Run the real-desktop profile explicitly on a Windows desktop with "
            "ONCE_REAL_DESKTOP=1 and explicit QA consent.",
        ],
    )
    path = evidence_dir_path / f"{spec.name}-{run_id}.evidence.json"
    body["artifacts"] = {"evidence": path.name}
    write_evidence_json(path, body)
    return SuiteRunResult(body, path, None, None)


def latest_evidence_by_profile(evidence_dir: Path | str) -> dict[str, dict[str, Any]]:
    """Load the newest valid evidence file per profile from ``evidence_dir``."""
    directory = Path(evidence_dir)
    latest: dict[str, dict[str, Any]] = {}
    if not directory.is_dir():
        return latest
    for path in sorted(directory.glob("*.evidence.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        profile = str(data.get("profile", ""))
        if not profile:
            continue
        previous = latest.get(profile)
        if previous is None or str(data.get("finished_at", "")) >= str(
            previous.get("finished_at", "")
        ):
            latest[profile] = data
    return latest


def write_summary(
    evidence_dir: Path | str, *, current_git_sha: str | None = None
) -> dict[str, Any]:
    """Write summary JSON/Markdown and return the summary mapping.

    When ``current_git_sha`` is supplied, the release gate also requires the
    evidence to come from that exact commit and from a clean working tree.
    """
    from qa.quality_gates import evaluate_profile_gate, evaluate_release_gate
    from qa.reporting import render_markdown

    directory = Path(evidence_dir)
    directory.mkdir(parents=True, exist_ok=True)
    latest = latest_evidence_by_profile(directory)
    gate_results: dict[str, Any] = {}
    for profile in REQUIRED_RELEASE_PROFILES:
        if profile in latest:
            gate_results[profile] = evaluate_profile_gate(
                latest[profile], profile=profile
            ).to_dict()
    release = evaluate_release_gate(latest, current_git_sha=current_git_sha)
    summary = {
        "generated_at": _utc_now(),
        "evidence_dir": str(directory),
        "current_git_sha": current_git_sha,
        "profiles": {
            profile: {
                "run_id": evidence.get("run_id"),
                "status": evidence.get("status"),
                "failure_class": evidence.get("failure_class"),
                "counts": evidence.get("counts"),
                "duration_seconds": evidence.get("duration_seconds"),
                "git_sha": evidence.get("git_sha"),
                "real_desktop_status": evidence.get("real_desktop_status"),
                "coverage": evidence.get("coverage"),
            }
            for profile, evidence in sorted(latest.items())
        },
        "gates": gate_results,
        "release": release.to_dict(),
    }
    atomic_write_text(
        directory / "summary.json",
        json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    )
    atomic_write_text(directory / "summary.md", render_markdown(summary))
    return summary


__all__ = [
    "DEFAULT_EVIDENCE_DIR",
    "SuiteRunResult",
    "build_pytest_command",
    "child_environment",
    "latest_evidence_by_profile",
    "new_run_id",
    "run_profile",
    "run_suite",
    "write_summary",
]
