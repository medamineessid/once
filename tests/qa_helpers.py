"""Shared literal fixtures for the QA regression test modules."""

from __future__ import annotations

from typing import Any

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
