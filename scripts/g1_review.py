"""Mechanical G1 re-review harness for User 2 or the human owner.

This script does **not** call G1 and does not replace the reviewer's judgement.
It runs the observable checks and prints the exact commands and output so the
reviewer can read the diff, confirm the result, and paste the evidence into
issue #50.

Usage (from the repository root, on the merged revision)::

    ./.venv/Scripts/python.exe scripts/g1_review.py

The reviewer must still:

1. read the diff and describe what the fallback path refuses and allows;
2. confirm the mechanical checks below;
3. comment the exact output on issue #50.

Exit code 0 means every mechanical check passed. It is not gate acceptance.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PYTHON = sys.executable

#: Exact tests that cover the four review attempts and the #74 regression.
NAMED_TESTS = (
    "tests/test_run_path_policy.py::test_run_workflow_refuses_click_ui_element",
    "tests/test_run_path_policy.py::test_run_workflow_refuses_before_any_earlier_step_runs",
    "tests/test_desktop_controller.py::test_run_desktop_approved_persists_a_succeeded_run",
    "tests/test_desktop_controller.py::test_run_desktop_approved_refuses_a_forged_approval",
    "tests/test_desktop_controller.py::test_desktop_approval_object_is_not_constructible_outside_the_gate",
    "tests/test_workers.py::test_worker_refuses_mutating_workflow_without_approval",
)


def verdict(returncode: int, stdout: str, expected: str | None) -> bool:
    """True only when the command exited 0 and printed the expected text."""
    return returncode == 0 and (expected is None or expected in stdout)


def _run(label: str, arguments: list[str], expected: str | None = None) -> bool:
    """Run one check, print its real output, and return whether it passed."""
    environment = dict(os.environ)
    environment.setdefault("QT_QPA_PLATFORM", "offscreen")
    print(f"\n== {label} ==")
    print("$ " + " ".join(arguments))
    completed = subprocess.run(  # noqa: S603 - fixed argv built here, no shell
        arguments,
        cwd=REPO,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    passed = verdict(completed.returncode, completed.stdout, expected)
    print(f"RESULT: {'PASS' if passed else 'FAIL'} (exit {completed.returncode})")
    return passed


def main() -> int:
    print("G1 mechanical re-review - this is evidence, not gate acceptance.")
    print(f"Repository: {REPO}")
    print(f"Python: {PYTHON}")
    head = subprocess.run(
        ["git", "log", "-1", "--oneline"],  # noqa: S607 - managed git on PATH
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    if head.stdout:
        print(f"HEAD: {head.stdout.strip()}")

    checks = [
        _run(
            "policy bypass probe",
            [PYTHON, "scripts/probe_policy_bypass.py"],
            "REFUSED",
        ),
        _run(
            "consent probe",
            [PYTHON, "scripts/probe_consent.py"],
            "0 network calls / 1 network call",
        ),
        _run(
            "named G1 tests",
            [PYTHON, "-m", "pytest", "-q", *NAMED_TESTS],
        ),
    ]

    print("\nManual reviewer steps still required:")
    print("1. Read the diff and write one paragraph: what does the fallback path refuse,")
    print("   and what does it still allow?")
    print("2. Confirm the checks above are green.")
    print("3. Comment the exact commands/output on issue #50.")
    print("\nOptional full check (not required for the four steps):")
    print(f"  {PYTHON} -m pytest -q")

    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
