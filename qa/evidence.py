"""Structured evidence helpers: redaction, JUnit parsing, atomic writes."""

from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from qa.models import (
    SCHEMA_VERSION,
    Counts,
    CoverageSummary,
    FailureClass,
    FailureDetail,
    Status,
)

MAX_OUTPUT_TAIL = 4000
MAX_FAILURE_MESSAGE = 600
MAX_JUNIT_BYTES = 10 * 1024 * 1024
MAX_COVERAGE_BYTES = 10 * 1024 * 1024

_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.DOTALL,
)
_KNOWN_TOKEN = re.compile(
    r"\b(?:"
    r"gh[pousr]_[A-Za-z0-9]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|sk-ant-[A-Za-z0-9_-]{20,}"
    r"|sk-[A-Za-z0-9]{20,}"
    r"|xox[a-z][.-][A-Za-z0-9._-]{10,}"
    r"|xapp-[A-Za-z0-9-]{10,}"
    r")\b"
)
_JWT = re.compile(
    r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}={0,2}"
    r"(?![A-Za-z0-9_-])"
)
_AWS_ACCESS_KEY_ID = re.compile(
    r"\b(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}\b"
)
_SENSITIVE_KEY_TERM = (
    r"(?:"
    r"secret(?:[_-](?:(?:access[_-])?key|value|id))?"
    r"|token(?:[_-](?:value|key|id))?"
    r"|password|passwd"
    r"|api[_-]?key"
    r"|access[_-]?key(?:[_-]?id)?"
    r"|private[_-]?key"
    r"|credentials?"
    r"|authorization"
    r")"
)
_QUOTED_ASSIGNMENT = re.compile(
    r"""
    (?P<prefix>
        (?P<keyquote>["'])
        (?P<key>[^"'\r\n]*"""
    + _SENSITIVE_KEY_TERM
    + r""")
        (?P=keyquote)
        \s*:\s*
    )
    (?P<valuequote>["'])
    (?P<value>(?:\\.|(?!(?P=valuequote)).)*)
    (?P=valuequote)
    """,
    re.IGNORECASE | re.VERBOSE,
)
_QUOTED_KEY_SCALAR = re.compile(
    r"""
    (?P<prefix>
        (?P<keyquote>["'])
        (?P<key>[^"'\r\n]*"""
    + _SENSITIVE_KEY_TERM
    + r""")
        (?P=keyquote)
        \s*:\s*
    )
    (?P<value>[^"'\s,}\[{][^\s,}\]]*)
    """,
    re.IGNORECASE | re.VERBOSE,
)
_URL_USERINFO = re.compile(
    r"(?i)\b(?P<prefix>[A-Za-z][A-Za-z0-9+.-]*://[^\s/?#@\"':]*:)"
    r"(?P<secret>[^\s/?#@\"']+)@"
)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_BASIC = re.compile(r"(?i)\b(Authorization\s*[:=]\s*)Basic\s+[A-Za-z0-9+/=]+")
_ASSIGNMENT = re.compile(
    r"(?i)\b(?P<name>[A-Za-z0-9_.-]*"
    + _SENSITIVE_KEY_TERM
    + r")\s*(?P<sep>[:=])\s*(?P<value>\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s,;]+)"
)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")

_KNOWN_COVERAGE_PACKAGES = ("controller", "engine", "storage")


def redact_text(value: str) -> str:
    """Redact common credential shapes and email addresses from evidence text.

    Redaction is pattern-based and best effort: it reduces accidental exposure,
    it does not guarantee that every possible secret is detected. Callers must
    still avoid putting credentials into evidence in the first place.
    """
    redacted = _PRIVATE_KEY.sub("[REDACTED_SECRET]", value)
    redacted = _URL_USERINFO.sub(r"\g<prefix>[REDACTED_SECRET]@", redacted)
    redacted = _KNOWN_TOKEN.sub("[REDACTED_SECRET]", redacted)
    redacted = _JWT.sub("[REDACTED_SECRET]", redacted)
    redacted = _AWS_ACCESS_KEY_ID.sub("[REDACTED_SECRET]", redacted)
    redacted = _BEARER.sub("Bearer [REDACTED_SECRET]", redacted)
    redacted = _BASIC.sub(r"\1Basic [REDACTED_SECRET]", redacted)
    redacted = _QUOTED_ASSIGNMENT.sub(
        r"\g<prefix>\g<valuequote>[REDACTED_SECRET]\g<valuequote>", redacted
    )
    redacted = _QUOTED_KEY_SCALAR.sub(r"\g<prefix>[REDACTED_SECRET]", redacted)
    redacted = _ASSIGNMENT.sub(r"\g<name>=[REDACTED_SECRET]", redacted)
    return _EMAIL.sub("[REDACTED_EMAIL]", redacted)


