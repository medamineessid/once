"""Evidence-based quality gates.

Thresholds were established only after measuring the repository baseline:
full automated suite at base commit 897310d produced 1414 passed, 4 opt-in
real-desktop skips, and 89.09% combined coverage over engine/storage/controller
(engine 90.00%, storage 90.98%, controller 86.63%). After adding the QA layers
and the Git-attribution, report, JUnit and skip regressions, the extended
profile measured 1615 passed, 0 skipped, and 89.18% combined coverage (engine
90.09%, storage 91.12%, controller 86.71%). Publication-prep redaction and
filename-selection regressions add 16 tests; the passed-test floors below are
raised by 16 while the coverage and real-desktop floors are unchanged. The
thresholds below are floors, not targets, and never count skipped tests as passed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from qa.models import (
    SUPPORTED_SCHEMA_VERSIONS,
    FailureClass,
    RealDesktopStatus,
    Status,
    is_full_git_sha,
    validate_evidence,
)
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
    "fast": 348,
    "integration": 89,
    "safety": 479,
    "extended": 1631,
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
    raw = evidence.get("counts")
    if not isinstance(raw, dict):
        return {}
    return {
        str(key): int(value)
        for key, value in raw.items()
        if isinstance(value, int) and not isinstance(value, bool)
    }


def _finite_float(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = float(value)
        if math.isfinite(number):
            return number
    return None


def _check_post_run_attribution(
    checks: list[GateCheck], evidence: dict[str, Any], *, allow_stale: bool
) -> None:
    after = (
        evidence.get("git_sha_after"),
        evidence.get("git_branch_after"),
        evidence.get("git_dirty_after"),
    )
    before = (evidence.get("git_sha"), evidence.get("git_branch"), evidence.get("git_dirty"))
    attribution_error = evidence.get("git_attribution_error")
    if allow_stale:
        if all(value is None for value in after):
            return
        _check(
            checks,
            "git_state_unchanged",
            after == before,
            f"before={before!r}, after={after!r}",
        )
        return
    post_run_ok = (
        evidence.get("schema_version") == 2
        and all(value is not None for value in after)
        and isinstance(after[2], bool)
        and isinstance(before[2], bool)
        and after == before
        and after[0] != "UNKNOWN"
        and after[1] != "UNKNOWN"
        and attribution_error is None
    )
    _check(
        checks,
        "post_run_git_verified",
        post_run_ok,
        f"schema={evidence.get('schema_version')!r}, before={before!r}, "
        f"after={after!r}, attribution_error={attribution_error!r}",
    )


def evaluate_profile_gate(
    evidence: dict[str, Any],
    *,
    profile: str | None = None,
    min_passed: int | None = None,
    current_git_sha: str | None = None,
    allow_stale: bool = False,
) -> GateResult:
    """Evaluate required quality checks for one profile's evidence.

    Evidence is validated before any value is trusted. Unless ``allow_stale``
    is set, the evidence must match ``current_git_sha`` exactly.
    """
    checks: list[GateCheck] = []
    actual_profile = str(evidence.get("profile", "")) if isinstance(evidence, dict) else ""
    expected_profile = profile or actual_profile
    problems = validate_evidence(evidence)
    _check(
        checks,
        "evidence_valid",
        not problems,
        "; ".join(problems) if problems else "evidence is complete and consistent",
    )
    if problems:
        return GateResult(
            profile=expected_profile,
            passed=False,
            status=Status.NOT_VERIFIED,
            failure_class=FailureClass.TEST,
            checks=tuple(checks),
            reasons=tuple(f"evidence_valid: {problem}" for problem in problems),
        )
    _check(
        checks,
        "profile_matches",
        actual_profile == expected_profile,
        f"evidence profile={actual_profile!r}, expected={expected_profile!r}",
    )
    _check(
        checks,
        "schema_version",
        evidence.get("schema_version") in SUPPORTED_SCHEMA_VERSIONS,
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
    skipped = counts.get("skipped")
    failed = counts.get("failed")
    errors = counts.get("errors")
    passed = counts.get("passed")
    _check(checks, "no_failed_tests", failed == 0, f"failed={failed!r}")
    _check(checks, "no_error_tests", errors == 0, f"errors={errors!r}")
    _check(checks, "no_skipped_tests", skipped == 0, f"skipped={skipped!r}")
    required_min = (
        MIN_PASSED_BY_PROFILE.get(expected_profile, 1) if min_passed is None else min_passed
    )
    _check(
        checks,
        "enough_passed_tests",
        passed is not None and passed >= required_min,
        f"passed={passed!r}, required_min={required_min}",
    )
    evidence_sha = str(evidence.get("git_sha", ""))
    evidence_dirty = evidence.get("git_dirty")
    _check(
        checks,
        "git_dirty_known",
        isinstance(evidence_dirty, bool),
        f"git_dirty={evidence_dirty!r}",
    )
    if allow_stale:
        _check(
            checks,
            "git_sha_present",
            is_full_git_sha(evidence_sha),
            f"git_sha={evidence_sha!r}",
        )
    else:
        current_valid = is_full_git_sha(current_git_sha)
        _check(
            checks,
            "current_git_sha_available",
            current_valid,
            f"current_git_sha={current_git_sha!r}",
        )
        _check(
            checks,
            "current_git_sha",
            current_valid and evidence_sha == current_git_sha,
            f"evidence={evidence_sha!r}, current={current_git_sha!r}",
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
    _check_post_run_attribution(checks, evidence, allow_stale=allow_stale)

    failed_checks = [check for check in checks if not check.passed]
    reasons = tuple(f"{check.name}: {check.detail}" for check in failed_checks)
    if failed_checks:
        try:
            raw_status = Status(str(status_value))
        except ValueError:
            raw_status = Status.FAILED
        attribution_failed = any(
            check.name.startswith(("current_git_sha", "git_state_", "post_run_git"))
            or check.name == "git_dirty_known"
            for check in failed_checks
        )
        if raw_status in {Status.BLOCKED, Status.NOT_VERIFIED, Status.NOT_RUN} or (
            raw_status is Status.PASSED and attribution_failed
        ):
            return GateResult(
                profile=expected_profile,
                passed=False,
                status=Status.NOT_VERIFIED,
                failure_class=(
                    FailureClass.ENVIRONMENT
                    if attribution_failed
                    else _failure_class(failure_class)
                ),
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
    total = _finite_float(coverage.get("total_percent"))
    if total is None or not 0 <= total <= 100:
        _check(checks, "coverage_total", False, "total_percent is not a finite percentage")
    else:
        _check(
            checks,
            "coverage_total",
            total >= MIN_TOTAL_COVERAGE_PERCENT,
            f"total={total:.2f}%, required>={MIN_TOTAL_COVERAGE_PERCENT:.2f}%",
        )
    packages = coverage.get("packages")
    if not isinstance(packages, dict):
        _check(checks, "coverage_packages", False, "packages is not an object")
        return
    for package, minimum in sorted(MIN_PACKAGE_COVERAGE_PERCENT.items()):
        actual = _finite_float(packages.get(package))
        if actual is None or not 0 <= actual <= 100:
            _check(
                checks,
                f"coverage_{package}",
                False,
                f"{package} is not a finite percentage",
            )
            continue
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
    current_git_dirty: bool | None = None,
    allow_stale: bool = False,
) -> GateResult:
    """Release readiness requires every required profile and real-desktop evidence.

    Current-SHA matching and a clean tree are enforced by default. With
    ``allow_stale`` the evidence can be inspected historically, but the result
    never establishes release readiness.
    """
    checks: list[GateCheck] = []
    if allow_stale:
        _check(
            checks,
            "release_readiness_current",
            False,
            "allow_stale permits historical inspection only; it does not establish "
            "release readiness",
        )
    else:
        current_valid = is_full_git_sha(current_git_sha)
        _check(
            checks,
            "current_git_sha_available",
            current_valid,
            f"current_git_sha={current_git_sha!r}",
        )
        _check(
            checks,
            "current_tree_state_available",
            isinstance(current_git_dirty, bool),
            f"current_git_dirty={current_git_dirty!r}",
        )
        _check(
            checks,
            "current_tree_clean",
            current_git_dirty is False,
            f"current_git_dirty={current_git_dirty!r}",
        )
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
        result = evaluate_profile_gate(
            evidence,
            profile=profile,
            current_git_sha=current_git_sha,
            allow_stale=allow_stale,
        )
        _check(checks, f"gate_{profile}", result.passed, "; ".join(result.reasons) or "passed")
        if not allow_stale:
            dirty = evidence.get("git_dirty")
            _check(
                checks,
                f"clean_tree_{profile}",
                dirty is False,
                f"git_dirty={dirty!r}",
            )
    failed_checks = [check for check in checks if not check.passed]
    if failed_checks:
        reasons = tuple(f"{check.name}: {check.detail}" for check in failed_checks)
        missing_or_not_verified = any(
            check.name.startswith(
                ("evidence_", "same_git_sha_", "clean_tree_", "current_", "git_state_")
            )
            or check.name in {"gate_real-desktop", "release_readiness_current"}
            or (
                check.name.startswith("gate_")
                and (
                    "current_git_sha" in check.detail
                    or "git_state_unchanged" in check.detail
                    or "post_run_git_verified" in check.detail
                    or "evidence_valid" in check.detail
                )
            )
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
