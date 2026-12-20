"""Typed evidence records shared by the QA runner, gates and reports."""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

SCHEMA_VERSION = 2
#: Schema 1 is legacy evidence that predates post-run Git attribution. It stays
#: readable for historical inspection but cannot qualify for current verification.
SUPPORTED_SCHEMA_VERSIONS = (1, 2)


class Status(StrEnum):
    """Outcome of one verification profile or suite."""

    PASSED = "PASSED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    NOT_RUN = "NOT_RUN"
    BLOCKED = "BLOCKED"
    NOT_VERIFIED = "NOT_VERIFIED"


class FailureClass(StrEnum):
    """Why a profile did not produce a clean pass."""

    NONE = "none"
    PRODUCT = "product"
    TEST = "test"
    ENVIRONMENT = "environment"
    INFRASTRUCTURE = "infrastructure"
    UNAVAILABLE_CAPABILITY = "unavailable_capability"
    EXPLICIT_SKIP = "explicit_skip"


class RealDesktopStatus(StrEnum):
    """Whether real-desktop verification was requested and what it produced."""

    NOT_REQUESTED = "NOT_REQUESTED"
    BLOCKED = "BLOCKED"
    PASSED = "PASSED"
    FAILED = "FAILED"
    NOT_VERIFIED = "NOT_VERIFIED"


@dataclass(frozen=True)
class Counts:
    """Test counts as parsed from JUnit XML; skipped is never added to passed."""

    total: int = 0
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0

    def to_dict(self) -> dict[str, int]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Counts:
        return cls(
            total=int(data.get("total", 0)),
            passed=int(data.get("passed", 0)),
            failed=int(data.get("failed", 0)),
            errors=int(data.get("errors", 0)),
            skipped=int(data.get("skipped", 0)),
        )


@dataclass(frozen=True)
class FailureDetail:
    """One redacted, bounded failure record from JUnit XML."""

    nodeid: str
    phase: str
    classification: FailureClass
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "nodeid": self.nodeid,
            "phase": self.phase,
            "classification": self.classification.value,
            "message": self.message,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FailureDetail:
        return cls(
            nodeid=str(data.get("nodeid", "")),
            phase=str(data.get("phase", "")),
            classification=FailureClass(data.get("classification", FailureClass.TEST.value)),
            message=str(data.get("message", "")),
        )


@dataclass(frozen=True)
class CoverageSummary:
    """Measured coverage from pytest-cov's JSON report."""

    total_percent: float
    statements: int
    missing: int
    packages: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_percent": self.total_percent,
            "statements": self.statements,
            "missing": self.missing,
            "packages": dict(sorted(self.packages.items())),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CoverageSummary:
        return cls(
            total_percent=float(data.get("total_percent", 0.0)),
            statements=int(data.get("statements", 0)),
            missing=int(data.get("missing", 0)),
            packages={
                str(name): float(value) for name, value in dict(data.get("packages", {})).items()
            },
        )


@dataclass(frozen=True)
class SuiteEvidence:
    """Machine-readable evidence for one suite execution."""

    schema_version: int
    run_id: str
    profile: str
    suite: str
    status: Status
    failure_class: FailureClass
    interrupted: bool
    timed_out: bool
    exit_code: int | None
    command: tuple[str, ...]
    started_at: str
    finished_at: str
    duration_seconds: float
    git_sha: str
    git_branch: str
    git_dirty: bool
    environment: dict[str, Any]
    counts: Counts
    coverage: CoverageSummary | None
    failures: tuple[FailureDetail, ...]
    output_tail: str
    real_desktop_status: RealDesktopStatus
    real_desktop_opt_in: bool
    artifacts: dict[str, str]
    notes: tuple[str, ...]
    git_sha_after: str | None = None
    git_branch_after: str | None = None
    git_dirty_after: bool | None = None
    git_attribution_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return evidence_to_dict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SuiteEvidence:
        return evidence_from_dict(data)


def evidence_to_dict(evidence: SuiteEvidence) -> dict[str, Any]:
    """Convert evidence to JSON-safe primitives with stable key ordering."""
    return {
        "schema_version": evidence.schema_version,
        "run_id": evidence.run_id,
        "profile": evidence.profile,
        "suite": evidence.suite,
        "status": evidence.status.value,
        "failure_class": evidence.failure_class.value,
        "interrupted": evidence.interrupted,
        "timed_out": evidence.timed_out,
        "exit_code": evidence.exit_code,
        "command": list(evidence.command),
        "started_at": evidence.started_at,
        "finished_at": evidence.finished_at,
        "duration_seconds": round(evidence.duration_seconds, 3),
        "git_sha": evidence.git_sha,
        "git_branch": evidence.git_branch,
        "git_dirty": evidence.git_dirty,
        "environment": evidence.environment,
        "counts": evidence.counts.to_dict(),
        "coverage": None if evidence.coverage is None else evidence.coverage.to_dict(),
        "failures": [failure.to_dict() for failure in evidence.failures],
        "output_tail": evidence.output_tail,
        "real_desktop_status": evidence.real_desktop_status.value,
        "real_desktop_opt_in": evidence.real_desktop_opt_in,
        "artifacts": evidence.artifacts,
        "notes": list(evidence.notes),
        "git_sha_after": evidence.git_sha_after,
        "git_branch_after": evidence.git_branch_after,
        "git_dirty_after": evidence.git_dirty_after,
        "git_attribution_error": evidence.git_attribution_error,
    }


