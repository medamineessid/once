"""Environment capture and validation for QA runs."""

from __future__ import annotations

import importlib.metadata
import os
import platform
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MIN_PYTHON = (3, 12)
TRACKED_PACKAGES = (
    "PySide6",
    "pytest",
    "pytest-cov",
    "pytest-qt",
    "coverage",
    "ruff",
    "pyinstaller",
    "send2trash",
    "mss",
    "pynput",
    "pywinauto",
    "pywin32",
    "hypothesis",
    "mutmut",
)

REAL_DESKTOP_ENV = "ONCE_REAL_DESKTOP"
REAL_DESKTOP_CONSENT_ENV = "ONCE_QA_REAL_DESKTOP_CONSENT"


def _git_result(repo_root: Path, *arguments: str) -> tuple[str | None, str | None]:
    """Run one Git query, returning its output or a diagnostic on failure.

    The distinction between an empty successful output (``""``) and a failed
    command (``None``) is preserved for every caller.
    """
    try:
        completed = subprocess.run(  # noqa: S603 - fixed git argv, no shell
            ["git", *arguments],  # noqa: S607 - git from PATH is intended
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return None, f"git {' '.join(arguments)} could not run: {error}"
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        return (
            None,
            f"git {' '.join(arguments)} failed with exit code "
            f"{completed.returncode}: {detail or 'no diagnostic output'}",
        )
    return completed.stdout.strip(), None


def _git(repo_root: Path, *arguments: str) -> str | None:
    value, _error = _git_result(repo_root, *arguments)
    return value


def collect_git_info(repo_root: Path) -> dict[str, Any]:
    """Return Git attribution for the exact working tree under test.

    ``git_dirty`` is ``True``/``False`` only when ``git status`` succeeded;
    otherwise it is ``None`` (unknown), never a false claim of cleanliness.
    """
    sha, sha_error = _git_result(repo_root, "rev-parse", "HEAD")
    branch, branch_error = _git_result(repo_root, "branch", "--show-current")
    porcelain, status_error = _git_result(repo_root, "status", "--porcelain")
    if porcelain is None:
        dirty: bool | None = None
    else:
        dirty = bool(porcelain)
    if branch is None:
        branch_name = "UNKNOWN"
    elif branch == "":
        # A successful empty branch name means detached HEAD.
        branch_name = "DETACHED" if sha else "UNKNOWN"
    else:
        branch_name = branch
    errors = tuple(error for error in (sha_error, branch_error, status_error) if error is not None)
    return {
        "git_sha": sha or "UNKNOWN",
        "git_branch": branch_name,
        "git_dirty": dirty,
        "git_errors": list(errors),
    }


def _dependency_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for package in TRACKED_PACKAGES:
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    return versions


def collect_environment(repo_root: Path) -> dict[str, Any]:
    """Capture operating system, Python, dependency and Git details."""
    repo_root = Path(repo_root)
    git_info = collect_git_info(repo_root)
    return {
        "captured_at": datetime.now(UTC).isoformat(),
        "os": platform.system(),
        "os_release": platform.release(),
        "os_version": platform.version(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
        "python_version_info": list(sys.version_info[:3]),
        "python_implementation": platform.python_implementation(),
        "python_executable": sys.executable,
        "git_sha": git_info["git_sha"],
        "git_branch": git_info["git_branch"],
        "git_dirty": git_info["git_dirty"],
        "git_errors": git_info["git_errors"],
        "dependencies": _dependency_versions(),
        "qt_qpa_platform": os.environ.get("QT_QPA_PLATFORM"),
        "real_desktop_opt_in": os.environ.get(REAL_DESKTOP_ENV) == "1",
    }


def validate_environment(
    environment: dict[str, Any],
    *,
    requires_real_desktop: bool = False,
    real_desktop_consent: bool = False,
) -> list[str]:
    """Return plain-language environment blockers; empty means usable."""
    blockers: list[str] = []
    version_info = environment.get("python_version_info")
    if isinstance(version_info, (list, tuple)) and len(version_info) >= 2:
        version = (int(version_info[0]), int(version_info[1]))
    else:
        raw = str(environment.get("python_version", "0.0")).split(".")
        try:
            version = (int(raw[0]), int(raw[1]))
        except (ValueError, IndexError):
            version = (0, 0)
    if version < MIN_PYTHON:
        blockers.append(
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer is required; "
            f"found {environment.get('python_version', 'unknown')}."
        )
    git_sha = str(environment.get("git_sha", ""))
    if not git_sha or git_sha == "UNKNOWN":
        blockers.append("Git SHA could not be determined; evidence attribution would be missing.")
    if requires_real_desktop:
        if str(environment.get("os", "")).lower() != "windows":
            blockers.append("Real-desktop verification requires Windows.")
        if not environment.get("real_desktop_opt_in"):
            blockers.append(
                f"Real-desktop verification is opt-in: set {REAL_DESKTOP_ENV}=1 explicitly."
            )
        if not real_desktop_consent:
            blockers.append(
                "Real-desktop verification needs explicit consent "
                f"(set {REAL_DESKTOP_CONSENT_ENV}=1 or pass --allow-real-desktop)."
            )
    return blockers
