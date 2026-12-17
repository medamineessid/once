"""Mechanical P0-05 independent re-review harness for User 2 or the human owner.

This script does **not** call P0-05 and does not replace the reviewer's
judgement. It runs the two L0 identity tests and the opt-in L2 Calculator
replay, prints the exact commands and output, and refuses to report PASS when
the real-desktop test was skipped.

Usage (from the repository root, on Windows with a real desktop)::

    set ONCE_REAL_DESKTOP=1
    ./.venv/Scripts/python.exe scripts/p0_05_review.py

PowerShell::

    $env:ONCE_REAL_DESKTOP = "1"
    ./.venv/Scripts/python.exe scripts/p0_05_review.py

The reviewer must still comment the exact output on the P0-05 tracking issue.
Exit code 0 means both L0 tests passed and the L2 test actually ran and passed.
Exit code 2 means the real-desktop run was not attempted (wrong platform or no
explicit opt-in). It is not a pass.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PYTHON = sys.executable

#: The two contracted L0 identity tests.
L0_TESTS = (
    "tests/test_uia_adapter.py::test_a_moved_control_is_found_by_identity",
    "tests/test_uia_adapter.py::test_a_renamed_control_stops_instead_of_guessing",
)

#: The opt-in L2 Calculator Standard -> Scientific replay.
L2_TEST = (
    "tests/test_uia_adapter.py::test_a_real_calculator_control_is_found_after_the_layout_changes"
)

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_NOT_READY = 2

_PASSED = re.compile(r"(\d+) passed")
_SKIPPED = re.compile(r"(\d+) skipped")


def real_desktop_ready(platform_name: str, opt_in: str | None) -> bool:
    """True only on Windows with an explicit ONCE_REAL_DESKTOP=1 opt-in."""
    return platform_name == "win32" and opt_in == "1"


def verdict(returncode: int, output: str, *, require_run: bool) -> bool:
    """True when the command passed and, if required, the test actually ran.

    A skipped pytest test exits 0, so a plain return-code check would report a
    false pass. When ``require_run`` is true the summary must mention a pass
    and must not mention a skip.
    """
    if returncode != 0:
        return False
    if not require_run:
        return True
    if _SKIPPED.search(output):
        return False
    return _PASSED.search(output) is not None


def _run(label: str, arguments: list[str], *, require_run: bool = False) -> bool:
    """Run one check, print its real output, and return whether it passed."""
    environment = dict(os.environ)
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
    passed = verdict(completed.returncode, completed.stdout, require_run=require_run)
    print(f"RESULT: {'PASS' if passed else 'FAIL'} (exit {completed.returncode})")
    return passed


def main() -> int:
    print("P0-05 mechanical re-review - this is evidence, not gate acceptance.")
    print(f"Repository: {REPO}")
    print(f"Python: {PYTHON}")
    print(f"Platform: {sys.platform}")
    head = subprocess.run(
        ["git", "log", "-1", "--oneline"],  # noqa: S607 - managed git on PATH
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    if head.stdout:
        print(f"HEAD: {head.stdout.strip()}")

    l0_passed = _run(
        "contracted L0 identity tests",
        [PYTHON, "-m", "pytest", "-q", *L0_TESTS],
    )

    if not real_desktop_ready(sys.platform, os.environ.get("ONCE_REAL_DESKTOP")):
        print("\n== opt-in L2 Calculator replay ==")
        print("L2 NOT RUN: this check needs Windows and an explicit opt-in.")
        print("Run on the Windows review machine:")
        print("  set ONCE_REAL_DESKTOP=1")
        print(f"  {PYTHON} scripts/p0_05_review.py")
        print("PowerShell:")
        print('  $env:ONCE_REAL_DESKTOP = "1"')
        print(f"  {PYTHON} scripts/p0_05_review.py")
        return EXIT_NOT_READY

    l2_passed = _run(
        "opt-in L2 Calculator Standard -> Scientific replay",
        [PYTHON, "-m", "pytest", "-q", L2_TEST],
        require_run=True,
    )

    print("\nManual reviewer steps still required:")
    print("1. Confirm the L0 tests and the L2 replay above actually ran and passed.")
    print("2. Comment the exact commands/output on the P0-05 tracking issue.")
    print("3. State that P0-05 was independently rerun; this script does not call it.")

    return EXIT_PASS if l0_passed and l2_passed else EXIT_FAIL


if __name__ == "__main__":
    raise SystemExit(main())
