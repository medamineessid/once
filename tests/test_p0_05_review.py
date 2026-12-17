"""Tests for the mechanical P0-05 re-review harness.

The harness is evidence for a human reviewer, not gate acceptance. These tests
keep its verdict honest and keep the named test IDs from silently drifting when
a test is renamed.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    path = ROOT / "scripts" / "p0_05_review.py"
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise AssertionError("Cannot load scripts/p0_05_review.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_named_tests_still_exist() -> None:
    """Every node id the harness runs must still name a real test function."""
    harness = _load()
    assert harness.L0_TESTS
    assert harness.L2_TEST
    for node_id in (*harness.L0_TESTS, harness.L2_TEST):
        relative, _, test_name = node_id.partition("::")
        assert relative and test_name, node_id
        source = (ROOT / relative).read_text(encoding="utf-8")
        assert f"def {test_name}(" in source, node_id


def test_real_desktop_ready_requires_windows_and_explicit_opt_in() -> None:
    """Neither a non-Windows host nor Windows without opt-in may run L2."""
    harness = _load()
    assert harness.real_desktop_ready("win32", "1") is True
    assert harness.real_desktop_ready("win32", None) is False
    assert harness.real_desktop_ready("win32", "0") is False
    assert harness.real_desktop_ready("linux", "1") is False
    assert harness.real_desktop_ready("darwin", "1") is False


def test_verdict_rejects_a_skipped_l2_test() -> None:
    """A skipped L2 run exits 0 but must never count as a pass."""
    harness = _load()
    output = "1 skipped in 0.03s"
    assert harness.verdict(0, output, require_run=True) is False


def test_verdict_accepts_a_real_l2_pass() -> None:
    """A genuine L2 pass needs a success summary and no skip."""
    harness = _load()
    output = "1 passed in 3.48s"
    assert harness.verdict(0, output, require_run=True) is True
    assert harness.verdict(1, output, require_run=True) is False


def test_verdict_accepts_an_l0_pass_without_requiring_a_run_summary() -> None:
    """The L0 command may print a different summary shape; exit 0 is enough."""
    harness = _load()
    assert harness.verdict(0, "2 passed", require_run=False) is True
    assert harness.verdict(1, "2 passed", require_run=False) is False
