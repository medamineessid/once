"""Evidence-based quality gates.

Thresholds were established only after measuring the repository baseline:
full automated suite at base commit 897310d produced 1414 passed, 4 opt-in
real-desktop skips, and 89.09% combined coverage over engine/storage/controller
(engine 90.00%, storage 90.98%, controller 86.63%). After adding the QA layers,
the extended profile measured 1475 passed, 0 skipped, and 89.18% combined
coverage (engine 90.09%, storage 91.12%, controller 86.71%). The thresholds
below are floors, not targets, and never count skipped tests as passed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from qa.models import FailureClass, RealDesktopStatus, Status
from qa.profiles import REQUIRED_RELEASE_PROFILES

MIN_TOTAL_COVERAGE_PERCENT = 89.0
MIN_PACKAGE_COVERAGE_PERCENT: dict[str, float] = {
    "engine": 89.9,
    "storage": 90.9,
    "controller": 86.5,
}

# Updated from measured profile baselines in this QA change. A gate fails if a
# profile silently loses passed tests compared with the measured baseline.
MIN_PASSED_BY_PROFILE: dict[str, int] = {
    "fast": 193,
    "integration": 89,
    "safety": 324,
    "extended": 1476,
    "real-desktop": 4,
}

NON_DESKTOP_PROFILES = frozenset({"fast", "integration", "safety", "extended"})


@dataclass(frozen=True)
class GateCheck:
    """One named gate condition and its outcome."""

    name: str
    passed: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass(frozen=True)
class GateResult:
    """Result of evaluating a profile or release gate."""

    profile: str
    passed: bool
    status: Status
    failure_class: FailureClass
    checks: tuple[GateCheck, ...] = field(default_factory=tuple)
    reasons: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile": self.profile,
            "passed": self.passed,
            "status": self.status.value,
            "failure_class": self.failure_class.value,
            "checks": [check.to_dict() for check in self.checks],
            "reasons": list(self.reasons),
        }


def _check(checks: list[GateCheck], name: str, passed: bool, detail: str) -> None:
    checks.append(GateCheck(name=name, passed=passed, detail=detail))


def _counts(evidence: dict[str, Any]) -> dict[str, int]:
    return {str(key): int(value) for key, value in dict(evidence.get("counts", {})).items()}


def evaluate_profile_gate(
    evidence: dict[str, Any],
    *,
    profile: str | None = None,
    min_passed: int | None = None,
) -> GateResult:
    """Evaluate required quality checks for one profile's evidence."""
    actual_profile = str(evidence.get("profile", ""))
    expected_profile = profile or actual_profile
    checks: list[GateCheck] = []
    _check(
        checks,
        "profile_matches",
        actual_profile == expected_profile,
        f"evidence profile={actual_profile!r}, expected={expected_profile!r}",
    )
    _check(
        checks,
        "schema_version",
        evidence.get("schema_version") == 1,
        f"schema_version={evidence.get('schema_version')!r}",
    )
    status_value = evidence.get("status")
    status_ok = status_value == Status.PASSED.value
    _check(checks, "status_passed", status_ok, f"status={status_value!r}")
    exit_ok = evidence.get("exit_code") == 0
    _check(checks, "exit_code_zero", exit_ok, f"exit_code={evidence.get('exit_code')!r}")
    failure_class = evidence.get("failure_class")
    _check(
        checks,
        "no_failure_class",
        failure_class == FailureClass.NONE.value,
        f"failure_class={failure_class!r}",
    )
    _check(
        checks,
        "not_interrupted",
        not bool(evidence.get("interrupted", False)) and not bool(evidence.get("timed_out", False)),
        "interrupted/timed_out must both be false",
    )
    counts = _counts(evidence)
    skipped = counts.get("skipped", 0)
    failed = counts.get("failed", 0)
    errors = counts.get("errors", 0)
    passed = counts.get("passed", 0)
    _check(checks, "no_failed_tests", failed == 0, f"failed={failed}")
    _check(checks, "no_error_tests", errors == 0, f"errors={errors}")
    _check(checks, "no_skipped_tests", skipped == 0, f"skipped={skipped}")
    required_min = (
        MIN_PASSED_BY_PROFILE.get(expected_profile, 1) if min_passed is None else min_passed
    )
    _check(
        checks,
        "enough_passed_tests",
        passed >= required_min,
        f"passed={passed}, required_min={required_min}",
    )
    git_sha = str(evidence.get("git_sha", ""))
    _check(
        checks,
        "git_sha_present",
        bool(git_sha) and git_sha != "UNKNOWN",
        f"git_sha={git_sha!r}",
    )
    desktop_status = evidence.get("real_desktop_status")
    if expected_profile == "real-desktop":
        _check(
            checks,
            "real_desktop_verified",
            status_ok
            and desktop_status == RealDesktopStatus.PASSED.value
            and bool(evidence.get("real_desktop_opt_in", False)),
            (
                f"real_desktop_status={desktop_status!r}, "
                f"opt_in={evidence.get('real_desktop_opt_in')!r}"
            ),
        )
    else:
        _check(
            checks,
            "real_desktop_not_silently_enabled",
            desktop_status == RealDesktopStatus.NOT_REQUESTED.value,
            f"real_desktop_status={desktop_status!r}",
        )
    if expected_profile == "extended":
        _check_extended_coverage(checks, evidence)

    failed_checks = [check for check in checks if not check.passed]
    reasons = tuple(f"{check.name}: {check.detail}" for check in failed_checks)
    if failed_checks:
        try:
            raw_status = Status(str(status_value))
        except ValueError:
            raw_status = Status.FAILED
        if raw_status in {Status.BLOCKED, Status.NOT_VERIFIED, Status.NOT_RUN}:
            return GateResult(
                profile=expected_profile,
                passed=False,
                status=raw_status,
                failure_class=_failure_class(failure_class),
                checks=tuple(checks),
                reasons=reasons,
            )
        return GateResult(
            profile=expected_profile,
            passed=False,
            status=Status.FAILED,
            failure_class=_failure_class(failure_class),
            checks=tuple(checks),
            reasons=reasons,
        )
    return GateResult(
        profile=expected_profile,
        passed=True,
        status=Status.PASSED,
        failure_class=FailureClass.NONE,
        checks=tuple(checks),
        reasons=(),
    )


