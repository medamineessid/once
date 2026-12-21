"""Unified runner for QA profiles with structured evidence."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from qa.environment import (
    REAL_DESKTOP_CONSENT_ENV,
    REAL_DESKTOP_ENV,
    collect_environment,
    collect_git_info,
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
    parse_evidence_timestamp,
    validate_evidence,
)
from qa.profiles import (
    PROFILES,
    RELEASE_MEMBERS,
    REQUIRED_RELEASE_PROFILES,
    SuiteSpec,
    get_profile,
)

DEFAULT_TIMEOUT_SECONDS = 1800
DEFAULT_EVIDENCE_DIR = Path("qa-evidence")
MAX_FUTURE_SKEW = timedelta(minutes=5)


class GitAttributionError(RuntimeError):
    """Raised when Git attribution fails before valid evidence can be built."""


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
    git_state_probe: Callable[[], dict[str, Any]] | None = None,
) -> SuiteRunResult:
    """Run one suite, always writing evidence even for blocked/interrupted runs.

    ``environment`` may be injected by tests; production callers leave it None
    and the runner captures the real OS/Python/Git environment. When the real
    environment is used, Git state is captured again after the suite so a
    mid-run change cannot be attributed to the starting commit.
    """
    repo_root = Path(repo_root).resolve()
    evidence_dir = Path(evidence_dir)
    if not evidence_dir.is_absolute():
        evidence_dir = repo_root / evidence_dir
    evidence_dir.mkdir(parents=True, exist_ok=True)
    actual_run_id = run_id or new_run_id()
    started_at = _utc_now()
    start_monotonic = time.monotonic()
    injected_environment = environment is not None
    if injected_environment:
        environment = dict(environment)  # type: ignore[arg-type]
    else:
        try:
            environment = collect_environment(repo_root)
        except Exception as error:
            raise GitAttributionError(
                f"Pre-run Git attribution failed: {type(error).__name__}: {error}"
            ) from error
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
    git_after_values: tuple[str | None, str | None, bool | None] = (None, None, None)
    attribution_error: str | None = None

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

            git_after: dict[str, Any] | None = None
            try:
                if git_state_probe is not None:
                    git_after = dict(git_state_probe())
                elif not injected_environment:
                    git_after = collect_git_info(repo_root)
            except Exception as error:
                attribution_error = (
                    f"Post-run Git attribution failed: {type(error).__name__}: {error}"
                )
            if git_after is not None:
                after_sha = git_after.get("git_sha")
                after_branch = git_after.get("git_branch")
                after_dirty = git_after.get("git_dirty")
                if (
                    not isinstance(after_sha, str)
                    or not after_sha
                    or not isinstance(after_branch, str)
                    or not after_branch
                    or not isinstance(after_dirty, bool)
                ):
                    attribution_error = (
                        "Post-run Git attribution returned incomplete values: "
                        f"sha={after_sha!r}, branch={after_branch!r}, dirty={after_dirty!r}"
                    )
                else:
                    git_after_values = (after_sha, after_branch, after_dirty)

            before_sha = str(environment.get("git_sha") or "UNKNOWN")
            before_branch = str(environment.get("git_branch") or "UNKNOWN")
            before_dirty = environment.get("git_dirty")
            after_known = git_after_values[0] is not None
            changed = after_known and git_after_values != (
                before_sha,
                before_branch,
                before_dirty,
            )
            incomplete = (
                attribution_error is not None
                or not after_known
                or not isinstance(before_dirty, bool)
                or before_sha == "UNKNOWN"
                or before_branch == "UNKNOWN"
            )
            if incomplete or changed:
                original_status = status
                original_failure = failure_class
                detail = attribution_error or (
                    "Git state changed while the suite ran: "
                    f"before=(sha={before_sha!r}, branch={before_branch!r}, "
                    f"dirty={before_dirty!r}), "
                    f"after=(sha={git_after_values[0]!r}, "
                    f"branch={git_after_values[1]!r}, dirty={git_after_values[2]!r})."
                )
                notes.append(
                    f"{detail} Original suite outcome: {original_status.value} "
                    f"({counts.passed} passed, {counts.failed} failed, "
                    f"{counts.errors} errors, {counts.skipped} skipped, "
                    f"failure_class={original_failure.value})."
                )
                if original_status is Status.PASSED and not interrupted and not timed_out:
                    status = Status.NOT_VERIFIED
                    failure_class = FailureClass.ENVIRONMENT
                if spec.requires_real_desktop and desktop_status is RealDesktopStatus.PASSED:
                    desktop_status = RealDesktopStatus.FAILED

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
        git_sha_after=git_after_values[0],
        git_branch_after=git_after_values[1],
        git_dirty_after=git_after_values[2],
        git_attribution_error=attribution_error,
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


def _profile_from_filename(name: str) -> str | None:
    stem = name[: -len(".evidence.json")] if name.endswith(".evidence.json") else name
    for profile in sorted(PROFILES, key=len, reverse=True):
        if stem == profile or stem.startswith(f"{profile}-"):
            return profile
    return None


def _invalid_evidence_marker(profile: str, problems: list[str]) -> dict[str, Any]:
    return {
        "schema_version": None,
        "run_id": None,
        "profile": profile,
        "suite": profile,
        "status": Status.NOT_VERIFIED.value,
        "failure_class": FailureClass.TEST.value,
        "interrupted": False,
        "timed_out": False,
        "exit_code": None,
        "command": [],
        "started_at": "",
        "finished_at": "",
        "duration_seconds": 0.0,
        "git_sha": "",
        "git_branch": "",
        "git_dirty": None,
        "environment": {},
        "counts": {},
        "coverage": None,
        "failures": [],
        "output_tail": "",
        "real_desktop_status": RealDesktopStatus.NOT_VERIFIED.value,
        "real_desktop_opt_in": False,
        "artifacts": {},
        "notes": list(problems),
        "_validation_errors": list(problems),
    }


def latest_evidence_by_profile(evidence_dir: Path | str) -> dict[str, dict[str, Any]]:
    """Load the newest valid evidence file per profile from ``evidence_dir``.

    Selection policy, deliberately fail-closed:

    - every record is structurally validated first;
    - timestamps are parsed as timezone-aware datetimes and ranked
      chronologically, with the filename as a deterministic tie-break;
    - timestamps more than five minutes in the future are rejected;
    - a profile with any unreadable, invalid, duplicated or future-dated
      record is reported as an invalid NOT_VERIFIED marker instead of falling
      back to an older passing record.
    """
    directory = Path(evidence_dir)
    if not directory.is_dir():
        return {}
    now = datetime.now(UTC)
    valid: dict[str, tuple[datetime, str, dict[str, Any]]] = {}
    invalid: dict[str, list[str]] = {}
    run_id_files: dict[str, list[tuple[str, str]]] = {}

    for path in sorted(directory.glob("*.evidence.json")):
        filename_profile = _profile_from_filename(path.name)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            if filename_profile:
                invalid.setdefault(filename_profile, []).append(
                    f"{path.name}: unreadable evidence JSON ({error})"
                )
            continue
        if not isinstance(data, dict):
            if filename_profile:
                invalid.setdefault(filename_profile, []).append(
                    f"{path.name}: evidence is not a JSON object"
                )
            continue
        data_profile = str(data.get("profile", "")).strip()
        if filename_profile is None:
            if data_profile:
                run_id = str(data.get("run_id", "")).strip()
                if run_id:
                    run_id_files.setdefault(run_id, []).append((path.name, data_profile))
                invalid.setdefault(data_profile, []).append(
                    f"{path.name}: filename does not begin with a known QA profile name"
                )
            continue
        profile = data_profile or filename_profile
        if not profile:
            continue
        problems = list(validate_evidence(data))
        if filename_profile != profile:
            problems.append(
                f"filename profile {filename_profile!r} does not match evidence profile {profile!r}"
            )
            invalid.setdefault(filename_profile, []).append(
                f"{path.name}: filename profile disagrees with evidence profile {profile!r}"
            )
        finished = parse_evidence_timestamp(data.get("finished_at"))
        if finished is None:
            problems.append("finished_at is not a valid timezone-aware timestamp")
        elif finished > now + MAX_FUTURE_SKEW:
            problems.append(f"finished_at is in the future: {finished.isoformat()}")
        run_id = str(data.get("run_id", "")).strip()
        if run_id:
            run_id_files.setdefault(run_id, []).append((path.name, profile))
        if problems:
            invalid.setdefault(profile, []).append(f"{path.name}: {'; '.join(problems)}")
            continue
        if finished is None:  # defensive: already recorded as a problem above
            continue
        key = (finished, path.name)
        previous = valid.get(profile)
        if previous is None or key > (previous[0], previous[1]):
            valid[profile] = (finished, path.name, data)

    for run_id, entries in run_id_files.items():
        if len(entries) > 1:
            files = ", ".join(name for name, _profile in entries)
            for _name, profile in entries:
                invalid.setdefault(profile, []).append(
                    f"run_id {run_id!r} appears in multiple evidence files: {files}"
                )

    result = {profile: item[2] for profile, item in valid.items()}
    for profile, problems in invalid.items():
        result[profile] = _invalid_evidence_marker(profile, problems)
    return result


def write_summary(
    evidence_dir: Path | str,
    *,
    current_git_sha: str | None = None,
    current_git_dirty: bool | None = None,
    allow_stale: bool = False,
) -> dict[str, Any]:
    """Write summary JSON/Markdown and return the summary mapping.

    Unless ``allow_stale`` is set, the release gate also requires the evidence
    to come from ``current_git_sha`` and from a clean working tree.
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
                latest[profile],
                profile=profile,
                current_git_sha=current_git_sha,
                allow_stale=allow_stale,
            ).to_dict()
    release = evaluate_release_gate(
        latest,
        current_git_sha=current_git_sha,
        current_git_dirty=current_git_dirty,
        allow_stale=allow_stale,
    )
    summary = {
        "generated_at": _utc_now(),
        "evidence_dir": str(directory),
        "current_git_sha": current_git_sha,
        "current_git_dirty": current_git_dirty,
        "allow_stale": allow_stale,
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
    "GitAttributionError",
    "SuiteRunResult",
    "build_pytest_command",
    "child_environment",
    "latest_evidence_by_profile",
    "new_run_id",
    "run_profile",
    "run_suite",
    "write_summary",
]