def bounded_tail(value: str, limit: int = MAX_OUTPUT_TAIL) -> str:
    """Return the last ``limit`` characters, redacted."""
    if limit <= 0:
        return ""
    text = redact_text(value)
    if len(text) <= limit:
        return text
    return text[-limit:]


def atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text atomically; leave any previous file untouched on failure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink(missing_ok=True)


def write_evidence_json(path: Path, evidence: dict[str, Any]) -> None:
    """Atomically write evidence JSON with deterministic formatting."""
    serialized = json.dumps(evidence, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    atomic_write_text(path, serialized)


def _local_name(tag: object) -> str:
    """Return an XML tag's local name, ignoring any namespace prefix."""
    return str(tag).rsplit("}", 1)[-1]


def _attribute(element: ET.Element, name: str) -> str | None:
    """Return an attribute by local name, with or without a namespace."""
    value = element.attrib.get(name)
    if value is not None:
        return value
    for key, candidate in element.attrib.items():
        if _local_name(key) == name:
            return candidate
    return None


def _declared_junit_count(suite: ET.Element, attribute: str) -> int | None:
    """Return one declared JUnit count, rejecting malformed values."""
    raw = _attribute(suite, attribute)
    if raw is None:
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError) as error:
        raise ValueError(f"JUnit {attribute} attribute is not an integer: {raw!r}") from error
    if value < 0:
        raise ValueError(f"JUnit {attribute} attribute is negative: {value}")
    return value


def _validate_declared_junit_counts(root: ET.Element) -> None:
    """Cross-check declared suite counts against parsed testcase outcomes.

    Aggregate suites that contain nested testsuite elements are skipped: their
    counts describe descendants that are validated on the leaf suites.
    """
    for suite in root.iter():
        if _local_name(suite.tag) != "testsuite":
            continue
        testcases = [child for child in suite if _local_name(child.tag) == "testcase"]
        if any(_local_name(child.tag) == "testsuite" for child in suite):
            continue
        observed = {
            "tests": len(testcases),
            "failures": sum(
                1
                for testcase in testcases
                for child in testcase
                if _local_name(child.tag) == "failure"
            ),
            "errors": sum(
                1
                for testcase in testcases
                for child in testcase
                if _local_name(child.tag) == "error"
            ),
            "skipped": sum(
                1
                for testcase in testcases
                for child in testcase
                if _local_name(child.tag) == "skipped"
            ),
        }
        for attribute, actual in observed.items():
            declared = _declared_junit_count(suite, attribute)
            if declared is not None and declared != actual:
                raise ValueError(
                    f"JUnit testsuite declares {attribute}={declared} but {actual} were parsed"
                )