def _failure_class(value: object) -> FailureClass:
    try:
        return FailureClass(str(value))
    except ValueError:
        return FailureClass.TEST


def _check_extended_coverage(checks: list[GateCheck], evidence: dict[str, Any]) -> None:
    coverage = evidence.get("coverage")
    if not isinstance(coverage, dict):
        _check(checks, "coverage_present", False, "coverage report missing")
        return
    _check(checks, "coverage_present", True, "coverage report present")
    total = float(coverage.get("total_percent", 0.0))
    _check(
        checks,
        "coverage_total",
        total >= MIN_TOTAL_COVERAGE_PERCENT,
        f"total={total:.2f}%, required>={MIN_TOTAL_COVERAGE_PERCENT:.2f}%",
    )
    packages = dict(coverage.get("packages", {}))
    for package, minimum in sorted(MIN_PACKAGE_COVERAGE_PERCENT.items()):
        actual = float(packages.get(package, 0.0))
        _check(
            checks,
            f"coverage_{package}",
            actual >= minimum,
            f"{package}={actual:.2f}%, required>={minimum:.2f}%",
        )


def evaluate_release_gate(
    evidence_by_profile: dict[str, dict[str, Any] | None],
    *,
    current_git_sha: str | None = None,
) -> GateResult:
    """Release readiness requires every required profile and real-desktop evidence."""
    checks: list[GateCheck] = []
    # The release gate itself is only available when each member profile has a
    # separate passing gate result. Callers store those results alongside the
    # evidence; here we evaluate every required profile directly.
    for profile in REQUIRED_RELEASE_PROFILES:
        evidence = evidence_by_profile.get(profile)
        if evidence is None:
            _check(
                checks,
                f"evidence_{profile}",
                False,
                f"missing evidence for profile {profile}",
            )
            continue
        result = evaluate_profile_gate(evidence, profile=profile)
        _check(checks, f"gate_{profile}", result.passed, "; ".join(result.reasons) or "passed")
        if current_git_sha is not None:
            same_sha = str(evidence.get("git_sha", "")) == current_git_sha
            _check(
                checks,
                f"same_git_sha_{profile}",
                same_sha,
                f"evidence={evidence.get('git_sha')!r}, current={current_git_sha!r}",
            )
            dirty = bool(evidence.get("git_dirty", False))
            _check(
                checks,
                f"clean_tree_{profile}",
                not dirty,
                f"git_dirty={dirty}",
            )
    failed_checks = [check for check in checks if not check.passed]
    if failed_checks:
        reasons = tuple(f"{check.name}: {check.detail}" for check in failed_checks)
        missing_or_not_verified = any(
            check.name.startswith(("evidence_", "same_git_sha_", "clean_tree_"))
            or check.name == "gate_real-desktop"
            for check in failed_checks
        )
        status = Status.NOT_VERIFIED if missing_or_not_verified else Status.FAILED
        failure_class = (
            FailureClass.UNAVAILABLE_CAPABILITY if missing_or_not_verified else FailureClass.TEST
        )
        return GateResult(
            profile="release",
            passed=False,
            status=status,
            failure_class=failure_class,
            checks=tuple(checks),
            reasons=reasons,
        )
    return GateResult(
        profile="release",
        passed=True,
        status=Status.PASSED,
        failure_class=FailureClass.NONE,
        checks=tuple(checks),
        reasons=(),
    )
