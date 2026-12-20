"""Typed evidence records shared by the QA runner, gates and reports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any

SCHEMA_VERSION = 1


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
    }


def evidence_from_dict(data: dict[str, Any]) -> SuiteEvidence:
    """Parse a stored evidence mapping, raising ValueError if it is malformed."""
    if not isinstance(data, dict):
        raise ValueError("evidence must be a JSON object")
    required = {
        "schema_version",
        "run_id",
        "profile",
        "suite",
        "status",
        "failure_class",
        "exit_code",
        "command",
        "started_at",
        "finished_at",
        "duration_seconds",
        "git_sha",
        "environment",
        "counts",
        "real_desktop_status",
    }
    missing = sorted(required - set(data))
    if missing:
        raise ValueError(f"evidence missing keys: {', '.join(missing)}")
    if int(data["schema_version"]) != SCHEMA_VERSION:
        raise ValueError(f"unsupported evidence schema_version: {data['schema_version']}")
    coverage_data = data.get("coverage")
    return SuiteEvidence(
        schema_version=SCHEMA_VERSION,
        run_id=str(data["run_id"]),
        profile=str(data["profile"]),
        suite=str(data["suite"]),
        status=Status(data["status"]),
        failure_class=FailureClass(data.get("failure_class", FailureClass.NONE.value)),
        interrupted=bool(data.get("interrupted", False)),
        timed_out=bool(data.get("timed_out", False)),
        exit_code=None if data["exit_code"] is None else int(data["exit_code"]),
        command=tuple(str(part) for part in data.get("command", ())),
        started_at=str(data["started_at"]),
        finished_at=str(data["finished_at"]),
        duration_seconds=float(data.get("duration_seconds", 0.0)),
        git_sha=str(data["git_sha"]),
        git_branch=str(data.get("git_branch", "")),
        git_dirty=bool(data.get("git_dirty", False)),
        environment=dict(data["environment"]),
        counts=Counts.from_dict(dict(data["counts"])),
        coverage=(
            None if coverage_data is None else CoverageSummary.from_dict(dict(coverage_data))
        ),
        failures=tuple(FailureDetail.from_dict(dict(item)) for item in data.get("failures", ())),
        output_tail=str(data.get("output_tail", "")),
        real_desktop_status=RealDesktopStatus(data["real_desktop_status"]),
        real_desktop_opt_in=bool(data.get("real_desktop_opt_in", False)),
        artifacts={str(key): str(value) for key, value in dict(data.get("artifacts", {})).items()},
        notes=tuple(str(note) for note in data.get("notes", ())),
    )
