"""Tests for the defect pattern scan.

The scan is a review tool: a hit is a place to look, not a verdict. These tests
pin that it finds each pattern it claims to find, that it keeps the allowed
cases quiet, and that a broken rule name is refused instead of silently ignored.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    path = ROOT / "scripts" / "scan_defect_patterns.py"
    spec = importlib.util.spec_from_file_location("scan_defect_patterns", path)
    if spec is None or spec.loader is None:
        raise AssertionError("cannot load scripts/scan_defect_patterns.py")
    module = importlib.util.module_from_spec(spec)
    # dataclasses resolve string annotations through sys.modules; register first.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def scanner() -> ModuleType:
    return _load()


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _hits(scanner: ModuleType, root: Path) -> set[str]:
    return {hit.rule for hit in scanner.scan(root, scanner.RULES)}


def test_S_scan_finds_each_recorded_cause(scanner: ModuleType, tmp_path: Path) -> None:
    """One sample file per rule; each pattern must be reported."""
    _write(
        tmp_path,
        "ui/sample.py",
        "try:\n    pass\nexcept ValueError:\n    pass\n"
        'QMessageBox.critical(None, "t", "m")\n'
        'if status == "SUCCEEDED":\n    pass\n'
        'if kind is "click":\n    pass\n'
        'PATH = "D:/Users/someone/work"\n',
    )
    _write(tmp_path, "tests/test_sample.py", "assert len(text.encode()) == 12\n")
    _write(tmp_path, "engine/wait.py", "time.sleep(1)\n")
    assert _hits(scanner, tmp_path) == {
        "bare-except-pass",
        "modal-message-box",
        "hardcoded-user-path",
        "byte-size-assertion",
        "sleep-in-product",
        "status-string-compare",
        "identity-on-string",
    }


def test_S_startup_failure_box_is_allowed(scanner: ModuleType, tmp_path: Path) -> None:
    """The gap register allows startup-failure handling in app.py only."""
    _write(tmp_path, "app.py", 'QMessageBox.critical(None, "Once cannot start", "x")\n')
    _write(tmp_path, "ui/other.py", 'QMessageBox.critical(None, "Once cannot start", "x")\n')
    hits = [hit for hit in scanner.scan(tmp_path, scanner.RULES) if hit.rule == "modal-message-box"]
    assert [hit.relative for hit in hits] == ["ui/other.py"]


def test_S_status_label_map_is_allowed(scanner: ModuleType, tmp_path: Path) -> None:
    """ui/components/formatting.py is the one place that turns a status into words."""
    body = 'if status_val == "FAILED":\n    pass\n'
    _write(tmp_path, "ui/components/formatting.py", body)
    _write(tmp_path, "ui/pages/home.py", body)
    hits = [
        hit.relative
        for hit in scanner.scan(tmp_path, scanner.RULES)
        if hit.rule == "status-string-compare"
    ]
    assert hits == ["ui/pages/home.py"]


def test_S_injected_sleep_seam_is_not_a_hit(scanner: ModuleType, tmp_path: Path) -> None:
    """A `sleep` parameter default is a test seam, not a timing guess."""
    _write(tmp_path, "engine/wait.py", "def wait(sleep=time.sleep):\n        return sleep\n")
    assert "sleep-in-product" not in _hits(scanner, tmp_path)


def test_S_unknown_rule_and_bad_root_are_refused(
    scanner: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert scanner.main(["--root", str(tmp_path), "--rule", "not-a-rule"]) == 2
    assert "unknown rule" in capsys.readouterr().err
    assert scanner.main(["--root", str(tmp_path / "missing")]) == 2


def test_S_strict_mode_reports_hits_with_exit_one(
    scanner: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write(tmp_path, "engine/bad.py", "time.sleep(1)\n")
    assert scanner.main(["--root", str(tmp_path)]) == 0
    assert scanner.main(["--root", str(tmp_path), "--strict"]) == 1
    assert "sleep-in-product" in capsys.readouterr().out


def test_S_sleep_ban_holds_only_when_it_should(scanner: ModuleType, tmp_path: Path) -> None:
    """A sleep in a test file is not product code and must stay quiet."""
    _write(tmp_path, "tests/test_wait.py", "time.sleep(0)\n")
    assert "sleep-in-product" not in _hits(scanner, tmp_path)
    _write(tmp_path, "ui/pages/home.py", "time.sleep(1)\n")
    assert "sleep-in-product" in _hits(scanner, tmp_path)


def test_S_repository_has_no_modal_box_outside_startup(scanner: ModuleType) -> None:
    """The closed gap register row, kept closed by a test."""
    rule = tuple(rule for rule in scanner.RULES if rule.name == "modal-message-box")
    assert scanner.scan(ROOT, rule) == []
