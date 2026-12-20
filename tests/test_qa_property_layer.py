"""Property layer: deterministic generators over invariants and parsers.

Hypothesis is intentionally not used: the repository's working agreement
prohibits new dependencies. These are deterministic standard-library checks
with fixed seeds, so a failure is reproducible.
"""

from __future__ import annotations

from itertools import product
from pathlib import Path
from random import Random

from engine.workflow import StepKind, Workflow, WorkflowStep
from qa.evidence import (
    MAX_OUTPUT_TAIL,
    bounded_tail,
    build_evidence,
    interpret_outcome,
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
from storage.workflows import workflow_from_dict, workflow_to_dict


def test_redaction_is_idempotent_and_removes_generated_secrets() -> None:
    rng = Random(20261219)  # noqa: S311 - deterministic test generator
    for index in range(25):
        token = f"tok-{index}-{rng.randint(1000, 9999)}"
        email = f"user{index}@example.com"
        text = (
            f"authorization: Bearer {token} "
            f"api_key=secret-{token}, password=pw-{index}; "
            f"contact {email} about request {index}"
        )
        redacted = redact_text(text)
        assert redacted == redact_text(redacted)
        assert token not in redacted
        assert email not in redacted
        assert "[REDACTED_SECRET]" in redacted
        assert "[REDACTED_EMAIL]" in redacted


def test_bounded_tail_never_exceeds_limit_and_follows_redaction() -> None:
    rng = Random(4242)  # noqa: S311 - deterministic test generator
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789 .,:;_-"
    for _ in range(40):
        length = rng.randint(0, 600)
        text = "".join(rng.choice(alphabet) for _ in range(length))
        limit = rng.randint(1, MAX_OUTPUT_TAIL)
        tail = bounded_tail(text, limit)
        assert len(tail) <= limit
        if len(text) <= limit:
            assert tail == text
        else:
            assert tail == text[-limit:]
    assert bounded_tail("something", 0) == ""


def test_parse_junit_property_preserves_every_count_category(tmp_path: Path) -> None:
    rng = Random(1337)  # noqa: S311 - deterministic test generator
    cases = (
        ("failure", FailureClass.PRODUCT, "call"),
        ("error", FailureClass.TEST, "error"),
        ("skipped", FailureClass.EXPLICIT_SKIP, "skip"),
    )
    for index in range(15):
        passed = rng.randint(0, 5)
        counts_by_kind = {kind: rng.randint(0, 4) for kind, _, _ in cases}
        total = passed + sum(counts_by_kind.values())
        if total == 0:
            passed = 1
            total = 1
        lines = [
            '<?xml version="1.0" encoding="utf-8"?>',
            f'<testsuite name="property-{index}" tests="{total}">',
        ]
        for number in range(passed):
            lines.append(f'<testcase classname="tests.prop" name="test_pass_{number}"/>')
        for kind, _classification, _phase in cases:
            for number in range(counts_by_kind[kind]):
                message = f"api_key=token-{index}-{kind}-{number}"
                lines.append(
                    f'<testcase classname="tests.prop" name="test_{kind}_{number}">'
                    f'<{kind} message="{message}">detail</{kind}></testcase>'
                )
        lines.append("</testsuite>")
        junit = tmp_path / f"property-{index}.xml"
        junit.write_text("\n".join(lines), encoding="utf-8")

        counts, failures = parse_junit(junit)

        assert counts == Counts(
            total=total,
            passed=passed,
            failed=counts_by_kind["failure"],
            errors=counts_by_kind["error"],
            skipped=counts_by_kind["skipped"],
        )
        assert len(failures) == sum(counts_by_kind.values())
        assert counts.passed + counts.failed + counts.errors + counts.skipped == total
        classifications = {failure.classification for failure in failures}
        expected_classifications = {
            classification for kind, classification, _phase in cases if counts_by_kind[kind] > 0
        }
        assert classifications == expected_classifications
        for failure in failures:
            assert f"token-{index}" not in failure.message


def test_workflow_json_round_trip_property_for_generated_report_and_fail_steps() -> None:
    rng = Random(8675309)  # noqa: S311 - deterministic test generator
    messages = ("Observed.", "Nothing changed.", "Controlled failure.", "Checked 123.")
    names = ("Report", "Note", "Check", "Fail point")
    kinds = (StepKind.REPORT, StepKind.FAIL)
    for index in range(25):
        steps = tuple(
            WorkflowStep(
                f"step-{index}-{position}",
                rng.choice(names),
                rng.choice(kinds),
                rng.choice(messages),
            )
            for position in range(rng.randint(1, 5))
        )
        workflow = Workflow(f"workflow-{index}", f"Workflow {index}", steps)

        restored = workflow_from_dict(workflow_to_dict(workflow))

        assert restored == workflow
        assert workflow_to_dict(restored) == workflow_to_dict(workflow)


def test_evidence_json_round_trip_property_for_generated_records() -> None:
    rng = Random(2026)  # noqa: S311 - deterministic test generator
    for index in range(20):
        status = rng.choice((Status.PASSED, Status.FAILED, Status.SKIPPED))
        if status is Status.PASSED:
            passed = rng.randint(1, 50)
            counts = Counts(total=passed, passed=passed)
            failure_class = FailureClass.NONE
            exit_code: int | None = 0
            interrupted = False
            timed_out = False
        elif status is Status.SKIPPED:
            passed = rng.randint(0, 5)
            skipped = rng.randint(1, 4)
            counts = Counts(total=passed + skipped, passed=passed, skipped=skipped)
            failure_class = FailureClass.EXPLICIT_SKIP
            exit_code = 0
            interrupted = False
            timed_out = False
        else:
            passed = rng.randint(0, 5)
            failed = rng.randint(1, 3)
            errors = rng.randint(0, 2)
            counts = Counts(
                total=passed + failed + errors, passed=passed, failed=failed, errors=errors
            )
            failure_class = rng.choice((FailureClass.PRODUCT, FailureClass.TEST))
            exit_code = rng.choice((1, 2, 5))
            interrupted = bool(index % 7 == 0)
            timed_out = bool(index % 9 == 0)
        coverage = (
            None
            if index % 2 == 0
            else CoverageSummary(
                total_percent=round(rng.uniform(0.0, 100.0), 2),
                statements=4234,
                missing=rng.randint(0, 4234),
                packages={
                    "engine": round(rng.uniform(0.0, 100.0), 2),
                    "storage": round(rng.uniform(0.0, 100.0), 2),
                    "controller": round(rng.uniform(0.0, 100.0), 2),
                },
            )
        )
        evidence = build_evidence(
            run_id=f"run-{index}",
            profile="fast",
            suite="fast",
            status=status,
            failure_class=failure_class,
            interrupted=interrupted,
            timed_out=timed_out,
            exit_code=exit_code,
            command=["python", "-m", "pytest"],
            started_at="2026-12-19T00:00:00+00:00",
            finished_at="2026-12-19T00:00:01+00:00",
            duration_seconds=round(rng.uniform(0.0, 300.0), 3),
            environment={
                "os": "Windows",
                "git_sha": "a" * 40,
                "git_branch": "test",
                "git_dirty": False,
                "dependencies": {},
                "real_desktop_opt_in": False,
            },
            counts=counts,
            coverage=coverage,
            failures=(),
            output_tail=f"tail-{index}",
            real_desktop_status=RealDesktopStatus.NOT_REQUESTED,
            real_desktop_opt_in=False,
            artifacts={},
            notes=(f"note-{index}",),
            git_sha_after="a" * 40,
            git_branch_after="test",
            git_dirty_after=False,
        )

        parsed = evidence_from_dict(evidence)

        assert parsed.schema_version == SCHEMA_VERSION
        assert parsed.counts == counts
        assert parsed.status is status
        assert evidence_to_dict(parsed) == evidence


def test_outcome_mapping_property_never_turns_failure_or_skip_into_pass() -> None:
    count_cases = (
        Counts(),
        Counts(total=3, passed=3),
        Counts(total=3, passed=2, skipped=1),
        Counts(total=3, passed=2, failed=1),
        Counts(total=3, errors=1),
    )
    for (
        counts,
        exit_code,
        allow_skips,
        timed_out,
        interrupted,
    ) in product(
        count_cases,
        (None, 0, 1, 2, 3, 4, 5),
        (False, True),
        (False, True),
        (False, True),
    ):
        status, failure_class, _notes = interpret_outcome(
            exit_code=exit_code,
            counts=counts,
            allow_skips=allow_skips,
            interrupted=interrupted,
            timed_out=timed_out,
        )
        if timed_out or interrupted or counts is None:
            assert status is Status.FAILED
            continue
        if counts.failed or counts.errors:
            assert status is Status.FAILED
            continue
        if counts.skipped:
            assert status is not Status.PASSED
            if exit_code == 0:
                assert status is Status.SKIPPED
            continue
        if exit_code == 0 and counts.total > 0:
            assert status is Status.PASSED
            assert failure_class is FailureClass.NONE
        else:
            assert status is Status.FAILED
            assert failure_class is not FailureClass.NONE
