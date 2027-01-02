"""Checks for the double-click Windows launchers."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def test_once_cmd_starts_app_with_pythonw_from_its_folder() -> None:
    script = _text("Once.cmd")

    assert 'cd /d "%~dp0"' in script
    assert r".venv\Scripts\pythonw.exe" in script
    assert 'start "" ".venv\\Scripts\\pythonw.exe" app.py %*' in script
    assert "if not exist" in script
    assert "pause" in script


def test_old_run_shell_bat_delegates_to_once_cmd() -> None:
    script = _text("run-shell.bat")

    assert "Once.cmd" in script