_SHA_PATTERN = re.compile(r"^[0-9a-fA-F]{40}$")

EVIDENCE_REQUIRED_KEYS: tuple[str, ...] = (
    "schema_version",
    "run_id",
    "profile",
    "suite",
    "status",
    "failure_class",
    "interrupted",
    "timed_out",
    "exit_code",
    "command",
    "started_at",
    "finished_at",
    "duration_seconds",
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
    "artifacts",
    "notes",
)


def is_full_git_sha(value: object) -> bool:
    """True only for a complete 40-character hexadecimal commit SHA."""
    return isinstance(value, str) and bool(_SHA_PATTERN.match(value))


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def parse_evidence_timestamp(value: object) -> datetime | None:
    """Parse a timezone-aware ISO timestamp, or return None."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def validate_evidence(data: object) -> tuple[str, ...]:
    """Return every structural or semantic problem in one evidence mapping.

    An empty tuple means the mapping is complete and internally consistent.
    Missing safety fields are never filled with permissive defaults here.
    """
    if not isinstance(data, dict):
        return ("evidence must be a JSON object",)
    problems: list[str] = []
    missing = [key for key in EVIDENCE_REQUIRED_KEYS if key not in data]
    if missing:
        problems.append("missing keys: " + ", ".join(missing))

    schema = data.get("schema_version")
    if schema is not None and (not _is_int(schema) or schema not in SUPPORTED_SCHEMA_VERSIONS):
        problems.append(f"unsupported schema_version: {schema!r}")

    for key in ("run_id", "profile", "suite", "git_branch"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{key} must be a non-empty string")

    profile = data.get("profile")
    suite = data.get("suite")
    if isinstance(profile, str) and isinstance(suite, str) and profile != suite:
        problems.append(f"profile/suite mismatch: profile={profile!r}, suite={suite!r}")

    git_sha = data.get("git_sha")
    if not isinstance(git_sha, str) or not git_sha:
        problems.append("git_sha must be a non-empty string")
    elif git_sha != "UNKNOWN" and not is_full_git_sha(git_sha):
        problems.append(f"git_sha must be a full 40-character SHA or UNKNOWN: {git_sha!r}")
    dirty_value = data.get("git_dirty")
    if not isinstance(dirty_value, bool) and dirty_value is not None:
        problems.append("git_dirty must be a boolean or null")
    if not isinstance(data.get("environment"), dict):
        problems.append("environment must be an object")

    duration = data.get("duration_seconds")
    if not _is_finite_number(duration) or float(duration) < 0:
        problems.append("duration_seconds must be a finite non-negative number")

    started = parse_evidence_timestamp(data.get("started_at"))
    finished = parse_evidence_timestamp(data.get("finished_at"))
    if started is None:
        problems.append("started_at must be a timezone-aware ISO timestamp")
    if finished is None:
        problems.append("finished_at must be a timezone-aware ISO timestamp")
    if started is not None and finished is not None and finished < started:
        problems.append("finished_at is before started_at")

    status_value = data.get("status")
    try:
        status: Status | None = Status(status_value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        status = None
        problems.append(f"unknown status: {status_value!r}")
    failure_value = data.get("failure_class")
    try:
        failure_class: FailureClass | None = FailureClass(failure_value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        failure_class = None
        problems.append(f"unknown failure_class: {failure_value!r}")

    interrupted = data.get("interrupted")
    timed_out = data.get("timed_out")
    if not isinstance(interrupted, bool):
        problems.append("interrupted must be a boolean")
    if not isinstance(timed_out, bool):
        problems.append("timed_out must be a boolean")
    exit_code = data.get("exit_code")
    if exit_code is not None and not _is_int(exit_code):
        problems.append("exit_code must be an integer or null")

    counts_value = data.get("counts")
    counts: dict[str, int] | None = None
    if not isinstance(counts_value, dict):
        problems.append("counts must be an object")
    else:
        values: dict[str, int] = {}
        for key in ("total", "passed", "failed", "errors", "skipped"):
            item = counts_value.get(key)
            if not _is_int(item) or int(item) < 0:  # type: ignore[arg-type]
                problems.append(f"counts.{key} must be a non-negative integer")
            else:
                values[key] = int(item)
        if len(values) == 5:
            counts = values
            if (
                values["total"]
                != values["passed"] + values["failed"] + values["errors"] + values["skipped"]
            ):
                problems.append("counts.total must equal passed+failed+errors+skipped")

    command = data.get("command")
    if not isinstance(command, (list, tuple)) or not all(
        isinstance(part, str) and part for part in command
    ):
        problems.append("command must be a list of non-empty strings")
    elif not command and not (status in {Status.BLOCKED, Status.NOT_RUN} and exit_code is None):
        problems.append(
            "command may be empty only for a BLOCKED/NOT_RUN record without an exit code"
        )

    if status is not None and failure_class is not None and counts is not None:
        if status is Status.PASSED:
            if exit_code != 0:
                problems.append("PASSED evidence must have exit_code 0")
            if failure_class is not FailureClass.NONE:
                problems.append("PASSED evidence must have failure_class 'none'")
            if counts["failed"] or counts["errors"] or counts["skipped"]:
                problems.append("PASSED evidence must not contain failed, error or skipped tests")
            if counts["total"] == 0:
                problems.append("PASSED evidence must contain at least one test")
            if interrupted is True or timed_out is True:
                problems.append("PASSED evidence must not be interrupted or timed out")
        elif status is Status.SKIPPED:
            if counts["skipped"] == 0:
                problems.append("SKIPPED evidence must contain at least one skipped test")
            if failure_class is not FailureClass.EXPLICIT_SKIP:
                problems.append("SKIPPED evidence must have failure_class 'explicit_skip'")
        elif status is Status.FAILED and failure_class is FailureClass.NONE:
            problems.append("FAILED evidence must have a non-'none' failure_class")

    if (
        (interrupted is True or timed_out is True)
        and status is not None
        and status is not Status.FAILED
    ):
        problems.append("interrupted/timed_out evidence must have status FAILED")

    desktop_value = data.get("real_desktop_status")
    try:
        desktop: RealDesktopStatus | None = RealDesktopStatus(desktop_value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        desktop = None
        problems.append(f"unknown real_desktop_status: {desktop_value!r}")
    opt_in = data.get("real_desktop_opt_in")
    if not isinstance(opt_in, bool):
        problems.append("real_desktop_opt_in must be a boolean")
    elif desktop is not None:
        if profile == "real-desktop":
            if desktop is RealDesktopStatus.PASSED and not opt_in:
                problems.append("real-desktop PASSED evidence requires real_desktop_opt_in")
            if desktop in {RealDesktopStatus.BLOCKED, RealDesktopStatus.NOT_REQUESTED} and opt_in:
                problems.append(
                    f"real_desktop_opt_in contradicts real_desktop_status {desktop.value!r}"
                )
            if status is Status.PASSED and (desktop is not RealDesktopStatus.PASSED or not opt_in):
                problems.append(
                    "PASSED real-desktop evidence needs PASSED desktop status and opt-in"
                )
        else:
            if desktop is not RealDesktopStatus.NOT_REQUESTED:
                problems.append("non-desktop evidence must not claim real-desktop verification")
            if opt_in:
                problems.append("non-desktop evidence must not report real-desktop opt-in")

    coverage = data.get("coverage")
    if coverage is not None:
        if not isinstance(coverage, dict):
            problems.append("coverage must be an object or null")
        else:
            total = coverage.get("total_percent")
            if not _is_finite_number(total) or not 0 <= float(total) <= 100:  # type: ignore[arg-type]
                problems.append("coverage.total_percent must be a finite percentage 0..100")
            statements = coverage.get("statements")
            missing_lines = coverage.get("missing")
            if not _is_int(statements) or int(statements) < 0:  # type: ignore[arg-type]
                problems.append("coverage.statements must be a non-negative integer")
            if not _is_int(missing_lines) or int(missing_lines) < 0:  # type: ignore[arg-type]
                problems.append("coverage.missing must be a non-negative integer")
            if (
                _is_int(statements)
                and _is_int(missing_lines)
                and int(missing_lines) > int(statements)
            ):  # type: ignore[arg-type]
                problems.append("coverage.missing must not exceed coverage.statements")
            packages = coverage.get("packages")
            if not isinstance(packages, dict):
                problems.append("coverage.packages must be an object")
            else:
                for name, percentage in packages.items():
                    if not isinstance(name, str) or not name:
                        problems.append("coverage.packages keys must be non-empty strings")
                    if not _is_finite_number(percentage) or not 0 <= float(percentage) <= 100:  # type: ignore[arg-type]
                        problems.append(
                            f"coverage.packages[{name!r}] must be a finite percentage 0..100"
                        )

    failures = data.get("failures")
    if not isinstance(failures, list):
        problems.append("failures must be a list")
    else:
        for index, failure in enumerate(failures):
            if not isinstance(failure, dict):
                problems.append(f"failures[{index}] must be an object")
                continue
            for key in ("nodeid", "phase", "message"):
                if not isinstance(failure.get(key), str):
                    problems.append(f"failures[{index}].{key} must be a string")
            try:
                FailureClass(failure.get("classification"))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                problems.append(f"failures[{index}].classification is unknown")

    if not isinstance(data.get("output_tail"), str):
        problems.append("output_tail must be a string")
    notes = data.get("notes")
    if not isinstance(notes, list) or not all(isinstance(note, str) for note in notes):
        problems.append("notes must be a list of strings")
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in artifacts.items()
    ):
        problems.append("artifacts must be an object of strings")

    after_sha = data.get("git_sha_after")
    after_branch = data.get("git_branch_after")
    after_dirty = data.get("git_dirty_after")
    after_values = (after_sha, after_branch, after_dirty)
    if any(value is not None for value in after_values):
        if any(value is None for value in after_values):
            problems.append("git_*_after fields must be all present or all absent")
        else:
            if not isinstance(after_sha, str) or not after_sha:
                problems.append("git_sha_after must be a non-empty string")
            if not isinstance(after_branch, str) or not after_branch:
                problems.append("git_branch_after must be a non-empty string")
            if not isinstance(after_dirty, bool):
                problems.append("git_dirty_after must be a boolean")
    attribution_error = data.get("git_attribution_error")
    if attribution_error is not None and (
        not isinstance(attribution_error, str) or not attribution_error.strip()
    ):
        problems.append("git_attribution_error must be a non-empty string or null")
    if (
        schema == 2
        and all(value is None for value in after_values)
        and status not in {Status.BLOCKED, Status.NOT_RUN}
        and not (isinstance(attribution_error, str) and attribution_error.strip())
    ):
        problems.append(
            "schema 2 evidence requires post-run git attribution "
            "(git_sha_after, git_branch_after, git_dirty_after) unless the run was "
            "BLOCKED/NOT_RUN or an explicit git_attribution_error is recorded"
        )

    return tuple(problems)


def evidence_from_dict(data: dict[str, Any]) -> SuiteEvidence:
    """Parse a stored evidence mapping, raising ValueError if it is malformed."""
    if not isinstance(data, dict):
        raise ValueError("evidence must be a JSON object")
    schema = data.get("schema_version")
    if isinstance(schema, int) and schema not in SUPPORTED_SCHEMA_VERSIONS:
        raise ValueError(f"unsupported evidence schema_version: {schema}")
    problems = validate_evidence(data)
    if problems:
        raise ValueError("evidence invalid: " + "; ".join(problems))
    coverage_data = data["coverage"]
    after_sha = data.get("git_sha_after")
    after_branch = data.get("git_branch_after")
    after_dirty = data.get("git_dirty_after")
    return SuiteEvidence(
        schema_version=int(data["schema_version"]),
        run_id=str(data["run_id"]),
        profile=str(data["profile"]),
        suite=str(data["suite"]),
        status=Status(data["status"]),
        failure_class=FailureClass(data["failure_class"]),
        interrupted=bool(data["interrupted"]),
        timed_out=bool(data["timed_out"]),
        exit_code=None if data["exit_code"] is None else int(data["exit_code"]),
        command=tuple(str(part) for part in data["command"]),
        started_at=str(data["started_at"]),
        finished_at=str(data["finished_at"]),
        duration_seconds=float(data["duration_seconds"]),
        git_sha=str(data["git_sha"]),
        git_branch=str(data["git_branch"]),
        git_dirty=None if data["git_dirty"] is None else bool(data["git_dirty"]),
        environment=dict(data["environment"]),
        counts=Counts.from_dict(dict(data["counts"])),
        coverage=(
            None if coverage_data is None else CoverageSummary.from_dict(dict(coverage_data))
        ),
        failures=tuple(FailureDetail.from_dict(dict(item)) for item in data["failures"]),
        output_tail=str(data["output_tail"]),
        real_desktop_status=RealDesktopStatus(data["real_desktop_status"]),
        real_desktop_opt_in=bool(data["real_desktop_opt_in"]),
        artifacts={str(key): str(value) for key, value in dict(data["artifacts"]).items()},
        notes=tuple(str(note) for note in data["notes"]),
        git_sha_after=None if after_sha is None else str(after_sha),
        git_branch_after=None if after_branch is None else str(after_branch),
        git_dirty_after=None if after_dirty is None else bool(after_dirty),
        git_attribution_error=(
            None
            if data.get("git_attribution_error") is None
            else str(data["git_attribution_error"])
        ),
    )
