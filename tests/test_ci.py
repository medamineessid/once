"""Tests for the GitHub Actions CI workflow and verification script (Lane C).

Covers Task C1: CI Green and Required.
Ensures that the CI workflow runs on Windows, targets Python 3.14, executes
the verification gate (scripts/verify.ps1), handles failure codes properly,
and avoids bashisms in PowerShell commands.
"""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = PROJECT_ROOT / ".github" / "workflows" / "tests.yml"
VERIFY_SCRIPT_PATH = PROJECT_ROOT / "scripts" / "verify.ps1"
PYPROJECT_PATH = PROJECT_ROOT / "pyproject.toml"


def test_ci_workflow_exists_and_has_stable_check_name() -> None:
    assert WORKFLOW_PATH.is_file(), f"Missing workflow at {WORKFLOW_PATH}"
    text = WORKFLOW_PATH.read_text(encoding="utf-8")

    # Workflow must have a clean name and job name suitable for required status checks
    assert "name: CI" in text
    assert "runs-on: windows-latest" in text
    # Verify events
    assert "push:" in text
    assert "pull_request:" in text
    # Pushes to main and to the integration branch run the suite. The integration
    # branch is where repair work is published before a release, so its own head
    # is checked instead of relying only on the pull requests stacked on it.
    assert "branches: [ main, pilot/integration ]" in text or (
        "branches: [main, pilot/integration]" in text
    ), "CI must run on pushes to main and pilot/integration"


def test_ci_workflow_targets_supported_python_version() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")
    pyproject_text = PYPROJECT_PATH.read_text(encoding="utf-8")

    # Ruff targets the minimum the project supports (3.12), not the newest
    # interpreter CI happens to run: targeting 3.14 lets the formatter emit
    # syntax that 3.12 and 3.13 reject, such as `except A, B:`.
    assert 'target-version = "py312"' in pyproject_text

    # Workflow specifies Python 3.14
    assert "python-version: '3.14'" in text or 'python-version: "3.14"' in text
    assert "sys.version_info[:2] == (3, 14)" in text


def test_ci_workflow_uses_full_git_history_and_offscreen_qt() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")

    # Full depth checkout is needed for the append-only check against the PR base.
    assert "fetch-depth: 0" in text

    # Qt must run offscreen for headless CI
    assert "QT_QPA_PLATFORM: offscreen" in text


def test_ci_workflow_avoids_bashisms_in_powershell_steps() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")

    # Forbidden bash patterns in PowerShell run blocks
    forbidden_bashisms = ["export ", "set -e", "&&", "||", "fi\n", "then\n"]
    for bashism in forbidden_bashisms:
        assert bashism not in text, f"Found bashism '{bashism}' in workflow"


def test_ci_workflow_executes_verification_gate_and_propagates_failures() -> None:
    text = WORKFLOW_PATH.read_text(encoding="utf-8")

    # Runs verify.ps1
    assert "verify.ps1" in text
    # Checks failure exit code
    assert "$LASTEXITCODE" in text


def test_verify_script_covers_all_required_checks() -> None:
    assert VERIFY_SCRIPT_PATH.is_file(), f"Missing script at {VERIFY_SCRIPT_PATH}"
    text = VERIFY_SCRIPT_PATH.read_text(encoding="utf-8")

    required_check_names = [
        "pytest -q",
        "ruff check .",
        "ruff format --check .",
        "app.py --smoke-test",
        "app.py --shell --smoke-test",
        "engineering log append-only",
    ]
    for check in required_check_names:
        assert check in text, f"Missing required check '{check}' in verify.ps1"

    # Must exit 1 if real checks failed
    assert "if ($script:RealChecksFailed)" in text
    assert "exit 1" in text
    assert "ALL CHECKS PASSED" in text


def test_verify_script_supports_venv_and_fallback_python() -> None:
    text = VERIFY_SCRIPT_PATH.read_text(encoding="utf-8")

    # Supports both default .venv and alternative/global python
    assert "$defaultVenvPython" in text
    assert "python.exe" in text
    assert "origin/main" in text


def test_verify_script_runs_the_log_gate_in_prefix_mode() -> None:
    text = VERIFY_SCRIPT_PATH.read_text(encoding="utf-8")

    # PR #1's out-of-order entries are in main's history now, so the temporary
    # boundary exception (docs/WORKFLOW.md) is over and the permanent strict
    # rule is back: the file at HEAD must start with the file at the base ref.
    # Only the lines that actually invoke the gate matter; a comment may explain
    # the closed exception by name.
    invocations = [
        line
        for line in text.splitlines()
        if line.lstrip().startswith("$logOutput") and "$logScript" in line
    ]
    assert invocations, "verify.ps1 no longer invokes the log gate"
    assert any("--mode prefix" in line for line in invocations)
    assert not any("--mode boundary" in line for line in invocations)


def test_verify_script_uses_the_pull_request_base_for_the_log_gate() -> None:
    text = VERIFY_SCRIPT_PATH.read_text(encoding="utf-8")

    # main and pilot/integration both append to the engineering log. A PR must
    # compare against its own base, not always origin/main, or a main-only entry
    # makes every integration PR fail the prefix check.
    assert "$env:GITHUB_BASE_REF" in text
    assert "origin/$baseBranch" in text
    assert "origin/pilot/integration" in text
    assert "$env:GITHUB_EVENT_NAME -eq 'push'" in text
