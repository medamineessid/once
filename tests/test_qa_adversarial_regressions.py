"""Adversarial regression tests for QA evidence integrity and fail-closed gates.

These tests build evidence as literal mappings instead of calling the QA
evidence builder, so a defect in that builder cannot make the expectations
validate the same defective assumption.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import pytest

from qa.cli import main
from qa.evidence import redact_text
from qa.models import Status, evidence_from_dict, validate_evidence
from qa.profiles import SuiteSpec
from qa.quality_gates import evaluate_profile_gate, evaluate_release_gate
from qa.runner import latest_evidence_by_profile, run_suite

SHA = "a" * 40
OTHER_SHA = "b" * 40
STARTED = "2026-01-01T00:00:00+00:00"
FINISHED = "2026-01-01T00:00:10+00:00"
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def make_evidence(**overrides: Any) -> dict[str, Any]:
    """A complete, internally consistent evidence mapping built from literals."""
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
        "command": [sys.executable, "-m", "pytest", "tests"],
        "started_at": STARTED,
        "finished_at": FINISHED,
        "duration_seconds": 10.0,
        "git_sha": SHA,
        "git_branch": "test-branch",
        "git_dirty": False,
        "environment": {"os": "Windows", "git_sha": SHA},
        "counts": {"total": 200, "passed": 200, "failed": 0, "errors": 0, "skipped": 0},
        "coverage": None,
        "failures": [],
        "output_tail": "",
        "real_desktop_status": "NOT_REQUESTED",
        "real_desktop_opt_in": False,
        "artifacts": {},
        "notes": [],
    }
    record.update(overrides)
    record.setdefault("git_sha_after", record["git_sha"])
    record.setdefault("git_branch_after", record["git_branch"])
    record.setdefault("git_dirty_after", record["git_dirty"])
    return record


def make_desktop_evidence(**overrides: Any) -> dict[str, Any]:
    record = make_evidence(
        profile="real-desktop",
        suite="real-desktop",
        counts={"total": 4, "passed": 4, "failed": 0, "errors": 0, "skipped": 0},
        real_desktop_status="PASSED",
        real_desktop_opt_in=True,
    )
    record.update(overrides)
    return record


def make_release_evidence(sha: str = SHA) -> dict[str, dict[str, Any]]:
    return {
        "fast": make_evidence(
            profile="fast",
            suite="fast",
            git_sha=sha,
            counts={"total": 500, "passed": 500, "failed": 0, "errors": 0, "skipped": 0},
        ),
        "integration": make_evidence(
            profile="integration",
            suite="integration",
            git_sha=sha,
            counts={"total": 200, "passed": 200, "failed": 0, "errors": 0, "skipped": 0},
        ),
        "safety": make_evidence(
            profile="safety",
            suite="safety",
            git_sha=sha,
            counts={"total": 800, "passed": 800, "failed": 0, "errors": 0, "skipped": 0},
        ),
        "extended": make_evidence(
            profile="extended",
            suite="extended",
            git_sha=sha,
            counts={"total": 3000, "passed": 3000, "failed": 0, "errors": 0, "skipped": 0},
            coverage={
                "total_percent": 90.0,
                "statements": 4234,
                "missing": 400,
                "packages": {"engine": 91.0, "storage": 92.0, "controller": 88.0},
            },
        ),
        "real-desktop": make_desktop_evidence(git_sha=sha),
    }


def write_record(directory: Path, name: str, record: dict[str, Any]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


# --- F1: current-SHA verification -------------------------------------------


def test_profile_gate_rejects_stale_sha_by_default() -> None:
    gate = evaluate_profile_gate(
        make_evidence(git_sha=OTHER_SHA), profile="fast", current_git_sha=SHA, min_passed=1
    )

    assert gate.passed is False
    assert any("current_git_sha" in reason for reason in gate.reasons)


def test_profile_gate_rejects_missing_current_sha() -> None:
    gate = evaluate_profile_gate(make_evidence(), profile="fast", min_passed=1)

    assert gate.passed is False
    assert any("current_git_sha_available" in reason for reason in gate.reasons)


@pytest.mark.parametrize("sha", ["UNKNOWN", SHA[:12], "not-a-sha"])
def test_profile_gate_rejects_unknown_or_abbreviated_sha(sha: str) -> None:
    gate = evaluate_profile_gate(
        make_evidence(git_sha=sha), profile="fast", current_git_sha=sha, min_passed=1
    )

    assert gate.passed is False


def test_profile_gate_passes_matching_sha_when_all_other_checks_pass() -> None:
    gate = evaluate_profile_gate(make_evidence(), profile="fast", current_git_sha=SHA, min_passed=1)

    assert gate.passed is True
    assert gate.status is Status.PASSED


def test_allow_stale_permits_profile_inspection_only() -> None:
    gate = evaluate_profile_gate(
        make_evidence(git_sha=OTHER_SHA),
        profile="fast",
        current_git_sha=SHA,
        allow_stale=True,
        min_passed=1,
    )

    assert gate.passed is True
    assert gate.status is Status.PASSED


def test_release_gate_rejects_stale_sha_by_default() -> None:
    gate = evaluate_release_gate(
        make_release_evidence(OTHER_SHA),
        current_git_sha=SHA,
        current_git_dirty=False,
    )

    assert gate.passed is False
    assert gate.status is Status.NOT_VERIFIED


def test_release_gate_passes_matching_sha_and_clean_tree() -> None:
    gate = evaluate_release_gate(
        make_release_evidence(),
        current_git_sha=SHA,
        current_git_dirty=False,
    )

    assert gate.passed is True
    assert gate.status is Status.PASSED


def test_release_gate_with_allow_stale_never_establishes_readiness() -> None:
    gate = evaluate_release_gate(
        make_release_evidence(OTHER_SHA),
        current_git_sha=SHA,
        current_git_dirty=False,
        allow_stale=True,
    )

    assert gate.passed is False
    assert gate.status is Status.NOT_VERIFIED
    assert any("release_readiness_current" in reason for reason in gate.reasons)


def test_release_gate_rejects_mixed_profile_shas() -> None:
    evidence = make_release_evidence()
    evidence["safety"] = make_evidence(
        profile="safety",
        suite="safety",
        git_sha=OTHER_SHA,
        counts={"total": 800, "passed": 800, "failed": 0, "errors": 0, "skipped": 0},
    )

    gate = evaluate_release_gate(evidence, current_git_sha=SHA, current_git_dirty=False)

    assert gate.passed is False


def test_release_gate_rejects_dirty_current_tree() -> None:
    gate = evaluate_release_gate(
        make_release_evidence(),
        current_git_sha=SHA,
        current_git_dirty=True,
    )

    assert gate.passed is False
    assert any("current_tree_clean" in reason for reason in gate.reasons)


def test_release_gate_rejects_unknown_sha() -> None:
    gate = evaluate_release_gate(
        make_release_evidence("UNKNOWN"),
        current_git_sha="UNKNOWN",
        current_git_dirty=False,
    )

    assert gate.passed is False


def test_cli_gate_requires_current_sha_by_default(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(
        evidence_dir,
        "fast-stale.evidence.json",
        make_evidence(
            git_sha=OTHER_SHA,
            counts={"total": 500, "passed": 500, "failed": 0, "errors": 0, "skipped": 0},
        ),
    )
    common = [
        "--repo-root",
        str(PROJECT_ROOT),
        "--evidence-dir",
        str(evidence_dir),
        "gate",
        "--profile",
        "fast",
    ]

    assert main(common) == 2
    assert main([*common, "--allow-stale"]) == 0
    # The deprecated flag keeps the old explicit behavior and changes nothing.
    assert main([*common, "--require-current-sha"]) == 2


# --- F2: strict evidence validation -----------------------------------------

MALFORMED_EVIDENCE: list[tuple[str, dict[str, Any]]] = [
    (
        "missing interrupted",
        {key: value for key, value in make_evidence().items() if key != "interrupted"},
    ),
    (
        "missing counts",
        {key: value for key, value in make_evidence().items() if key != "counts"},
    ),
    ("string count", make_evidence(counts={"total": 1, "passed": "many"})),
    (
        "negative count",
        make_evidence(counts={"total": 1, "passed": 2, "failed": -1, "errors": 0, "skipped": 0}),
    ),
    (
        "inconsistent total",
        make_evidence(counts={"total": 0, "passed": 200, "failed": 0, "errors": 0, "skipped": 0}),
    ),
    ("boolean count", make_evidence(counts={"total": True, "passed": True})),
    ("null counts", make_evidence(counts=None)),
    ("array counts", make_evidence(counts=[])),
    ("passed with failure", make_evidence(exit_code=1)),
    (
        "passed with failed tests",
        make_evidence(counts={"total": 200, "passed": 199, "failed": 1, "errors": 0, "skipped": 0}),
    ),
    ("passed with skip", make_evidence(counts={"total": 200, "passed": 199, "skipped": 1})),
    ("empty run id", make_evidence(run_id="")),
    ("invalid timestamp", make_evidence(finished_at="yesterday")),
    ("naive timestamp", make_evidence(finished_at="2026-01-01T00:00:10")),
    ("reversed timestamps", make_evidence(finished_at="2025-12-31T00:00:00+00:00")),
    ("unknown schema", make_evidence(schema_version=99)),
    ("profile suite mismatch", make_evidence(suite="integration")),
    ("unknown status", make_evidence(status="MAYBE")),
    ("unknown failure class", make_evidence(failure_class="mystery")),
    (
        "non-desktop claims desktop pass",
        make_evidence(real_desktop_status="PASSED", real_desktop_opt_in=True),
    ),
    (
        "desktop pass without opt-in",
        make_desktop_evidence(real_desktop_opt_in=False),
    ),
    ("string dirty flag", make_evidence(git_dirty="no")),
    ("string command", make_evidence(command="pytest")),
    ("negative duration", make_evidence(duration_seconds=-1.0)),
    ("nan duration", make_evidence(duration_seconds=float("nan"))),
    (
        "nan coverage",
        make_evidence(
            coverage={
                "total_percent": float("nan"),
                "statements": 1,
                "missing": 0,
                "packages": {},
            }
        ),
    ),
    (
        "negative coverage",
        make_evidence(
            coverage={
                "total_percent": -1.0,
                "statements": 1,
                "missing": 0,
                "packages": {},
            }
        ),
    ),
    (
        "infinite package coverage",
        make_evidence(
            coverage={
                "total_percent": 90.0,
                "statements": 1,
                "missing": 0,
                "packages": {"engine": math.inf},
            }
        ),
    ),
    (
        "array coverage packages",
        make_evidence(
            coverage={
                "total_percent": 90.0,
                "statements": 1,
                "missing": 0,
                "packages": [],
            }
        ),
    ),
    (
        "missing coverage keys",
        make_evidence(coverage={"total_percent": 90.0}),
    ),
    ("unknown desktop status", make_evidence(real_desktop_status="MAYBE")),
]


@pytest.mark.parametrize(
    ("label", "record"), MALFORMED_EVIDENCE, ids=[item[0] for item in MALFORMED_EVIDENCE]
)
def test_malformed_evidence_never_passes(label: str, record: dict[str, Any]) -> None:
    problems = validate_evidence(record)
    gate = evaluate_profile_gate(record, profile="fast", current_git_sha=SHA)

    assert problems, label
    assert gate.passed is False, label
    assert gate.status in {Status.NOT_VERIFIED, Status.FAILED}, label
    with pytest.raises(ValueError):
        evidence_from_dict(record)


def test_truncated_evidence_is_not_filled_with_permissive_defaults() -> None:
    truncated = {
        key: value
        for key, value in make_evidence().items()
        if key not in {"interrupted", "timed_out", "real_desktop_opt_in"}
    }

    with pytest.raises(ValueError):
        evidence_from_dict(truncated)


# --- F3/F4: evidence selection ----------------------------------------------


def test_corrupt_newest_evidence_invalidates_profile_instead_of_falling_back(
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(
        evidence_dir,
        "fast-old.evidence.json",
        make_evidence(run_id="old", finished_at="2026-01-01T00:00:10+00:00"),
    )
    (evidence_dir / "fast-new.evidence.json").write_text("{truncated", encoding="utf-8")

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["fast"]["status"] == "NOT_VERIFIED"
    assert latest["fast"]["run_id"] != "old"
    assert (
        evaluate_profile_gate(latest["fast"], profile="fast", current_git_sha=SHA).passed is False
    )


def test_selection_compares_timezones_chronologically(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(
        evidence_dir,
        "fast-offset.evidence.json",
        make_evidence(
            run_id="offset",
            started_at="2025-12-31T20:00:00+00:00",
            finished_at="2026-01-01T01:00:00+02:00",  # 2025-12-31T23:00Z
        ),
    )
    write_record(
        evidence_dir,
        "fast-utc.evidence.json",
        make_evidence(
            run_id="utc",
            started_at="2025-12-31T22:00:00+00:00",
            finished_at="2026-01-01T00:30:00+00:00",
        ),
    )

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["fast"]["run_id"] == "utc"


def test_selection_equal_timestamps_use_deterministic_filename_tiebreak(
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(evidence_dir, "fast-b.evidence.json", make_evidence(run_id="b"))
    write_record(evidence_dir, "fast-a.evidence.json", make_evidence(run_id="a"))

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["fast"]["run_id"] == "b"


def test_selection_rejects_invalid_timestamp(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(evidence_dir, "fast-bad.evidence.json", make_evidence(finished_at="soon"))

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["fast"]["status"] == "NOT_VERIFIED"


def test_selection_rejects_future_timestamp(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(
        evidence_dir,
        "fast-future.evidence.json",
        make_evidence(
            started_at="2026-01-01T00:00:00+00:00",
            finished_at="2099-01-01T00:00:00+00:00",
        ),
    )

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["fast"]["status"] == "NOT_VERIFIED"


def test_selection_rejects_duplicate_run_ids(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(evidence_dir, "fast-one.evidence.json", make_evidence(run_id="duplicate"))
    write_record(evidence_dir, "fast-two.evidence.json", make_evidence(run_id="duplicate"))

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["fast"]["status"] == "NOT_VERIFIED"


def test_selection_rejects_filename_profile_mismatch(tmp_path: Path) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(
        evidence_dir,
        "fast-mismatch.evidence.json",
        make_evidence(profile="integration", suite="integration"),
    )

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["integration"]["status"] == "NOT_VERIFIED"
    assert latest["fast"]["status"] == "NOT_VERIFIED"


def test_selection_rejects_unrecognized_filename_with_valid_profile_claim(
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / "evidence"
    write_record(
        evidence_dir,
        "fast-good.evidence.json",
        make_evidence(run_id="good", finished_at="2026-01-01T00:00:10+00:00"),
    )
    write_record(
        evidence_dir,
        "misc.evidence.json",
        make_evidence(run_id="renamed", finished_at="2026-01-01T00:00:20+00:00"),
    )

    latest = latest_evidence_by_profile(evidence_dir)

    assert latest["fast"]["status"] == "NOT_VERIFIED"
    assert latest["fast"]["run_id"] is None
    assert any(
        "filename does not begin with a known QA profile name" in note
        for note in latest["fast"]["_validation_errors"]
    )
    assert (
        evaluate_profile_gate(latest["fast"], profile="fast", current_git_sha=SHA).passed is False
    )


# --- F5: redaction -----------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "secret"),
    [
        ("Authorization: Basic dXNlcjpwYXNz", "dXNlcjpwYXNz"),
        ("Authorization: Bearer abc.def.ghi", "abc.def.ghi"),
        ("AWS_SECRET_ACCESS_KEY=abcd1234synthetic", "abcd1234synthetic"),
        ("ACCESS_KEY=AKIAABCDEFGHIJKLMNOP", "AKIAABCDEFGHIJKLMNOP"),
        ("TOKEN=synthetic-token-value", "synthetic-token-value"),
        ("ghp_syntheticTokenValue1234567890", "ghp_syntheticTokenValue1234567890"),
        ("api_key=synthetic-api-key", "synthetic-api-key"),
        ("password: synthetic-password", "synthetic-password"),
        ("contact alice@example.com", "alice@example.com"),
    ],
)
def test_redaction_removes_synthetic_credentials(raw: str, secret: str) -> None:
    redacted = redact_text(raw)

    assert secret not in redacted
    assert redacted == redact_text(redacted)


def test_redaction_removes_private_key_blocks() -> None:
    block = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIBsyntheticPrivateKeyMaterial\n"
        "-----END RSA PRIVATE KEY-----"
    )

    redacted = redact_text(block)

    assert "MIIBsyntheticPrivateKeyMaterial" not in redacted
    assert "[REDACTED_SECRET]" in redacted


@pytest.mark.parametrize(
    ("raw", "secret"),
    [
        ("using key AKIAIOSFODNN7EXAMPLE to sign", "AKIAIOSFODNN7EXAMPLE"),
        ("using key ASIAIOSFODNN7EXAMPLE to sign", "ASIAIOSFODNN7EXAMPLE"),
        ('{"password": "synthetic-json-password"}', "synthetic-json-password"),
        ('{"apiKey": "syntheticCamelApiKey123"}', "syntheticCamelApiKey123"),
        ("{'password': 'synthetic-single-quoted'}", "synthetic-single-quoted"),
        (
            "https://admin:synthetic-url-secret@localhost/repo",
            "synthetic-url-secret",
        ),
        (
            "https://admin:synthetic-url-secret@example.com/repo.git",
            "synthetic-url-secret",
        ),
        ('{"password": 123456789}', "123456789"),
        ("https://:synthetic-empty-user-secret@localhost/repo", "synthetic-empty-user-secret"),
        (
            "sk-ant-api03-syntheticAnthropicToken1234567890",
            "syntheticAnthropicToken1234567890",
        ),
        (
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJzeW50aGV0aWMifQ.c3ludGhldGljLXNpZ25hdHVyZQ",
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJzeW50aGV0aWMifQ.c3ludGhldGljLXNpZ25hdHVyZQ",
        ),
        ("xoxb-syntheticSlackTokenValue12345", "syntheticSlackTokenValue12345"),
        ("xapp-syntheticSlackAppToken12345", "syntheticSlackAppToken12345"),
        ("xoxe.xoxp-syntheticSlackRotatedToken12345", "syntheticSlackRotatedToken12345"),
    ],
)
def test_redaction_removes_extended_credential_shapes(raw: str, secret: str) -> None:
    redacted = redact_text(raw)

    assert secret not in redacted
    assert redacted == redact_text(redacted)


def test_redaction_keeps_benign_diagnostic_identifiers() -> None:
    text = (
        "token_count=5 password_min_length=8 secret_rotation_days=90 "
        "authorization_required=true max_tokens=4096 tokens_used=100 "
        '{"token_count": "5", "password_min_length": "8"}'
    )

    assert redact_text(text) == text


def test_redaction_keeps_ordinary_diagnostics() -> None:
    text = (
        "engine/verifier.py:42 status=ok passed=42 failed=0 duration_seconds=1.5 "
        "retry count=2 path=C:\\work\\once"
    )

    assert redact_text(text) == text


# --- F6: fail-closed value handling -----------------------------------------

GATE_VALUE_CASES: list[tuple[str, dict[str, Any]]] = [
    ("string count", make_evidence(counts={"passed": "many"})),
    (
        "string percentage",
        make_evidence(
            coverage={
                "total_percent": "high",
                "statements": 1,
                "missing": 0,
                "packages": {},
            }
        ),
    ),
    ("null counts", make_evidence(counts=None)),
    ("array counts", make_evidence(counts=[])),
    (
        "missing packages",
        make_evidence(coverage={"total_percent": 90.0, "statements": 1, "missing": 0}),
    ),
    (
        "array packages",
        make_evidence(
            coverage={
                "total_percent": 90.0,
                "statements": 1,
                "missing": 0,
                "packages": [],
            }
        ),
    ),
    ("boolean count", make_evidence(counts={"total": True, "passed": True})),
    (
        "negative coverage",
        make_evidence(
            coverage={
                "total_percent": 90.0,
                "statements": 1,
                "missing": 0,
                "packages": {"engine": -5.0},
            }
        ),
    ),
    (
        "infinite coverage",
        make_evidence(
            coverage={
                "total_percent": 90.0,
                "statements": 1,
                "missing": 0,
                "packages": {"engine": math.inf},
            }
        ),
    ),
    ("unknown status", make_evidence(status="MAYBE")),
]


@pytest.mark.parametrize(
    ("label", "record"), GATE_VALUE_CASES, ids=[item[0] for item in GATE_VALUE_CASES]
)
def test_gate_returns_structured_failure_for_malformed_values(
    label: str, record: dict[str, Any]
) -> None:
    gate = evaluate_profile_gate(record, profile="fast", current_git_sha=SHA)

    assert gate.passed is False, label
    assert gate.status in {Status.NOT_VERIFIED, Status.FAILED}, label
    assert gate.reasons, label


# --- F7: post-run Git verification ------------------------------------------


def _environment() -> dict[str, Any]:
    return {
        "captured_at": STARTED,
        "os": "Windows",
        "os_release": "test",
        "os_version": "test",
        "platform": "test-platform",
        "architecture": "AMD64",
        "python_version": "3.12.5",
        "python_version_info": [3, 12, 5],
        "python_implementation": "CPython",
        "python_executable": sys.executable,
        "git_sha": SHA,
        "git_branch": "test-branch",
        "git_dirty": False,
        "dependencies": {},
        "qt_qpa_platform": "offscreen",
        "real_desktop_opt_in": False,
    }


def _probe_suite(tmp_path: Path) -> SuiteSpec:
    test_file = tmp_path / "tests" / "test_probe.py"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    return SuiteSpec(
        name="git-probe",
        pytest_args=(str(test_file),),
        description="post-run git probe",
    )


def test_run_is_not_verified_when_git_state_changes(tmp_path: Path) -> None:
    result = run_suite(
        _probe_suite(tmp_path),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_environment(),
        git_state_probe=lambda: {
            "git_sha": OTHER_SHA,
            "git_branch": "test-branch",
            "git_dirty": False,
        },
    )

    evidence = result.evidence
    assert evidence["status"] == "NOT_VERIFIED"
    assert evidence["git_sha"] == SHA
    assert evidence["git_sha_after"] == OTHER_SHA
    assert any("Git state changed" in note for note in evidence["notes"])
    gate = evaluate_profile_gate(evidence, profile="git-probe", current_git_sha=SHA)
    assert gate.passed is False
    assert any("post_run_git_verified" in reason for reason in gate.reasons)


def test_run_records_unchanged_git_state(tmp_path: Path) -> None:
    result = run_suite(
        _probe_suite(tmp_path),
        repo_root=tmp_path,
        evidence_dir=tmp_path / "evidence",
        environment=_environment(),
        git_state_probe=lambda: {
            "git_sha": SHA,
            "git_branch": "test-branch",
            "git_dirty": False,
        },
    )

    evidence = result.evidence
    assert evidence["status"] == "PASSED"
    assert evidence["git_sha_after"] == SHA
    assert evaluate_profile_gate(evidence, profile="git-probe", current_git_sha=SHA).passed is True