def parse_junit(path: Path) -> tuple[Counts, tuple[FailureDetail, ...]]:
    """Parse JUnit XML into counts and bounded failure details.

    Counts are derived from testcase elements so skipped tests are never
    folded into passed. Duplicate test cases, missing names, contradictory
    outcome elements and declared-count mismatches are rejected instead of
    being repaired. Namespaced JUnit elements are matched by local name.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"JUnit report not found: {path}")
    if path.stat().st_size > MAX_JUNIT_BYTES:
        raise ValueError(f"JUnit report is too large: {path}")
    try:
        tree = ET.parse(path)  # noqa: S314 - local pytest-generated XML, size-bounded
    except (ET.ParseError, LookupError, UnicodeError) as error:
        raise ValueError(f"JUnit report is not valid XML: {error}") from error
    root = tree.getroot()
    total = 0
    failed = 0
    errors = 0
    skipped = 0
    failures: list[FailureDetail] = []
    seen: set[tuple[str, str]] = set()
    for element in root.iter():
        if _local_name(element.tag) != "testcase":
            continue
        testcase = element
        total += 1
        classname = _attribute(testcase, "classname") or ""
        name = _attribute(testcase, "name") or ""
        if not name:
            raise ValueError("JUnit testcase is missing a non-empty name attribute")
        identity = (classname, name)
        if identity in seen:
            raise ValueError(f"JUnit report contains a duplicate test case: {classname}::{name}")
        seen.add(identity)
        nodeid = f"{classname}::{name}" if classname else name
        outcomes = [
            _local_name(child.tag)
            for child in testcase
            if _local_name(child.tag) in {"failure", "error", "skipped"}
        ]
        if len(outcomes) > 1:
            raise ValueError(
                "JUnit testcase has contradictory outcome elements: " + ", ".join(outcomes)
            )
        for child in testcase:
            outcome = _local_name(child.tag)
            if outcome == "failure":
                failed += 1
                message = _attribute(child, "message") or (child.text or "")
                failures.append(
                    FailureDetail(
                        nodeid=nodeid,
                        phase="call",
                        classification=FailureClass.PRODUCT,
                        message=bounded_tail(message, MAX_FAILURE_MESSAGE),
                    )
                )
            elif outcome == "error":
                errors += 1
                message = _attribute(child, "message") or (child.text or "")
                failures.append(
                    FailureDetail(
                        nodeid=nodeid,
                        phase="error",
                        classification=FailureClass.TEST,
                        message=bounded_tail(message, MAX_FAILURE_MESSAGE),
                    )
                )
            elif outcome == "skipped":
                skipped += 1
                message = _attribute(child, "message") or (child.text or "")
                failures.append(
                    FailureDetail(
                        nodeid=nodeid,
                        phase="skip",
                        classification=FailureClass.EXPLICIT_SKIP,
                        message=bounded_tail(message, MAX_FAILURE_MESSAGE),
                    )
                )
    passed = max(0, total - failed - errors - skipped)
    _validate_declared_junit_counts(root)
    counts = Counts(
        total=total,
        passed=passed,
        failed=failed,
        errors=errors,
        skipped=skipped,
    )
    return counts, tuple(failures)


def parse_coverage_json(path: Path) -> CoverageSummary:
    """Parse pytest-cov JSON output, including per-package percentages."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Coverage report not found: {path}")
    if path.stat().st_size > MAX_COVERAGE_BYTES:
        raise ValueError(f"Coverage report is too large: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    totals = data.get("totals", {})
    statements = int(totals.get("num_statements", 0))
    missing = int(totals.get("missing_lines", 0))
    total_percent = float(totals.get("percent_covered", 0.0))
    package_totals: dict[str, list[int]] = {}
    for filename, info in dict(data.get("files", {})).items():
        normalized = str(filename).replace("\\", "/")
        package = normalized.split("/", 1)[0]
        if package not in _KNOWN_COVERAGE_PACKAGES:
            continue
        summary = dict(info.get("summary", {}))
        bucket = package_totals.setdefault(package, [0, 0])
        bucket[0] += int(summary.get("num_statements", 0))
        bucket[1] += int(summary.get("covered_lines", 0))
    packages: dict[str, float] = {}
    for package, (num_statements, covered_lines) in package_totals.items():
        if num_statements > 0:
            packages[package] = round(covered_lines / num_statements * 100.0, 2)
    return CoverageSummary(
        total_percent=round(total_percent, 2),
        statements=statements,
        missing=missing,
        packages=packages,
    )


def interpret_outcome(
    *,
    exit_code: int | None,
    counts: Counts | None,
    allow_skips: bool = False,
    interrupted: bool = False,
    timed_out: bool = False,
) -> tuple[Status, FailureClass, tuple[str, ...]]:
    """Map a pytest exit code and JUnit counts to honest QA statuses.

    Skipped tests are never counted as passed. A run that executed nothing
    cannot pass, and an interrupted or timed-out process never reports success.
    ``allow_skips`` only adds an informational note: it never turns a run with
    skipped tests into PASSED or gate-eligible evidence.
    """
    notes: list[str] = []
    if timed_out:
        return Status.FAILED, FailureClass.INFRASTRUCTURE, ("Suite timed out.",)
    if interrupted:
        return Status.FAILED, FailureClass.INFRASTRUCTURE, ("Suite was interrupted.",)
    if counts is None:
        return (
            Status.FAILED,
            FailureClass.INFRASTRUCTURE,
            ("No JUnit report was produced; test counts are unavailable.",),
        )
    if counts.failed > 0 or counts.errors > 0:
        classification = FailureClass.PRODUCT if counts.failed > 0 else FailureClass.TEST
        if counts.skipped > 0:
            notes.append(f"{counts.skipped} test(s) were skipped.")
        return (
            Status.FAILED,
            classification,
            (*notes, "One or more tests failed or errored."),
        )
    if exit_code == 0:
        if counts.total == 0:
            return (
                Status.FAILED,
                FailureClass.ENVIRONMENT,
                ("No tests were collected or executed.",),
            )
        if counts.skipped > 0:
            notes.append(
                f"{counts.skipped} test(s) were skipped; skipped tests are never counted as passed."
            )
            if allow_skips:
                notes.append(
                    "Skip-tolerant reporting is informational only and is not gate-eligible."
                )
            return Status.SKIPPED, FailureClass.EXPLICIT_SKIP, tuple(notes)
        return Status.PASSED, FailureClass.NONE, tuple(notes)
    if exit_code == 2:
        return (
            Status.FAILED,
            FailureClass.INFRASTRUCTURE,
            ("pytest was interrupted (exit code 2).",),
        )
    if exit_code == 3:
        return (
            Status.FAILED,
            FailureClass.INFRASTRUCTURE,
            ("pytest reported an internal error (exit code 3).",),
        )
    if exit_code == 4:
        return (
            Status.FAILED,
            FailureClass.ENVIRONMENT,
            ("pytest usage or configuration error (exit code 4).",),
        )
    if exit_code == 5:
        return (
            Status.FAILED,
            FailureClass.ENVIRONMENT,
            ("No tests were collected (exit code 5).",),
        )
    return (
        Status.FAILED,
        FailureClass.INFRASTRUCTURE,
        (f"pytest exited with unexpected code {exit_code}.",),
    )


def build_evidence(
    *,
    run_id: str,
    profile: str,
    suite: str,
    status: Status,
    failure_class: FailureClass,
    interrupted: bool,
    timed_out: bool,
    exit_code: int | None,
    command: tuple[str, ...] | list[str],
    started_at: str,
    finished_at: str,
    duration_seconds: float,
    environment: dict[str, Any],
    counts: Counts,
    coverage: CoverageSummary | None,
    failures: tuple[FailureDetail, ...],
    output_tail: str,
    real_desktop_status: Any,
    real_desktop_opt_in: bool,
    artifacts: dict[str, str],
    notes: list[str] | tuple[str, ...],
    git_sha_after: str | None = None,
    git_branch_after: str | None = None,
    git_dirty_after: bool | None = None,
    git_attribution_error: str | None = None,
) -> dict[str, Any]:
    """Build the serialised evidence dictionary for a run."""
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "profile": profile,
        "suite": suite,
        "status": status.value,
        "failure_class": failure_class.value,
        "interrupted": interrupted,
        "timed_out": timed_out,
        "exit_code": exit_code,
        "command": list(command),
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": round(duration_seconds, 3),
        "git_sha": str(environment.get("git_sha") or "UNKNOWN"),
        "git_branch": str(environment.get("git_branch") or "UNKNOWN"),
        "git_dirty": (
            environment.get("git_dirty") if isinstance(environment.get("git_dirty"), bool) else None
        ),
        "environment": environment,
        "counts": counts.to_dict(),
        "coverage": None if coverage is None else coverage.to_dict(),
        "failures": [failure.to_dict() for failure in failures],
        "output_tail": output_tail,
        "real_desktop_status": str(getattr(real_desktop_status, "value", real_desktop_status)),
        "real_desktop_opt_in": real_desktop_opt_in,
        "artifacts": dict(artifacts),
        "notes": list(notes),
        "git_sha_after": git_sha_after,
        "git_branch_after": git_branch_after,
        "git_dirty_after": git_dirty_after,
        "git_attribution_error": git_attribution_error,
    }
